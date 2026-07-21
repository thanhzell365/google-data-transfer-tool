# Walkthrough: Google Data Transfer App (GUI)

Tài liệu này tổng hợp kết quả phát triển ứng dụng Windows GUI tự động chuyển đổi dữ liệu Google Drive và Google Photos (dung lượng ~1TB) cuốn chiếu để tối ưu dung lượng đĩa trống.

---

## 1. Các thay đổi và thành phần đã phát triển

Ứng dụng được xây dựng thành công trong cấu trúc package `src`:

1.  **File cấu hình:**
    *   [requirements.txt](file:///d:/Antigravity/DATA_MOVE_GOOGLE/requirements.txt): Cấu hình các thư viện Python chuyên biệt như `customtkinter`, `piexif`, `mutagen`, `google-api-python-client`.
2.  **Bộ tiện ích & Database:**
    *   [src/utils/disk_utils.py](file:///d:/Antigravity/DATA_MOVE_GOOGLE/src/utils/disk_utils.py): Script kiểm tra dung lượng ổ đĩa trống để kích hoạt cơ chế bảo vệ (ngừng xử lý nếu đĩa dưới 20GB).
    *   [src/core/db.py](file:///d:/Antigravity/DATA_MOVE_GOOGLE/src/core/db.py): Database SQLite nhỏ lưu lịch sử ảnh/video đã tải lên thành công để hỗ trợ tính năng tiếp tục khi đứt quãng (Resume Capability).
3.  **Bộ xử lý dữ liệu cốt lõi:**
    *   [src/core/metadata_processor.py](file:///d:/Antigravity/DATA_MOVE_GOOGLE/src/core/metadata_processor.py): Giải mã thông tin từ tệp JSON Takeout (ngày chụp, vị trí GPS) và ghi trực tiếp vào EXIF ảnh (JPG/JPEG) hoặc metadata video.
    *   [src/core/photo_uploader.py](file:///d:/Antigravity/DATA_MOVE_GOOGLE/src/core/photo_uploader.py): Cấu hình xác thực OAuth và tải ảnh đã xử lý lên Google Photos thông qua API.
    *   [src/core/rclone_wrapper.py](file:///d:/Antigravity/DATA_MOVE_GOOGLE/src/core/rclone_wrapper.py): Wrapper bọc lệnh Rclone CLI để sao chép trực tiếp Google Drive, đồng thời parse thông tin tiến trình (`%`, tốc độ, thời gian còn lại) từ luồng xuất standard output.
4.  **Giao diện đồ họa (GUI) & Tích hợp:**
    *   [src/gui/app_gui.py](file:///d:/Antigravity/DATA_MOVE_GOOGLE/src/gui/app_gui.py): Giao diện CustomTkinter với 2 Tab (Google Drive và Google Photos), thiết lập Dark Mode mặc định, xử lý các nút bấm đăng nhập, chọn thư mục, hiển thị log và progress bar.
    *   [src/main.py](file:///d:/Antigravity/DATA_MOVE_GOOGLE/src/main.py): Điểm khởi chạy chính.

---

## 2. Kết quả kiểm thử tự động (Unit Tests)

Tất cả các bài kiểm thử TDD viết cho các module đã được chạy và hoàn thành xuất sắc (`PASS` 100%):

```text
============================= test session starts =============================
platform win32 -- Python 3.14.4, pytest-9.1.1, pluggy-1.6.0
collected 4 items

tests/test_disk_utils.py::test_check_free_space PASSED                   [ 25%]
tests/test_db.py::test_db_operations PASSED                              [ 50%]
tests/test_metadata_processor.py::test_process_metadata PASSED           [ 75%]
tests/test_photo_uploader.py::test_photo_upload_flow PASSED              [100%]

============================== 4 passed in 0.92s ==============================
```

---

## 3. Hướng dẫn sử dụng nhanh

1.  **Chạy ứng dụng:**
    Chạy lệnh dưới đây tại thư mục gốc của dự án:
    ```bash
    python -m src.main
    ```
2.  **Sao chép Google Drive:**
    *   Mở tab **Google Drive**.
    *   Nhấp chọn đăng nhập tài khoản Nguồn và tài khoản Đích để cấp quyền OAuth.
    *   **QUAN TRỌNG (Tối ưu tốc độ):** Hãy vào Google Drive tài khoản Nguồn (Cũ) và thực hiện **Chia sẻ (Share)** thư mục nguồn cần sao chép sang email tài khoản Đích (Mới) với quyền đọc hoặc chỉnh sửa. Điều này kích hoạt tính năng **Server-side Copy** trực tiếp giữa các đám mây với tốc độ cực nhanh mà không tốn băng thông máy của bạn.
    *   Nhấp **BẮT ĐẦU SAO CHÉP DRIVE**.
3.  **Sao chép Google Photos (Cuốn chiếu):**
    *   Nhấp **Mở trang Google Takeout** để yêu cầu xuất ảnh (lựa chọn chỉ chọn Photos, xuất các file ZIP 50GB).
    *   Nhấp **Chọn file client_secrets.json** (tệp cấu hình API Google Cloud Console bạn tải về từ tài khoản mới).
    *   Nhấp **Chọn thư mục chứa ZIP Takeout** đã tải về.
    *   Nhấp **BẮT ĐẦU UPLOAD PHOTOS** để bắt đầu quy trình tự động: giải nén -> ghi đè metadata -> upload -> xóa file tạm dọn dẹp ổ cứng.
