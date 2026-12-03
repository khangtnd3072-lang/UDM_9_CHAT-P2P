import hashlib
import secrets
from uuid import uuid4

from fastapi import APIRouter, Depends

from ..dependencies import get_connection
from ..schemas import ClientResponse

router = APIRouter(prefix="/api/v1", tags=["Thiết bị"])


@router.post("/clients", response_model=ClientResponse, status_code=201)
def register_client(conn=Depends(get_connection)):
    client_id = uuid4()
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    conn.execute(
        "INSERT INTO clients (id, token_hash) VALUES (%s, %s)", (client_id, token_hash)
    )
    conn.commit()
    return ClientResponse(client_id=client_id, access_token=token)
