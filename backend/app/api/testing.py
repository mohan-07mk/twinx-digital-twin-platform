from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.core.logging import record_audit_log
from app.models.entities import ECUModule, TestCase, TestExecution, TestSuite, User
from app.schemas.api_schemas import (
    TestExecuteRequest,
    TestExecutionOut,
    TestSuiteCreate,
    TestSuiteOut,
)
from app.services.reports import build_csv_report, build_pdf_report
from app.testing.framework import execute_test_suite

router = APIRouter(prefix="/tests", tags=["Automated Testing"])


@router.get("", response_model=List[TestSuiteOut])
def list_test_suites(db: Session = Depends(get_db)):
    return db.query(TestSuite).order_by(TestSuite.id.asc()).all()


@router.post("/suites", response_model=TestSuiteOut)
def create_test_suite(
    payload: TestSuiteCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    if db.query(TestSuite).filter(TestSuite.suite_code == payload.suite_code).first():
        raise HTTPException(status_code=400, detail="Suite code already exists")
    suite = TestSuite(
        suite_code=payload.suite_code.strip(),
        name=payload.name.strip(),
        description=payload.description,
        category=payload.category,
    )
    db.add(suite)
    db.commit()
    db.refresh(suite)
    return suite


@router.post("/execute", response_model=List[TestExecutionOut])
def run_tests(
    payload: TestExecuteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    q = db.query(TestCase)
    if payload.test_case_ids:
        q = q.filter(TestCase.id.in_(payload.test_case_ids))
    elif payload.suite_id:
        q = q.filter(TestCase.suite_id == payload.suite_id)
    cases = q.order_by(TestCase.test_code.asc()).all()
    if not cases:
        raise HTTPException(status_code=404, detail="No test cases found to execute")

    ecu = None
    if payload.ecu_id:
        ecu = db.query(ECUModule).filter(ECUModule.id == payload.ecu_id).first()
        if not ecu:
            raise HTTPException(status_code=404, detail="ECU not found")
    else:
        ecu = db.query(ECUModule).order_by(ECUModule.id.asc()).first()

    executions = execute_test_suite(db, cases, ecu=ecu, executed_by=user.email)
    record_audit_log(
        db, "tests_execute", "test_suite", payload.suite_id or "all",
        user.id, user.email,
        {"total": len(executions), "passed": sum(1 for e in executions if e.status == "PASS")},
    )
    tc_map = {c.id: c for c in cases}
    return [
        TestExecutionOut(
            id=e.id,
            run_id=e.run_id,
            test_case_id=e.test_case_id,
            test_code=tc_map[e.test_case_id].test_code if e.test_case_id in tc_map else None,
            test_name=tc_map[e.test_case_id].name if e.test_case_id in tc_map else None,
            category=tc_map[e.test_case_id].category if e.test_case_id in tc_map else None,
            ecu_id=e.ecu_id,
            status=e.status,
            expected_value=e.expected_value,
            actual_value=e.actual_value,
            error_details=e.error_details,
            duration_ms=e.duration_ms,
            executed_by=e.executed_by,
            executed_at=e.executed_at,
        )
        for e in executions
    ]


@router.get("/results", response_model=List[TestExecutionOut])
def get_test_results(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(TestExecution, TestCase)
        .join(TestCase, TestExecution.test_case_id == TestCase.id)
        .order_by(TestExecution.executed_at.desc())
        .limit(limit)
        .all()
    )
    return [
        TestExecutionOut(
            id=ex.id,
            run_id=ex.run_id,
            test_case_id=ex.test_case_id,
            test_code=tc.test_code,
            test_name=tc.name,
            category=tc.category,
            ecu_id=ex.ecu_id,
            status=ex.status,
            expected_value=ex.expected_value,
            actual_value=ex.actual_value,
            error_details=ex.error_details,
            duration_ms=ex.duration_ms,
            executed_by=ex.executed_by,
            executed_at=ex.executed_at,
        )
        for ex, tc in rows
    ]


@router.get("/reports")
def export_test_report(
    format: str = Query(default="csv", pattern="^(csv|pdf)$"),
    db: Session = Depends(get_db),
):
    if format == "pdf":
        pdf_bytes = build_pdf_report(db, "tests")
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="twinx_test_report.pdf"'},
        )
    csv_bytes = build_csv_report(db, "tests")
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="twinx_test_report.csv"'},
    )
