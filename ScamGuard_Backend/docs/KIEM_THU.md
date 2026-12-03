# Kết quả kiểm thử bản bàn giao

Ngày kiểm tra 15/11/2026.
Môi trường Python 3.12, FastAPI 0.141.1, Pydantic 2.13.4,
Psycopg 3.3.9 và PostgreSQL 16.2. API được gọi bằng HTTP trên Uvicorn.

Đã chạy 11 nhóm kiểm thử tích hợp thành công.
Đầu ra gốc nằm tại KET_QUA_TEST.txt.
OpenAPI xuất từ API đang chạy nằm tại openapi.json.

| Nhóm kiểm thử | Kết quả |
| --- | --- |
| Health, readiness, Swagger và OpenAPI | Đạt |
| Lưu SMS rồi đọc lại qua API và truy vấn SQL | Đạt |
| Quét SMS và URL ở chế độ demo | Đạt |
| Kiểm tra đầu vào và token | Đạt |
| Ngăn thiết bị khác xem hoặc phân tích dữ liệu | Đạt |
| Gửi lại request và phát hiện request_id xung đột | Đạt |
| Sáu yêu cầu lưu cùng SMS gửi đồng thời | Chỉ có một bản ghi |
| Phân trang lịch sử và giới hạn số lượng | Đạt |
| Phân tích SMS đã lưu và đọc sau khi khởi động lại API | Đạt |
| Tích hợp HTTP với dịch vụ thử nghiệm, lỗi 500, kết quả sai | Đạt |
| Chế độ chờ phân tích | Đạt |

Mô-đun remote được kiểm tra bằng dịch vụ HTTP giả lập có kiểm soát.
Chưa có kiểm thử với mô-đun AI/URL thật của nhóm, ứng dụng Android,
Docker Desktop trên Windows hoặc máy chủ online.
Đã kiểm tra mã nguồn khởi chạy trực tiếp với PostgreSQL thật.
