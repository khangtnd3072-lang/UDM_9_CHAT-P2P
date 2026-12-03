# ScamGuard Backend cho thành viên 2

Bản bổ sung để Android có API gửi và lưu SMS, kiểm tra SMS/URL, đọc lịch sử.
Bắt đầu bằng hướng dẫn dưới đây. Hợp đồng API nằm tại **docs/API.md**.
Các thử nghiệm dùng SMS và URL giả lập.

## 1. Chạy nhanh trên Windows bằng Docker Desktop

Cài Python 3.11 hoặc 3.12 và Docker Desktop. Mở Docker Desktop trước.
Giải nén, mở PowerShell tại thư mục có compose.yaml rồi chạy:

```powershell
py setup_env.py
docker compose up --build -d
docker compose logs api
```

Chờ log có dòng `Application startup complete`.
Ứng dụng tự tạo bảng PostgreSQL khi khởi động.
Mở các địa chỉ sau trên máy chạy Backend:

- http://localhost:8000/docs — Swagger để thử API.
- http://localhost:8000/health — kiểm tra tiến trình HTTP.
- http://localhost:8000/ready — kiểm tra kết nối PostgreSQL và chế độ phân tích.

Nếu API chưa lên, chạy `docker compose logs api db` để xem lỗi.
Nếu cổng 5432 đã có PostgreSQL cài sẵn, đổi cổng bên trái thành
`127.0.0.1:5433:5432` trong compose.yaml. Khi dùng toàn bộ Docker,
API vẫn gọi db:5432 bên trong Docker.

Sau khi sửa mã nguồn, chạy lại `docker compose up --build -d`.
Dừng bằng `docker compose stop`. Dữ liệu nằm trong Docker volume postgres_data
và được giữ lại khi dừng hoặc tạo lại container.

## 2. Thử luồng lưu SMS trong Swagger

1. Mở /docs. Gọi **POST /api/v1/clients**, bấm Try it out rồi Execute.
2. Sao chép access_token trong kết quả. Lưu token này ở ứng dụng để dùng lần sau.
3. Bấm **Authorize**, dán token vào ô Value rồi xác nhận.
4. Gọi **POST /api/v1/sms** bằng JSON sau.

```json
{
  "request_id": "635eaac3-8c07-4d97-84d6-063e90b264b8",
  "text": "Tin nhắn thử nghiệm từ Android",
  "sender": "TEST"
}
```

HTTP 201 nghĩa là bản ghi đã được commit vào PostgreSQL.
Bản ghi mới có analysis_status=pending và risk_score=null.
Gọi **GET /api/v1/scans/history** để thấy SMS vừa lưu.
Gọi lại với cùng request_id và cùng dữ liệu sẽ trả cùng id.
Mỗi SMS mới cần một request_id mới. Android có thể dùng UUID.randomUUID().toString().
Giữ nguyên UUID khi gửi lại do mất mạng để tránh lưu trùng.

Muốn phân tích SMS đã lưu, gọi **POST /api/v1/sms/{record_id}/analyze**.
Hoặc dùng **POST /api/v1/scans/sms** để phân tích và lưu trong một bước.

## 3. Địa chỉ gửi cho các bạn làm Android

| Thiết bị gọi API | Base URL sau khi Backend đã chạy |
| --- | --- |
| Chính máy chạy Backend | http://localhost:8000/ |
| Android Emulator mặc định trong Android Studio | http://10.0.2.2:8000/ |
| Điện thoại hoặc máy khác cùng Wi-Fi | http://IP_MAY_CHAY_BACKEND:8000/ |

Dùng `ipconfig` trên Windows để lấy IPv4 của máy chạy Backend, ví dụ
192.168.1.12. Khi đó base URL là http://192.168.1.12:8000/.
Đổi IP trong cấu hình Android, không dùng localhost của điện thoại.
Nếu Windows hỏi quyền mạng, cho phép ứng dụng trong mạng Private mà bạn đang dùng.
Kiểm tra /health bằng trình duyệt trên điện thoại trước khi kiểm tra mã Android.

Android cần quyền INTERNET trong AndroidManifest.xml.
Với HTTP nội bộ khi phát triển, đặt `android:usesCleartextTraffic="true"`
trong manifest của build debug. Khi đưa lên máy chủ, dùng HTTPS.
CORS chỉ áp dụng cho trình duyệt web, không thay thế quyền INTERNET của Android.

Đây là địa chỉ mẫu phụ thuộc máy chạy Backend. Gói mã nguồn chưa có tên miền
API online cố định. Muốn các bạn gọi từ mạng khác cần triển khai API lên máy chủ
cùng một PostgreSQL dùng chung và cung cấp URL HTTPS của máy chủ đó.

