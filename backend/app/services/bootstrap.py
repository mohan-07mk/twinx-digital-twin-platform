"""Secure, idempotent production admin account bootstrap.

Provisions a single administrator account from environment variables:
  - ADMIN_EMAIL
  - ADMIN_PASSWORD
  - ADMIN_FULL_NAME (optional, defaults to "TWINX System Admin")

Safety guarantees:
  - Creates the account ONLY if no user exists with that normalized email.
  - NEVER overwrites an existing user's password or silently escalates role.
  - Hashes passwords with the existing bcrypt helper (rounds=12).
  - NEVER logs plaintext passwords, hashes, or secrets.
  - Safe under Alembic migrations and concurrent startup (handles IntegrityError).
"""

from typing import Dict, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import logger, record_audit_log
from app.core.security import hash_password
from app.models.entities import User

_PLACEHOLDER_PREFIXES = ("CHANGE_ME", "REPLACE_WITH")


def bootstrap_admin_user(
    db: Session,
    email: Optional[str] = None,
    password: Optional[str] = None,
    full_name: Optional[str] = None,
) -> Dict[str, str]:
    settings = get_settings()
    raw_email = settings.ADMIN_EMAIL if email is None else email
    raw_password = settings.ADMIN_PASSWORD if password is None else password
    raw_name = settings.ADMIN_FULL_NAME if full_name is None else full_name

    norm_email = (raw_email or "").strip().lower()
    pw = raw_password or ""

    if not norm_email and not pw:
        logger.info("Admin bootstrap skipped: ADMIN_EMAIL and ADMIN_PASSWORD are not set.")
        return {"action": "skipped", "reason": "not_configured"}

    if not norm_email or not pw:
        logger.warning(
            "Admin bootstrap skipped: both ADMIN_EMAIL and ADMIN_PASSWORD must be provided together."
        )
        return {"action": "skipped", "reason": "incomplete_configuration"}

    if "@" not in norm_email or "." not in norm_email.split("@", 1)[-1]:
        logger.warning("Admin bootstrap skipped: ADMIN_EMAIL is not a valid email address.")
        return {"action": "skipped", "reason": "invalid_email"}

    if pw.upper().startswith(_PLACEHOLDER_PREFIXES):
        logger.warning("Admin bootstrap skipped: ADMIN_PASSWORD appears to be a placeholder value.")
        return {"action": "skipped", "reason": "placeholder_password"}

    if len(pw) < 8:
        logger.warning("Admin bootstrap skipped: ADMIN_PASSWORD must be at least 8 characters long.")
        return {"action": "skipped", "reason": "password_too_short"}

    if len(pw.encode("utf-8")) > 72:
        logger.warning("Admin bootstrap skipped: ADMIN_PASSWORD exceeds bcrypt 72-byte limit.")
        return {"action": "skipped", "reason": "password_too_long"}

    existing = db.query(User).filter(User.email == norm_email).first()
    if existing:
        if existing.role == "admin":
            logger.info(
                "Admin bootstrap: admin account '%s' already exists; leaving password unchanged.",
                norm_email,
            )
            return {"action": "exists", "role": existing.role}

        logger.warning(
            "Admin bootstrap skipped: account '%s' already exists with role='%s'; refusing to overwrite password or escalate role.",
            norm_email,
            existing.role,
        )
        return {"action": "conflict_non_admin", "role": existing.role}

    admin_user = User(
        email=norm_email,
        full_name=(raw_name or "TWINX System Admin").strip(),
        hashed_password=hash_password(pw),
        role="admin",
        is_active=True,
    )
    try:
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
    except IntegrityError:
        db.rollback()
        logger.info(
            "Admin bootstrap: account '%s' was created concurrently; leaving existing record unchanged.",
            norm_email,
        )
        return {"action": "exists", "role": "admin"}

    record_audit_log(
        db,
        action="admin_bootstrap",
        entity_type="user",
        entity_id=admin_user.id,
        user_id=admin_user.id,
        user_email=admin_user.email,
        details={"source": "env_bootstrap", "role": "admin"},
    )
    logger.info("Admin bootstrap: created admin account '%s'.", norm_email)
    return {"action": "created", "role": "admin"}


if __name__ == "__main__":
    # Manual CLI usage (after alembic upgrade head):
    #   cd backend && python -m app.services.bootstrap
    from app.core.database import SessionLocal

    _settings = get_settings()
    _settings.validate_runtime_security()
    _db = SessionLocal()
    try:
        result = bootstrap_admin_user(_db)
        print(f"Bootstrap result: {result['action']}")
    finally:
        _db.close()
