import hashlib
import json

from fastapi import HTTPException
from psycopg.types.json import Jsonb


PUBLIC_COLUMNS = """id, request_id, scan_type, content, sender, analysis_status,
                    risk_level, risk_score, reasons, engine, created_at"""


def request_hash(scan_type, content, sender, operation):
    payload = json.dumps(
        [scan_type, content, sender, operation], ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def find_request(conn, owner_id, request_id, fingerprint):
    row = conn.execute(
        f"SELECT {PUBLIC_COLUMNS}, request_hash FROM scan_records "
        "WHERE owner_id = %s AND request_id = %s",
        (owner_id, request_id),
    ).fetchone()
    if row is not None and row["request_hash"] != fingerprint:
        raise HTTPException(409, "request_id đã được dùng cho yêu cầu khác.")
    return row


def save_record(conn, owner_id, request_id, fingerprint, scan_type, content, sender, result, engine):
    status = "completed" if result is not None else "pending"
    row = conn.execute(
        f"""INSERT INTO scan_records
            (owner_id, request_id, request_hash, scan_type, content, sender,
             analysis_status, risk_level, risk_score, reasons, engine)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (owner_id, request_id) DO NOTHING
            RETURNING {PUBLIC_COLUMNS}""",
        (
            owner_id, request_id, fingerprint, scan_type, content, sender, status,
            result.risk_level if result else None,
            result.risk_score if result else None,
            Jsonb(result.reasons if result else []), engine,
        ),
    ).fetchone()
    if row is None:
        row = find_request(conn, owner_id, request_id, fingerprint)
    # Commit trước khi trả HTTP thành công, kể cả khi thư viện thay đổi xử lý dependency.
    conn.commit()
    return row


def get_record(conn, owner_id, record_id):
    row = conn.execute(
        f"SELECT {PUBLIC_COLUMNS} FROM scan_records WHERE owner_id = %s AND id = %s",
        (owner_id, record_id),
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Không tìm thấy bản ghi.")
    return row
