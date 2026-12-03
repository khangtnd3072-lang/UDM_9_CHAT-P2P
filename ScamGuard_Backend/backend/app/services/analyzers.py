import unicodedata

import httpx
from fastapi import HTTPException
from pydantic import ValidationError

from ..schemas import AnalysisResult


def analyze(settings, scan_type, content):
    if settings.analyzer_mode == "pending":
        return None, "pending"

    if settings.analyzer_mode == "demo":
        return demo_analysis(scan_type, content), "demo_rules_v1"

    endpoint = settings.sms_analyzer_url if scan_type == "sms" else settings.url_analyzer_url
    if not endpoint:
        raise HTTPException(503, "Chưa cấu hình địa chỉ bộ phân tích.")
    payload = {"text": content} if scan_type == "sms" else {"url": content}
    try:
        with httpx.Client(timeout=10, follow_redirects=False, trust_env=False) as client:
            response = client.post(endpoint, json=payload)
            response.raise_for_status()
        result = AnalysisResult.model_validate(response.json())
    except (httpx.HTTPError, ValueError, ValidationError):
        raise HTTPException(503, "Bộ phân tích chưa sẵn sàng hoặc trả dữ liệu sai.") from None
    return result, "remote_sms" if scan_type == "sms" else "remote_url"


def demo_analysis(scan_type, content):
    # Quy tắc minh họa để thử kết nối, không phải mô hình AI đã huấn luyện.
    normalized = unicodedata.normalize("NFD", content.casefold())
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
    normalized = normalized.replace("đ", "d")
    if scan_type == "sms":
        markers = ("trung thuong", "chuyen tien", "cung cap otp", "mat khau", "khoa tai khoan")
    else:
        markers = ("xn--", "@", "free-gift", "verify-account", "login-bank")
    matches = [marker for marker in markers if marker in normalized]
    score = min(100, len(matches) * 35)
    level = "high" if score >= 70 else ("medium" if score >= 35 else "low")
    return AnalysisResult(
        risk_level=level,
        risk_score=score,
        reasons=["Quy tắc demo trùng dấu hiệu: " + marker for marker in matches],
    )
