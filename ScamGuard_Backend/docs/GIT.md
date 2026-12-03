# Đưa phần Backend lên GitHub nhóm

Cần URL kho GitHub và quyền cộng tác viên do nhóm cấp.
Trong PowerShell, tại thư mục muốn chứa kho, chạy lệnh sau và thay URL_KHO_NHOM.

```powershell
git clone URL_KHO_NHOM
```

Mở thư mục kho vừa tải trong VS Code. Tạo nhánh từ develop nếu nhóm đang dùng
develop làm nhánh tích hợp.

```powershell
git switch develop
git pull --ff-only
git switch -c feature/backend-api
```

Nếu nhánh feature/backend-api đã có, chuyển sang nhánh đó rồi pull thay vì tạo lại.
Nếu nhóm chỉ có main thì thống nhất nhánh gốc với nhóm trước khi tạo nhánh.

Sao chép backend/, database/, docs/, tests/, setup_env.py, requirements liên quan,
Dockerfile, compose.yaml, .env.example và .dockerignore từ bản bàn giao.
Gộp các mục bỏ qua vào .gitignore hiện có của nhóm.
Đối chiếu tệp trùng trước khi ghi đè mã nhóm đang làm.
Đặt các tệp ở gốc kho như gói ZIP để đường dẫn cấu hình hoạt động.

Kiểm tra các tệp trước khi commit.

```powershell
git status --short
git diff
git add backend database docs tests setup_env.py Dockerfile compose.yaml .env.example .dockerignore .gitignore README.md
git diff --cached --stat
git commit -m "Add ScamGuard backend SMS storage and scan APIs"
git push -u origin feature/backend-api
```

Không thêm .env vào commit. README của nhóm có thể cần gộp nội dung hướng dẫn
thay vì thay toàn bộ. Sau khi push, tạo Pull Request vào nhánh tích hợp của nhóm.
Gửi nhóm link nhánh, địa chỉ Backend đang chạy và docs/API.md.
