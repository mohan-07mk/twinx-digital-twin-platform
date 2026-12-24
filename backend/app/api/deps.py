from collections import defaultdict, deque
import time
from typing import Callable, Deque, Dict, Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.entities import User

bearer_scheme = HTTPBearer(auto_error=False)
_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)
_MAX_RATE_BUCKET_KEYS = 2048
_last_gc_time: float = 0.0


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(credentials.credentials)
    email = payload.get("sub")
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    user = db.query(User).filter(User.email == email, User.is_active == True).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if credentials is None or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        email = payload.get("sub")
        if email:
            return db.query(User).filter(User.email == email, User.is_active == True).first()  # noqa: E712
    except HTTPException:
        return None
    return None


def require_roles(*roles: str) -> Callable:
    def _dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role in {roles}",
            )
        return user
    return _dep


def rate_limit_check(request: Request) -> None:
    global _last_gc_time
    settings = get_settings()
    client_ip = request.client.host if request.client else "local"
    now = time.monotonic()
    cutoff = now - 60.0

    # Periodically evict stale IPs to prevent unbounded memory growth
    if (now - _last_gc_time > 60.0) or (len(_rate_buckets) > _MAX_RATE_BUCKET_KEYS):
        stale_keys = [k for k, dq in _rate_buckets.items() if not dq or dq[-1] < cutoff]
        for k in stale_keys:
            _rate_buckets.pop(k, None)
        _last_gc_time = now

    bucket = _rate_buckets[client_ip]
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again shortly.",
        )
    bucket.append(now)
