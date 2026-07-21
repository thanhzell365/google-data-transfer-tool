# Tài liệu thiết kế: Ứng dụng tự động sao chép Google Drive & Google Photos (Windows GUI)

Tài liệu này đặc tả thiết kế và kiến trúc cho ứng dụng Windows GUI hỗ trợ sao chép dữ liệu (dung lượng ~1TB) từ một tài khoản Google (Gmail cũ) sang tài khoản Google khác (Gmail mới) một cách tự động, an toàn và tối ưu hóa dung lượng ổ đĩa trống.

---

## 1. Mục tiêu & Phạm vi dự án
*   **Mục tiêu:** Chuyển đổi toàn bộ dữ liệu bao gồm cả Google Drive và Google Photos từ tài khoản nguồn sang tài khoản đích.
*   **Nền tảng:** Hệ điều hành Windows.
*   **Giao diện:** Giao diện đồ họa (GUI) dễ sử dụng.
*   **Giới hạn phần cứng:** Máy tính cá nhân có dung lượng ổ đĩa trống hạn chế (~300GB), yêu cầu thuật toán xử lý dữ liệu cuốn chiếu thông minh.
*   **Tần suất sử dụng:** Chuyển đổi một lần duy nhất (One-time Migration).

---

## 2. Giải pháp kỹ thuật (Giải pháp Lai - Hybrid)

Ứng dụng sẽ chia làm hai phần xử lý chuyên biệt nhằm tối ưu hóa băng thông, tốc độ và chất lượng dữ liệu:
1.  **Google Drive:** Sao chép trực tiếp từ đám mây sang đám mây (Cloud-to-Cloud) sử dụng công cụ **Rclone** làm lõi xử lý, không cần tải dữ liệu về máy tính cá nhân.
2.  **Google Photos:** Tải dữ liệu về máy tính bằng công cụ **Google Takeout** (được chia nhỏ thành các gói ZIP 50GB). Ứng dụng GUI sẽ tự động giải nén từng gói, khôi phục metadata ảnh/video (từ file JSON đi kèm do Google xuất) và tải lên tài khoản Google Photos đích bằng API. Sau khi tải lên thành công, chương trình tự động xóa file tạm để giải phóng ổ cứng trước khi chuyển sang gói ZIP tiếp theo.

---

## 3. Kiến trúc hệ thống & Công nghệ sử dụng

```mermaid
graph TD
    GUI[Giao diện GUI - Python CustomTkinter] --> DriveTab[Tab 1: Chuyển Google Drive]
    GUI --> PhotosTab[Tab 2: Chuyển Google Photos]
    
    DriveTab --> RcloneCore[Lõi Rclone CLI - rclone.exe]
    RcloneCore -->|Xác thực OAuth & Sao chép trực tiếp| GoogleDriveAPI[Google Drive Source -> Dest]
    
    PhotosTab --> TakeoutZip[Thư mục chứa File Zip Google Takeout]
    TakeoutZip --> MetadataProcessor[Bộ xử lý Metadata JSON & EXIF]
    MetadataProcessor --> PhotoUploader[Bộ tải lên Google Photos Đích]
```

### 3.1. Danh sách công nghệ
*   **Ngôn ngữ lập trình:** Python 3.10+.
*   **Thư viện giao diện:** `customtkinter` (Hỗ trợ giao diện hiện đại, tối giản, Dark Mode mặc định).
*   **Lõi truyền tải Drive:** `rclone.exe` (Chương trình đồng bộ đám mây dòng lệnh nổi tiếng).
*   **Thư viện xử lý Metadata ảnh/video:** `piexif` (ghi EXIF cho ảnh JPG/PNG) và `mutagen` (xử lý metadata video).
*   **Lõi tải lên Google Photos:** `google-auth`, `google-auth-oauthlib`, và `google-api-python-client` (để tương tác trực tiếp với API Google Photos đích).

---

## 4. Thiết kế chi tiết các chức năng Giao diện