## 4. Chế độ phân tích

setup_env.py tạo .env với ANALYZER_MODE=demo để nhóm thử toàn bộ luồng ngay.
Mọi kết quả demo có engine=demo_rules_v1. Đây là quy tắc từ khóa minh họa.
Điểm demo chỉ phục vụ thử tích hợp, chưa dùng làm kết luận về độ an toàn.

- **pending** — lưu yêu cầu, chờ phân tích, mức rủi ro và điểm đều null.
- **demo** — phân tích minh họa bằng quy tắc trong services/analyzers.py.
- **remote** — gọi hai dịch vụ phân tích do nhóm cung cấp.

Để tích hợp mô-đun thật, trong .env đặt:

```dotenv
ANALYZER_MODE=remote
SMS_ANALYZER_URL=http://DIA_CHI_DICH_VU_SMS:PORT/predict
URL_ANALYZER_URL=http://DIA_CHI_DICH_VU_URL:PORT/predict
```

Sau đó chạy lại `docker compose up --build -d`.
Nếu dịch vụ nằm trên máy Windows chạy Docker Desktop, dùng host.docker.internal
thay cho localhost trong URL cấu hình của container.
Định dạng request và response cần thống nhất nằm trong docs/API.md.
Mã nguồn hai mô-đun thật chưa được cung cấp trong cuộc trao đổi này.

## 5. Chạy Python trực tiếp và PostgreSQL đã có sẵn

Tạo một cơ sở dữ liệu rỗng tên scamguard bằng pgAdmin.
Chạy `py setup_env.py`, sửa DATABASE_URL trong .env thành chuỗi kết nối thực tế.
Mật khẩu chứa ký tự đặc biệt cần URL encode.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Khi dùng Docker cho PostgreSQL nhưng chạy Python bên ngoài, DATABASE_URL dùng
localhost và cổng host của PostgreSQL. Khi chạy cả hai bằng Docker thì API dùng db.

## 6. Dữ liệu và xác thực

Mỗi lần đăng ký thiết bị, Backend cấp một Bearer token ngẫu nhiên.
PostgreSQL chỉ lưu SHA-256 của token. Các API nghiệp vụ chỉ đọc và ghi dữ liệu
thuộc token hiện tại. Android giữ token để đọc lại lịch sử sau khi mở lại ứng dụng.
Đăng ký token mới tạo một lịch sử riêng. Chưa có chức năng khôi phục token bị mất.

SMS được lưu nguyên văn trong cột content để nhóm hoàn thiện luồng lưu trữ.
Nên demo bằng nội dung giả lập. Trước khi dùng dữ liệu người dùng thật, nhóm cần
thống nhất sự đồng ý lưu SMS, thời hạn lưu và bảo vệ dữ liệu trên máy chủ.

Bản này dùng bảng clients và scan_records. Nếu bạn từng chạy init.sql tuần 1
để tạo scan_history, bảng cũ vẫn còn và chưa được chuyển dữ liệu sang bảng mới.

## 7. Đưa lên GitHub nhóm

Sao chép thư mục backend, database, docs cùng các tệp cấu hình cần thiết
vào kho nhóm. Giữ .gitignore để .env và mật khẩu không được commit.
Đọc docs/GIT.md để thực hiện trên nhánh feature/backend-api.

Gói này đã chuẩn bị mã nguồn và tài liệu. Chưa push vào GitHub nhóm vì
chưa có URL kho và quyền ghi vào kho.

## 8. Kiểm thử lại

Tạo PostgreSQL dành riêng cho kiểm thử, rồi cài thư viện trong requirements.txt.

```powershell
$env:TEST_DATABASE_URL = "postgresql://USER:PASSWORD@localhost:5432/scamguard_test"
.\.venv\Scripts\python.exe tests/integration.py
```

Bộ kiểm thử dùng HTTP thật và PostgreSQL, bao gồm lưu dữ liệu, phân quyền,
gửi lại đồng thời, phân trang, khởi động lại API và xử lý lỗi dịch vụ phân tích.
Bộ kiểm thử tự tạo hai thiết bị tạm và xóa riêng dữ liệu của chúng khi hoàn tất.
Dịch vụ phân tích trong kiểm thử là dịch vụ giả lập có kiểm soát.

Chi tiết kết quả thực tế của bản bàn giao nằm trong docs/KIEM_THU.md.

Có thể import docs/ScamGuard.postman_collection.json vào Postman.
Request đăng ký thiết bị tự lưu token vào biến của collection.
Mỗi lần gửi request mẫu dùng UUID mới.
