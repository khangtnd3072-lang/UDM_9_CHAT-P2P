import hashlib

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .database import connect

bearer = HTTPBearer(auto_error=False)


def get_connection(request: Request):
    with connect(request.app.state.settings.database_url) as conn:
        yield conn


def get_owner_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    conn=Depends(get_connection),
):
    if credentials is None:
        raise HTTPException(401, "Thiếu Bearer token.", headers={"WWW-Authenticate": "Bearer"})
    token_hash = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    row = conn.execute("SELECT id FROM clients WHERE token_hash = %s", (token_hash,)).fetchone()
    if row is None:
        raise HTTPException(401, "Token không hợp lệ.", headers={"WWW-Authenticate": "Bearer"})
    return row["id"]