Ứng dụng bao gồm 1 cửa sổ chính chia làm 2 Tab chức năng chính.

### 4.1. Tab 1: Sao chép Google Drive trực tiếp
*   **Chức năng xác thực:**
    *   Nút bấm kết nối OAuth với tài khoản Nguồn và tài khoản Đích.
    *   GUI gọi tiến trình `rclone config` ngầm để mở trình duyệt, lấy Token xác thực và hiển thị trạng thái kết nối (`Email` + dấu tích xanh `🟢`).
*   **Chức năng cấu hình sao chép:**
    *   Lựa chọn sao chép toàn bộ hoặc chọn thư mục gốc cụ thể.
    *   Tùy chọn bỏ qua các file trùng tên/kích thước đã tồn tại ở tài khoản đích (`--ignore-existing`).
*   **Bảng điều khiển và giám sát:**
    *   Nút khởi chạy sao chép.
    *   Thanh tiến trình hiển thị tỷ lệ % hoàn thành.
    *   Hiển thị tốc độ truyền tải (MB/s), dung lượng đã sao chép, và thời gian dự kiến còn lại.
    *   Hộp log text hiển thị tên các file đang được chuyển thời gian thực.

### 4.2. Tab 2: Sao chép Google Photos (Cuốn chiếu qua Takeout)
*   **Chức năng hướng dẫn:**
    *   Nút mở liên kết trực tiếp tới trang Google Takeout.
    *   Hiển thị văn bản hướng dẫn cấu hình Takeout (Chỉ chọn Photos, chọn định dạng ZIP, chia nhỏ gói 50GB).
*   **Xác thực tài khoản đích:**
    *   Nút kết nối OAuth API Google Photos với tài khoản đích.
*   **Quản lý thư mục và thực thi:**
    *   Hộp chọn thư mục đầu vào (nơi chứa các file ZIP Takeout đã tải xuống).
    *   Tùy chọn: `[x] Tự động xóa file ZIP và thư mục tạm sau khi tải lên thành công` (Kích hoạt chế độ cuốn chiếu).
*   **Luồng xử lý cuốn chiếu (mỗi vòng lặp cho một file ZIP):**
    1.  *Giải nén:* Giải nén file `.zip` vào thư mục tạm thời `_temp_extract`.
    2.  *Trộn Metadata:* Quét tất cả ảnh/video trong thư mục tạm. Đọc dữ liệu từ file `.json` đi kèm (do Google Takeout xuất) bao gồm ngày chụp (`photoTakenTime`) và vị trí địa lý (`geoData`). Ghi các thông tin này đè vào dữ liệu EXIF của file ảnh và thẻ metadata của video.
    3.  *Upload:* Tạo album mới trên tài khoản Google Photos đích ứng với tên thư mục trong Takeout và tải ảnh lên qua API.
    4.  *Dọn dẹp:* Xóa file `.zip` gốc đó và thư mục tạm `_temp_extract`.
    5.  *Lặp lại:* Kiểm tra và thực hiện với file `.zip` tiếp theo.

---

## 5. Cơ chế xử lý lỗi & Dự phòng (Error Handling & Reliability)
1.  **Mất kết nối mạng / Tắt máy đột ngột:**
    *   *Google Drive:* Rclone tự động kiểm tra hash MD5/kích thước file, đảm bảo khi chạy lại sẽ bỏ qua các file đã tải xong trước đó.
    *   *Google Photos:* Ứng dụng duy trì một file SQLite cục bộ `upload_history.db` ghi lại danh sách các file đã upload thành công (bằng cách băm MD5 hoặc lưu đường dẫn). Lần sau khởi chạy sẽ chỉ quét và xử lý các file chưa có trong cơ sở dữ liệu này.
2.  **Giới hạn API Google Photos Quota:**
    *   Nếu nhận mã lỗi `429 Too Many Requests`, ứng dụng sẽ chuyển sang trạng thái chờ (Sleep) sử dụng thuật toán *Exponential Backoff* (Thử lại sau 1 phút, 2 phút, 4 phút...) để tự động chạy tiếp mà không bị crash.
