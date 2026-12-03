# Hợp đồng API ScamGuard

Mọi endpoint bên dưới thuộc Backend Python FastAPI. Swagger tại /docs.
Base URL tùy máy chạy, ví dụ http://localhost:8000.
JSON dùng tên trường snake_case.

## Danh sách endpoint

| Phương thức | Đường dẫn | Mục đích | HTTP thành công |
| --- | --- | --- | --- |
| GET | /health | Kiểm tra tiến trình HTTP | 200 |
| GET | /ready | Kiểm tra PostgreSQL và chế độ phân tích | 200 |
| POST | /api/v1/clients | Cấp token cho một thiết bị mới | 201 |
| POST | /api/v1/sms | Lưu SMS để phân tích sau | 201 |
| POST | /api/v1/scans/sms | Phân tích và lưu SMS | 201 |
| POST | /api/v1/scans/url | Phân tích và lưu URL | 201 |
| POST | /api/v1/sms/{record_id}/analyze | Phân tích SMS đã lưu | 200 |
| GET | /api/v1/scans/history | Đọc lịch sử của thiết bị | 200 |
| GET | /api/v1/scans/{record_id} | Đọc chi tiết bản ghi của thiết bị | 200 |

## Cấp token

Gọi POST /api/v1/clients, không cần body. Kết quả có client_id, access_token,
token_type=bearer. Tất cả endpoint SMS, URL và lịch sử cần header:

```text
Authorization: Bearer ACCESS_TOKEN_CUA_THIET_BI
Content-Type: application/json
```

client_id là định danh để hiển thị hoặc đối chiếu.
Backend lấy chủ bản ghi từ token, không nhận owner_id do Android tự điền.

## Lưu hoặc phân tích SMS

POST /api/v1/sms và POST /api/v1/scans/sms nhận cùng cấu trúc:

```json
{
  "request_id": "635eaac3-8c07-4d97-84d6-063e90b264b8",
  "text": "Tin nhắn thử nghiệm",
  "sender": "TEST"
}
```

request_id bắt buộc là UUID, do Android sinh một lần cho mỗi thao tác mới.
text bắt buộc, sau khi bỏ khoảng trắng đầu/cuối dài từ 1 đến 10000 ký tự.
sender tùy chọn, tối đa 100 ký tự.
Không nhận ký tự NUL trong nội dung hoặc sender.

Gửi lại cùng request_id, cùng nội dung và cùng endpoint trả bản ghi cũ.
Dùng lại request_id cho dữ liệu khác hoặc đổi giữa thao tác lưu và quét trả 409.
POST /sms luôn lưu pending. Khi đã phân tích bản ghi này, gửi lại request cũ
sẽ thấy trạng thái hiện tại của cùng bản ghi.

## Phân tích URL

POST /api/v1/scans/url nhận:

```json
{
  "request_id": "d4f604ea-d139-4f32-bf46-b34dfc86736c",
  "url": "https://example.test/verify-account"
}
```

Chấp nhận URL đúng định dạng HTTP/HTTPS, tối đa 2048 ký tự.
Backend chuẩn hóa URL bằng Pydantic trước khi lưu.
Bản demo phân tích chuỗi URL, không tải nội dung trang.
Trong chế độ remote, Backend chuyển chuỗi đến dịch vụ URL do nhóm cấu hình.

## Kết quả bản ghi

Ví dụ cấu trúc một SMS vừa lưu. id và created_at do Backend cấp.

```json
{
  "id": 1,
  "request_id": "635eaac3-8c07-4d97-84d6-063e90b264b8",
  "scan_type": "sms",
  "content": "Tin nhắn thử nghiệm",
  "sender": "TEST",
  "analysis_status": "pending",
  "risk_level": null,
  "risk_score": null,
  "reasons": [],
  "engine": "pending",
  "created_at": "2026-11-15T03:00:00Z"
}
```

Khi completed, risk_level nhận low, medium hoặc high, risk_score là số nguyên
0–100, reasons là danh sách lý do, engine chỉ ra nguồn phân tích.
Điểm 0–100 là điểm do bộ phân tích cung cấp, không tự động coi là xác suất AI.
Android cần xử lý pending riêng và không hiển thị pending thành an toàn.

## Lịch sử

GET /api/v1/scans/history?limit=20&scan_type=sms

- limit mặc định 20, từ 1 đến 100.
- scan_type tùy chọn, sms hoặc url.
- before_id tùy chọn, lấy các bản ghi có id nhỏ hơn giá trị này.
- Kết quả có items và next_before_id.
- Khi next_before_id khác null, truyền giá trị đó ở lần đọc trang tiếp theo.
- Sắp xếp id giảm dần, chỉ chứa bản ghi của thiết bị đang xác thực.

Đọc chi tiết bằng GET /api/v1/scans/{record_id}.
Thiết bị khác gọi cùng id sẽ nhận 404.

## Tích hợp dịch vụ AI SMS và URL

Đặt ANALYZER_MODE=remote. Hai URL đích lấy từ cấu hình máy chủ.
Backend gửi POST đến SMS_ANALYZER_URL với {"text":"nội dung"}.
Backend gửi POST đến URL_ANALYZER_URL với {"url":"https://example.test/"}.

Cả hai dịch vụ cần trả JSON có đúng ba trường:

```json
{
  "risk_level": "high",
  "risk_score": 90,
  "reasons": ["Lý do đánh giá của mô-đun"]
}
```

risk_score phải là số nguyên 0–100. reasons tối đa 20 chuỗi, mỗi chuỗi tối đa
500 ký tự. Nếu mô-đun hiện trả nhãn hoặc xác suất khác, nhóm cần sửa adapter
services/analyzers.py để chuyển sang hợp đồng này trước khi tích hợp.
Timeout mỗi yêu cầu là 10 giây. Backend không tự theo chuyển hướng HTTP.

Khi dịch vụ lỗi hoặc trả sai hợp đồng, endpoint quét trả 503 và chưa lưu
bản ghi quét mới. Có thể dùng POST /sms trước để đảm bảo SMS đã được lưu,
sau đó gọi /sms/{record_id}/analyze để phân tích. Nếu phân tích sau bị lỗi,
SMS vẫn còn trạng thái pending để thử lại.

## Mã lỗi

| HTTP | Ý nghĩa |
| --- | --- |
| 401 | Thiếu token hoặc token không hợp lệ |
| 404 | Không có bản ghi thuộc thiết bị hiện tại |
| 409 | request_id xung đột hoặc yêu cầu phân tích SMS trên bản ghi URL |
| 422 | Dữ liệu đầu vào sai |
| 503 | PostgreSQL hoặc dịch vụ phân tích chưa sẵn sàng |

Lỗi có trường detail. Lỗi 422 của FastAPI có detail dạng danh sách,
các lỗi nghiệp vụ có detail dạng chuỗi.
