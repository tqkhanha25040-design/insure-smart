# Công khai INSURE SMART và bật bảng Top 3

Ứng dụng dùng Supabase để lưu điểm lâu dài. Không đưa khóa Supabase vào mã nguồn công khai.

## 1. Tạo bảng điểm

1. Tạo project tại Supabase.
2. Mở **SQL Editor**, chạy nội dung trong `supabase_schema.sql`.
3. Trong **Project Settings → API Keys**, sao chép Project URL và Secret key (`sb_secret_...`). Giữ kín Secret key.

Nếu bảng `leaderboard_scores` đã được tạo từ trước, chạy phần `ALTER TABLE` trong `supabase_schema.sql` để thêm cột thời gian trước khi triển khai phiên bản mới. Các lượt chơi cũ không có dữ liệu thời gian sẽ hiển thị “Chưa có”; khi bằng điểm, lượt có thời gian đã ghi nhận sẽ được xếp trước.

## 2. Đưa mã nguồn lên GitHub

Tạo repository công khai trên GitHub, sau đó chạy trong Terminal ở thư mục dự án (thay URL bằng repository của bạn):

```powershell
git init
git add .
git commit -m "Prepare INSURE SMART deployment"
git branch -M main
git remote add origin https://github.com/your-account/your-repository.git
git push -u origin main
```

Không đẩy thư mục môi trường ảo hoặc file secrets; `.gitignore` đã loại trừ các mục này.

## 3. Deploy lên Streamlit Community Cloud

1. Đăng nhập Streamlit Community Cloud bằng GitHub và chọn **Create app**.
2. Chọn repository, nhánh và file `main.py`.
3. Trong **App settings → Secrets**, thêm:

   ```toml
   SUPABASE_URL = "https://your-project.supabase.co"
   SUPABASE_SECRET_KEY = "sb_secret_your-secret-key"
   ```

4. Deploy ứng dụng. Streamlit sẽ cấp URL để chia sẻ.

Khi người chơi hoàn thành game hoặc hết giờ, điểm và thời gian hoàn thành được lưu. Bảng xếp hạng ưu tiên điểm cao; nếu bằng điểm, người hoàn thành nhanh hơn được xếp trên. Top 3 xuất hiện ở trang chào và tự cập nhật mỗi 10 giây. Nickname, điểm và thời gian sẽ công khai trên bảng.
