from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from psycopg.types.json import Jsonb

from ..dependencies import get_connection, get_owner_id
from ..schemas import HistoryResponse, RecordResponse, SmsRequest, UrlRequest
from ..services import records
from ..services.analyzers import analyze

router = APIRouter(prefix="/api/v1", tags=["SMS và URL"])


@router.post("/sms", response_model=RecordResponse, status_code=201)
def store_sms(
    payload: SmsRequest,
    owner_id=Depends(get_owner_id),
    conn=Depends(get_connection),
):
    fingerprint = records.request_hash("sms", payload.text, payload.sender, "store")
    previous = records.find_request(conn, owner_id, payload.request_id, fingerprint)
    if previous is not None:
        return previous
    return records.save_record(
        conn, owner_id, payload.request_id, fingerprint, "sms",
        payload.text, payload.sender, None, "pending",
    )


@router.post("/scans/sms", response_model=RecordResponse, status_code=201)
def scan_sms(
    payload: SmsRequest,
    request: Request,
    owner_id=Depends(get_owner_id),
    conn=Depends(get_connection),
):
    fingerprint = records.request_hash("sms", payload.text, payload.sender, "scan")
    previous = records.find_request(conn, owner_id, payload.request_id, fingerprint)
    if previous is not None:
        return previous
    result, engine = analyze(request.app.state.settings, "sms", payload.text)
    return records.save_record(
        conn, owner_id, payload.request_id, fingerprint, "sms",
        payload.text, payload.sender, result, engine,
    )


@router.post("/scans/url", response_model=RecordResponse, status_code=201)
def scan_url(
    payload: UrlRequest,
    request: Request,
    owner_id=Depends(get_owner_id),
    conn=Depends(get_connection),
):
    content = str(payload.url)
    fingerprint = records.request_hash("url", content, None, "scan")
    previous = records.find_request(conn, owner_id, payload.request_id, fingerprint)
    if previous is not None:
        return previous
    result, engine = analyze(request.app.state.settings, "url", content)
    return records.save_record(
        conn, owner_id, payload.request_id, fingerprint, "url", content, None, result, engine,
    )


@router.get("/scans/history", response_model=HistoryResponse, tags=["Lịch sử"])
def list_history(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    before_id: Annotated[int | None, Query(ge=1)] = None,
    scan_type: Annotated[str | None, Query(pattern="^(sms|url)$")] = None,
    owner_id=Depends(get_owner_id),
    conn=Depends(get_connection),
):
    rows = conn.execute(
        f"""SELECT {records.PUBLIC_COLUMNS} FROM scan_records
            WHERE owner_id = %s
              AND (%s::bigint IS NULL OR id < %s)
              AND (%s::text IS NULL OR scan_type = %s)
            ORDER BY id DESC LIMIT %s""",
        (owner_id, before_id, before_id, scan_type, scan_type, limit + 1),
    ).fetchall()
    more = len(rows) > limit
    items = rows[:limit]
    return {"items": items, "next_before_id": items[-1]["id"] if more else None}


@router.get("/scans/{record_id}", response_model=RecordResponse, tags=["Lịch sử"])
def read_record(
    record_id: Annotated[int, Path(ge=1)],
    owner_id=Depends(get_owner_id),
    conn=Depends(get_connection),
):
    return records.get_record(conn, owner_id, record_id)


@router.post("/sms/{record_id}/analyze", response_model=RecordResponse)
def analyze_saved_sms(
    record_id: Annotated[int, Path(ge=1)],
    request: Request,
    owner_id=Depends(get_owner_id),
    conn=Depends(get_connection),
):
    row = records.get_record(conn, owner_id, record_id)
    if row["scan_type"] != "sms":
        raise HTTPException(409, "Bản ghi này là URL.")
    if row["analysis_status"] == "completed":
        return row
    result, engine = analyze(request.app.state.settings, "sms", row["content"])
    if result is None:
        return row
    conn.execute(
        """UPDATE scan_records
           SET analysis_status = 'completed', risk_level = %s,
               risk_score = %s, reasons = %s, engine = %s
           WHERE id = %s AND owner_id = %s AND analysis_status = 'pending'""",
        (result.risk_level, result.risk_score, Jsonb(result.reasons), engine, record_id, owner_id),
    )
    conn.commit()
    return records.get_record(conn, owner_id, record_id)