3.  **Bảo vệ ổ đĩa trống (Dưới 300GB):**
    *   Trước khi bắt đầu giải nén bất kỳ file ZIP tiếp theo nào, ứng dụng kiểm tra dung lượng ổ cứng. Nếu dung lượng trống dưới **20GB**, chương trình tạm dừng và hiển thị thông báo yêu cầu người dùng dọn dẹp ổ đĩa.

---

## 6. Kế hoạch xác minh thiết kế (Verification Plan)

### 6.1. Xác minh tự động
*   Viết test case kiểm tra module đọc file JSON của Google Takeout và ghi đè metadata vào ảnh/video xem có chính xác ngày tháng và GPS hay không.
*   Viết test case kiểm tra việc bóc tách thông tin từ output dòng lệnh của Rclone để hiển thị lên thanh tiến trình GUI.

### 6.2. Xác minh thủ công
*   **Kiểm thử Drive:** Tạo 2 tài khoản Google thử nghiệm nhỏ, tạo 10 file với dung lượng khác nhau trên Drive nguồn, bấm chạy copy trên GUI và kiểm tra dữ liệu tài khoản đích. Thử ngắt mạng giữa chừng rồi kết nối lại để xác minh tính năng resume.
*   **Kiểm thử Photos:** Tạo file ZIP Takeout thử nghiệm (chứa ~10 ảnh), chạy quy trình xử lý metadata và tải lên tài khoản đích. Kiểm tra trên trang Google Photos đích xem ảnh có hiển thị đúng ngày chụp thực tế và địa điểm chụp hay không.

---

## 7. Yêu cầu phát triển trong tương lai (Pending Requirements)

Các tính năng sau đây đã được ghi nhận và sẽ được phát triển khi có yêu cầu tiếp theo từ người dùng (không triển khai ngay lập tức để tránh ảnh hưởng đến ứng dụng đang chạy):

### 7.1. Tự động kết nối tài khoản khi mở ứng dụng (Auto-login / Connection Persistence)
*   **Mô tả:** Khi ứng dụng khởi động, thay vì luôn hiển thị trạng thái `🔴 Chưa kết nối`, chương trình sẽ tự động gọi phương thức kiểm tra `verify_remote("gdrive_src")` và `verify_remote("gdrive_dest")`.
*   **Hành vi:** Nếu kết nối còn hiệu lực, cập nhật trạng thái giao diện thành `🟢 Đã kết nối` và kích hoạt sẵn nút sao chép, giúp người dùng không phải xác thực lại qua trình duyệt web mỗi lần mở ứng dụng.

### 7.2. Tính năng đăng xuất tài khoản Google (Logout)
*   **Mô tả:** Bổ sung nút bấm "Đăng xuất" cho cả tài khoản nguồn và đích trên giao diện.
*   **Hành vi:** Khi nhấn nút, ứng dụng sẽ xóa cấu hình remote tương ứng khỏi file `rclone.conf` của Rclone (ví dụ: thông qua lệnh cấu hình Rclone hoặc xóa thủ công cấu hình remote) và chuyển giao diện về trạng thái `🔴 Chưa kết nối`.

### 7.3. Nút Tạm dừng (Pause) và Tiếp tục (Resume) đồng bộ Google Drive
*   **Mô tả:** Thêm các nút điều khiển trực tiếp trên tiến trình sao chép Google Drive.
*   **Hành vi:** 
    *   **Tạm dừng (Pause):** Tạm thời đình chỉ tiến trình sao chép mà không tắt ứng dụng (ví dụ: tạm dừng luồng đọc ghi của subprocess Rclone hoặc tạm dừng tiến trình bằng tín hiệu hệ thống).
    *   **Tiếp tục (Resume):** Tiếp tục chạy tiến trình từ vị trí bị tạm dừng.

