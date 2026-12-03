from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, field_validator

SmsText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]


class ClientResponse(BaseModel):
    client_id: UUID
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class SmsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID = Field(description="UUID do Android tạo và giữ nguyên khi gửi lại yêu cầu.")
    text: SmsText
    sender: str | None = Field(default=None, max_length=100)

    @field_validator("text", "sender")
    @classmethod
    def reject_null_bytes(cls, value):
        if value is not None and "\x00" in value:
            raise ValueError("Dữ liệu không được chứa ký tự NUL.")
        return value


class UrlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    url: HttpUrl = Field(max_length=2048)


class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    risk_level: Literal["low", "medium", "high"]
    risk_score: int = Field(ge=0, le=100, strict=True)
    reasons: list[Annotated[str, StringConstraints(max_length=500)]] = Field(max_length=20)


class RecordResponse(BaseModel):
    id: int
    request_id: UUID
    scan_type: Literal["sms", "url"]
    content: str
    sender: str | None
    analysis_status: Literal["pending", "completed"]
    risk_level: Literal["low", "medium", "high"] | None
    risk_score: int | None
    reasons: list[str]
    engine: str
    created_at: datetime


class HistoryResponse(BaseModel):
    items: list[RecordResponse]
    next_before_id: int | None
