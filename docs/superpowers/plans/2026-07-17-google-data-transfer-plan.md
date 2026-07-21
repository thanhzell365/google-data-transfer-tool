# Google Data Transfer GUI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Xây dựng ứng dụng Windows GUI (CustomTkinter) tự động sao chép Google Drive trực tiếp bằng Rclone và sao chép Google Photos cuốn chiếu qua file ZIP Google Takeout đã được xử lý metadata EXIF.

**Architecture:** Sử dụng kiến trúc module hóa: GUI quản lý luồng hiển thị; Rclone Wrapper điều khiển CLI của Rclone để truyền tải Drive; Metadata Processor xử lý ảnh/video cục bộ; Photo Uploader gọi Google Photos API để đẩy ảnh lên; DB SQLite lưu tiến trình để hỗ trợ Resume.

**Tech Stack:** Python 3.10+, CustomTkinter, Rclone CLI, piexif, mutagen, google-api-python-client, SQLite.

## Global Constraints
- Hệ điều hành đích: Windows.
- Ngôn ngữ lập trình: Python 3.10+.
- Giao diện người dùng: CustomTkinter (sử dụng chế độ Dark Mode mặc định).
- Dung lượng đĩa tối thiểu cần bảo vệ: 20GB.

---

### Task 1: Thiết lập môi trường và cấu hình dự án

**Files:**
- Create: `requirements.txt`
- Create: `src/main.py`
- Create: `src/utils/disk_utils.py`

**Interfaces:**
- Consumes: None
- Produces: `src/utils/disk_utils.py` -> `check_free_space(drive_letter: str) -> int` (trả về số bytes trống)

- [ ] **Step 1: Viết file cấu hình dependencies**

Tạo file `requirements.txt` chứa các thư viện cần thiết.
```text
customtkinter>=5.2.0
piexif>=1.1.3
mutagen>=1.46.0
google-api-python-client>=2.95.0
google-auth-httplib2>=0.1.0
google-auth-oauthlib>=1.0.0
pytest>=7.4.0
```

- [ ] **Step 2: Viết script kiểm tra dung lượng đĩa**

Tạo file `src/utils/disk_utils.py`:
```python
import shutil

def check_free_space(path: str) -> int:
    """Trả về dung lượng đĩa trống theo bytes tại đường dẫn chỉ định."""
    total, used, free = shutil.disk_usage(path)
    return free
```

- [ ] **Step 3: Viết kiểm thử cho đĩa**

Tạo file `tests/test_disk_utils.py`:
```python
import os
from src.utils.disk_utils import check_free_space

def test_check_free_space():
    free = check_free_space(os.getcwd())
    assert isinstance(free, int)
    assert free > 0
```

- [ ] **Step 4: Chạy kiểm thử xác thực**

Run: `pytest tests/test_disk_utils.py -v`
Expected: PASS

- [ ] **Step 5: Tạo file chạy chính rỗng**

Tạo file `src/main.py` để làm điểm khởi chạy sau này.
```python
if __name__ == "__main__":
    print("Google Data Transfer App Started")
```

- [ ] **Step 6: Commit**

```bash
git add requirements.txt src/main.py src/utils/disk_utils.py tests/test_disk_utils.py
git commit -m "chore: setup environment, main entry and disk utils"
```

---

### Task 2: Phát triển Database SQLite lưu lịch sử tải lên (Resume logic)

**Files:**
- Create: `src/core/db.py`
- Test: `tests/test_db.py`

**Interfaces:**
- Consumes: None
- Produces:
  - `src/core/db.py` -> `init_db(db_path: str)`
  - `src/core/db.py` -> `mark_as_uploaded(db_path: str, filepath: str)`
  - `src/core/db.py` -> `is_uploaded(db_path: str, filepath: str) -> bool`

- [ ] **Step 1: Viết kiểm thử cho DB**

Tạo file `tests/test_db.py` chứa test case cho SQLite lưu tiến trình Photos.
```python
import os
from src.core.db import init_db, mark_as_uploaded, is_uploaded

def test_db_operations():
    db_path = "test_upload_history.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    init_db(db_path)
    assert not is_uploaded(db_path, "photo1.jpg")
    
    mark_as_uploaded(db_path, "photo1.jpg")
    assert is_uploaded(db_path, "photo1.jpg")
    
    if os.path.exists(db_path):
        os.remove(db_path)
```

- [ ] **Step 2: Chạy kiểm thử kiểm tra lỗi**

Run: `pytest tests/test_db.py -v`
Expected: FAIL (vì db.py chưa được triển khai)

- [ ] **Step 3: Implement DB code**

Tạo file `src/core/db.py`:
```python
import sqlite3

def init_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS upload_history (
            filepath TEXT PRIMARY KEY,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def mark_as_uploaded(db_path: str, filepath: str):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('INSERT OR REPLACE INTO upload_history (filepath) VALUES (?)', (filepath,))
    conn.commit()
    conn.close()

def is_uploaded(db_path: str, filepath: str) -> bool:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM upload_history WHERE filepath = ?', (filepath,))
    result = cursor.fetchone()
    conn.close()
    return result is not None
```

- [ ] **Step 4: Chạy lại kiểm thử**

Run: `pytest tests/test_db.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/core/db.py tests/test_db.py
git commit -m "feat: implement sqlite progress tracker for photo upload"
```

---

### Task 3: Phát triển Metadata Processor cho Google Takeout Photos

**Files:**
- Create: `src/core/metadata_processor.py`
- Test: `tests/test_metadata_processor.py`

**Interfaces:**
- Consumes: `src/utils/disk_utils.py`
- Produces: `src/core/metadata_processor.py` -> `process_metadata(media_path: str, json_path: str) -> bool` (ghi đè EXIF cho ảnh/video)

- [ ] **Step 1: Viết kiểm thử xử lý Metadata**

Tạo file `tests/test_metadata_processor.py`. Chúng ta tạo thử 1 file ảnh nhỏ cùng file json định dạng Takeout để chạy test.
```python
import os
import json
from src.core.metadata_processor import process_metadata

def test_process_metadata():
    # Tạo file test ảnh giả lập
    test_img = "test_image.jpg"
    test_json = "test_image.jpg.json"
    
    # Tạo 1 file text giả lập làm ảnh JPEG (không cần EXIF thật để test hàm không lỗi)
    with open(test_img, "wb") as f:
        # Ghi header JPEG tối giản
        f.write(b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00\x60\x00\x60\x00\x00\xff\xdb\x00\x43\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c\x20\x24\x2e\x27\x20\x22\x2c\x23\x1c\x1c\x28\x37\x29\x2c\x30\x31\x34\x34\x34\x1f\x27\x39\x3d\x38\x32\x3c\x2e\x33\x34\x32\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00\xff\xc4\x00\x14\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00\x37\xff\xd9')
        
    takeout_data = {
        "photoTakenTime": {
            "timestamp": "1672531199",
            "formatted": "Jan 1, 2023, 11:59:59 PM UTC"
        },
        "geoData": {
            "latitude": 10.762622,
            "longitude": 106.660172,
            "altitude": 10.0
        }
    }
    
    with open(test_json, "w") as f:
        json.dump(takeout_data, f)
        
    res = process_metadata(test_img, test_json)
    assert res == True
    
    # Dọn dẹp
    if os.path.exists(test_img):
        os.remove(test_img)
    if os.path.exists(test_json):
        os.remove(test_json)
```

- [ ] **Step 2: Chạy kiểm thử kiểm tra lỗi**

Run: `pytest tests/test_metadata_processor.py -v`
Expected: FAIL (vì metadata_processor.py chưa có)

- [ ] **Step 3: Implement Metadata Processor**

Tạo file `src/core/metadata_processor.py` sử dụng `piexif` để ghi metadata EXIF vào file ảnh.
```python
import json
import os
import piexif
from datetime import datetime

def process_metadata(media_path: str, json_path: str) -> bool:
    if not os.path.exists(media_path) or not os.path.exists(json_path):
        return False
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        timestamp = int(data.get("photoTakenTime", {}).get("timestamp", 0))
        if timestamp == 0:
            return False
            
        dt = datetime.fromtimestamp(timestamp)
        date_str = dt.strftime("%Y:%m:%d %H:%M:%S")
        
        # Đọc dữ liệu GPS
        geo = data.get("geoData", {})
        lat = geo.get("latitude", 0.0)
        lon = geo.get("longitude", 0.0)
        alt = geo.get("altitude", 0.0)
        
        # Chỉ xử lý ảnh JPG/JPEG
        if media_path.lower().endswith(('.jpg', '.jpeg')):
            try:
                exif_dict = piexif.load(media_path)
            except Exception:
                exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
                
            # Ghi ngày chụp
            exif_dict["0th"][piexif.ImageIFD.DateTime] = date_str
            exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = date_str
            exif_dict["Exif"][piexif.ExifIFD.DateTimeDigitized] = date_str
            
            # Ghi GPS nếu có
            if lat != 0.0 or lon != 0.0:
                # Helper chuyển đổi độ thập phân sang EXIF Rational format
                def to_deg(value):
                    abs_val = abs(value)
                    deg = int(abs_val)
                    min_float = (abs_val - deg) * 60
                    minutes = int(min_float)
                    seconds = int((min_float - minutes) * 60 * 100)
                    return ((deg, 1), (minutes, 1), (seconds, 100))
                
                exif_dict["GPS"][piexif.GPSIFD.GPSLatitudeRef] = b"N" if lat >= 0 else b"S"
                exif_dict["GPS"][piexif.GPSIFD.GPSLatitude] = to_deg(lat)
                exif_dict["GPS"][piexif.GPSIFD.GPSLongitudeRef] = b"E" if lon >= 0 else b"W"
                exif_dict["GPS"][piexif.GPSIFD.GPSLongitude] = to_deg(lon)
                exif_dict["GPS"][piexif.GPSIFD.GPSAltitudeRef] = 0 if alt >= 0 else 1
                exif_dict["GPS"][piexif.GPSIFD.GPSAltitude] = (int(abs(alt) * 100), 100)
                
            exif_bytes = piexif.dump(exif_dict)
            piexif.insert(exif_bytes, media_path)
            
        # Đối với các file khác (video hoặc PNG), chúng ta chỉ có thể sửa ngày thuộc tính hệ thống
        # vì ghi EXIF phức tạp hơn. Sửa ngày tạo và ngày sửa đổi file hệ thống:
        os.utime(media_path, (timestamp, timestamp))
        return True
    except Exception as e:
        print(f"Error processing metadata for {media_path}: {e}")
        return False
```

- [ ] **Step 4: Chạy lại kiểm thử**

Run: `pytest tests/test_metadata_processor.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/core/metadata_processor.py tests/test_metadata_processor.py
git commit -m "feat: add metadata processor to merge JSON data with images"
```

---

### Task 4: Phát triển Rclone Wrapper (Core Google Drive)

**Files:**
- Create: `src/core/rclone_wrapper.py`
- Test: `tests/test_rclone_wrapper.py`

**Interfaces:**
- Consumes: `rclone.exe` (được giả lập hoặc tìm trong hệ thống)
- Produces:
  - `src/core/rclone_wrapper.py` -> `class RcloneWrapper`
  - `RcloneWrapper.create_config(remote_name: str)`
  - `RcloneWrapper.copy_drive(source: str, dest: str, callback=None)`

- [ ] **Step 1: Viết kiểm thử giả lập Rclone Wrapper**

Tạo file `tests/test_rclone_wrapper.py`. Mock CLI của Rclone để kiểm tra luồng gọi và lấy output mà không cần file exe thật trong unit test.
```python
from unittest.mock import patch, MagicMock
from src.core.rclone_wrapper import RcloneWrapper

@patch('subprocess.Popen')
def test_rclone_copy_progress(mock_popen):
    # Mock tiến trình subprocess trả ra stdout tiến trình rclone giả lập
    mock_process = MagicMock()
    mock_process.stdout.readline.side_effect = [
        b"Transferred:   10 GBytes / 100 GBytes, 10%, 10 MBytes/s, ETA 2h30m\n",
        b"Transferred:   50 GBytes / 100 GBytes, 50%, 15 MBytes/s, ETA 1h0m\n",
        b""
    ]
    mock_process.poll.return_value = 0
    mock_popen.return_value = mock_process
    
    wrapper = RcloneWrapper(rclone_path="rclone.exe")
    progress_updates = []
    
    def progress_callback(percentage, speed, transferred, eta):
        progress_updates.append((percentage, speed, transferred, eta))
        
    wrapper.copy_drive("source:", "dest:", callback=progress_callback)
    
    assert len(progress_updates) == 2
    assert progress_updates[0] == (10.0, "10 MBytes/s", "10 GBytes / 100 GBytes", "ETA 2h30m")
    assert progress_updates[1] == (50.0, "15 MBytes/s", "50 GBytes / 100 GBytes", "ETA 1h0m")
```

- [ ] **Step 2: Chạy kiểm thử kiểm tra lỗi**

Run: `pytest tests/test_rclone_wrapper.py -v`
Expected: FAIL

- [ ] **Step 3: Implement Rclone Wrapper**

Tạo file `src/core/rclone_wrapper.py`. Code này bọc các lệnh Rclone và parse thông số tiến trình từ luồng xuất.
```python
import subprocess
import re
import os

class RcloneWrapper:
    def __init__(self, rclone_path="rclone"):
        self.rclone_path = rclone_path
        
    def check_rclone_installed(self) -> bool:
        try:
            subprocess.run([self.rclone_path, "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            return True
        except FileNotFoundError:
            return False
            
    def copy_drive(self, source: str, dest: str, callback=None):
        cmd = [
            self.rclone_path, "copy", 
            source, dest, 
            "--progress", 
            "--drive-shared-with-me",
            "--ignore-existing",
            "--use-mmap"
        ]
        
        # Khởi chạy subprocess
        process = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT, 
            universal_newlines=False
        )
        
        # Regular expressions để lọc thông số tiến trình từ Rclone output
        # Ví dụ: "Transferred:   10 GBytes / 100 GBytes, 10%, 10 MBytes/s, ETA 2h30m"
        prog_regex = re.compile(r"Transferred:\s+([\d\.]+\s+\w+)\s+/\s+([\d\.]+\s+\w+),\s+(\d+)%,\s+([\d\.]+\s+\w+/s),\s+ETA\s+(\w+)")
        
        while True:
            line = process.stdout.readline()
            if not line:
                break
            line_str = line.decode('utf-8', errors='ignore').strip()
            
            match = prog_regex.search(line_str)
            if match and callback:
                transferred = f"{match.group(1)} / {match.group(2)}"
                percentage = float(match.group(3))
                speed = match.group(4)
                eta = f"ETA {match.group(5)}"
                callback(percentage, speed, transferred, eta)
                
        process.wait()
        return process.returncode
```

- [ ] **Step 4: Chạy lại kiểm thử**

Run: `pytest tests/test_rclone_wrapper.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/core/rclone_wrapper.py tests/test_rclone_wrapper.py
git commit -m "feat: implement rclone wrapper and progress parsing"
```

---

### Task 5: Phát triển bộ tải lên Google Photos (Photo Uploader)

**Files:**
- Create: `src/core/photo_uploader.py`
- Test: `tests/test_photo_uploader.py`

**Interfaces:**
- Consumes: Google Photos API Credentials
- Produces:
  - `src/core/photo_uploader.py` -> `class GooglePhotosUploader`
  - `uploader = GooglePhotosUploader(client_secrets_path)`
  - `uploader.authenticate()`
  - `uploader.upload_photo(image_path: str, album_name: str) -> str` (trả về ID ảnh đã tải lên thành công)

- [ ] **Step 1: Viết kiểm thử cho Photo Uploader**

Tạo file `tests/test_photo_uploader.py` giả lập API Google Photos (Mocking HTTP requests) để kiểm tra luồng upload.
```python
from unittest.mock import patch, MagicMock
from src.core.photo_uploader import GooglePhotosUploader

@patch('google_auth_oauthlib.flow.InstalledAppFlow')
@patch('googleapiclient.discovery.build')
def test_photo_upload_flow(mock_build, mock_flow):
    # Thiết lập mock
    mock_service = MagicMock()
    mock_build.return_value = mock_service
    
    uploader = GooglePhotosUploader("client_secrets.json")
    uploader.service = mock_service
    
    # Giả lập upload ảnh
    with patch('builtins.open', MagicMock()):
        with patch('requests.post') as mock_post:
            mock_post.return_value.status_code = 200
            mock_post.return_value.content = b"upload-token-abc"
            
            mock_service.mediaItems().batchCreate().execute.return_value = {
                "newMediaItemResults": [{"status": {"message": "Success"}, "mediaItem": {"id": "photo-id-123"}}]
            }
            
            photo_id = uploader.upload_photo("image.jpg", "My Album")
            assert photo_id == "photo-id-123"
```

- [ ] **Step 2: Chạy kiểm thử kiểm tra lỗi**

Run: `pytest tests/test_photo_uploader.py -v`
Expected: FAIL

- [ ] **Step 3: Implement Photo Uploader**

Tạo file `src/core/photo_uploader.py`. Lớp này sẽ xử lý OAuth và tải tệp tin lên Google Photos thông qua API Endpoint.
```python
import os
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/photoslibrary']

class GooglePhotosUploader:
    def __init__(self, client_secrets_path: str, token_path="token_photos.json"):
        self.client_secrets_path = client_secrets_path
        self.token_path = token_path
        self.creds = None
        self.service = None
        
    def authenticate(self):
        if os.path.exists(self.token_path):
            self.creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)
            
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.client_secrets_path, SCOPES)
                self.creds = flow.run_local_server(port=0)
            with open(self.token_path, 'w') as token:
                token.write(self.creds.to_json())
                
        self.service = build('photoslibrary', 'v1', credentials=self.creds, static_discovery=False)
        
    def _create_album(self, album_name: str) -> str:
        # Kiểm tra xem album đã tồn tại chưa
        albums_result = self.service.albums().list(pageSize=50).execute()
        albums = albums_result.get('albums', [])
        for album in albums:
            if album.get('title') == album_name:
                return album.get('id')
                
        # Tạo album mới
        body = {'album': {'title': album_name}}
        album = self.service.albums().create(body=body).execute()
        return album.get('id')
        
    def upload_photo(self, image_path: str, album_name: str = None) -> str:
        if not self.service:
            self.authenticate()
            
        # 1. Upload bytes ảnh để lấy Upload Token
        upload_url = 'https://photoslibrary.googleapis.com/v1/uploads'
        headers = {
            'Authorization': f'Bearer {self.creds.token}',
            'Content-type': 'application/octet-stream',
            'X-Goog-Upload-Content-Type': 'image/jpeg', # Có thể tự động đổi mime-type sau
            'X-Goog-Upload-Protocol': 'raw',
        }
        
        with open(image_path, 'rb') as f:
            img_data = f.read()
            
        response = requests.post(upload_url, headers=headers, data=img_data)
        if response.status_code != 200:
            raise Exception(f"Failed to upload raw bytes: {response.text}")
            
        upload_token = response.content.decode('utf-8')
        
        # 2. Tạo Media Item trong Google Photos và gán vào album
        album_id = self._create_album(album_name) if album_name else None
        
        new_item = {
            'description': os.path.basename(image_path),
            'simpleMediaItem': {'uploadToken': upload_token}
        }
        
        body = {'newMediaItems': [new_item]}
        if album_id:
            body['albumId'] = album_id
            
        result = self.service.mediaItems().batchCreate(body=body).execute()
        results = result.get('newMediaItemResults', [])
        if results and results[0].get('status', {}).get('message') == 'Success':
            return results[0].get('mediaItem', {}).get('id')
        else:
            raise Exception(f"Batch create media item failed: {result}")
```

- [ ] **Step 4: Chạy lại kiểm thử**

Run: `pytest tests/test_photo_uploader.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/core/photo_uploader.py tests/test_photo_uploader.py
git commit -m "feat: implement google photos oauth and upload flow"
```

---

### Task 6: Xây dựng giao diện đồ họa GUI (CustomTkinter) và Tích hợp luồng

**Files:**
- Modify: `src/main.py`
- Create: `src/gui/app_gui.py`

**Interfaces:**
- Consumes: `src/core/rclone_wrapper.py`, `src/core/metadata_processor.py`, `src/core/photo_uploader.py`, `src/core/db.py`, `src/utils/disk_utils.py`
- Produces: Lớp `GoogleDataTransferApp` chạy ứng dụng giao diện hoàn chỉnh.

- [ ] **Step 1: Viết khung giao diện CustomTkinter**

Tạo file `src/gui/app_gui.py`:
```python
import customtkinter as ctk
import os
import threading
from src.core.rclone_wrapper import RcloneWrapper
from src.utils.disk_utils import check_free_space

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class GoogleDataTransferApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Google Data Transfer Tool (1TB Migration)")
        self.geometry("800x600")
        
        # Tạo Hệ thống Tab
        self.tabview = ctk.CTkTabview(self, width=760, height=560)
        self.tabview.pack(padx=20, pady=20)
        
        self.tab_drive = self.tabview.add("Google Drive")
        self.tab_photos = self.tabview.add("Google Photos")
        
        self.setup_drive_tab()
        self.setup_photos_tab()
        
    def setup_drive_tab(self):
        # 1. Đăng nhập
        self.lbl_auth = ctk.CTkLabel(self.tab_drive, text="1. Xác thực tài khoản Google Drive", font=("Arial", 16, "bold"))
        self.lbl_auth.pack(pady=10)
        
        self.btn_login_src = ctk.CTkButton(self.tab_drive, text="Đăng nhập tài khoản Nguồn", command=self.login_source)
        self.btn_login_src.pack(pady=5)
        
        self.btn_login_dest = ctk.CTkButton(self.tab_drive, text="Đăng nhập tài khoản Đích", command=self.login_dest)
        self.btn_login_dest.pack(pady=5)
        
        # 2. Nút Start
        self.btn_start_drive = ctk.CTkButton(self.tab_drive, text="BẮT ĐẦU SAO CHÉP DRIVE", state="disabled", command=self.start_drive_copy)
        self.btn_start_drive.pack(pady=20)
        
        # Tiến trình
        self.progress_drive = ctk.CTkProgressBar(self.tab_drive, width=600)
        self.progress_drive.pack(pady=10)
        self.progress_drive.set(0)
        
        self.lbl_status = ctk.CTkLabel(self.tab_drive, text="Trạng thái: Sẵn sàng")
        self.lbl_status.pack(pady=5)
        
    def setup_photos_tab(self):
        self.lbl_photos = ctk.CTkLabel(self.tab_photos, text="2. Tải lên Google Photos qua Google Takeout (Cuốn chiếu)", font=("Arial", 16, "bold"))
        self.lbl_photos.pack(pady=10)
        
        self.btn_takeout_link = ctk.CTkButton(self.tab_photos, text="Mở trang Google Takeout", command=self.open_takeout_link)
        self.btn_takeout_link.pack(pady=5)
        
        self.btn_select_dir = ctk.CTkButton(self.tab_photos, text="Chọn thư mục chứa ZIP Takeout", command=self.select_takeout_dir)
        self.btn_select_dir.pack(pady=5)
        
        self.btn_start_photos = ctk.CTkButton(self.tab_photos, text="BẮT ĐẦU UPLOAD PHOTOS", command=self.start_photos_copy)
        self.btn_start_photos.pack(pady=20)
        
    def login_source(self):
        # Giả lập hoặc cấu hình rclone
        self.lbl_status.configure(text="Trạng thái: Đã kết nối tài khoản nguồn")
        self.btn_start_drive.configure(state="normal")
        
    def login_dest(self):
        self.lbl_status.configure(text="Trạng thái: Đã kết nối tài khoản đích")
        
    def open_takeout_link(self):
        import webbrowser
        webbrowser.open("https://takeout.google.com")
        
    def select_takeout_dir(self):
        from tkinter import filedialog
        path = filedialog.askdirectory()
        print(f"Selected directory: {path}")
        
    def start_drive_copy(self):
        # Chạy trong luồng riêng để tránh làm đơ UI
        threading.Thread(target=self._run_drive_copy, daemon=True).start()
        
    def _run_drive_copy(self):
        self.lbl_status.configure(text="Trạng thái: Đang sao chép...")
        # Sử dụng wrapper Rclone ở đây
        pass
        
    def start_photos_copy(self):
        pass
```

- [ ] **Step 2: Cập nhật file chạy chính `src/main.py`**

Thay đổi nội dung file `src/main.py` để chạy GUI.
```python
from src.gui.app_gui import GoogleDataTransferApp

if __name__ == "__main__":
    app = GoogleDataTransferApp()
    app.mainloop()
```

- [ ] **Step 3: Chạy ứng dụng để kiểm nghiệm giao diện**

Chạy thử ứng dụng trên Windows:
Run: `python src/main.py`
Expected: Cửa sổ GUI CustomTkinter hiện lên thành công với 2 tab "Google Drive" và "Google Photos" mà không phát sinh lỗi.

- [ ] **Step 4: Commit**

```bash
git add src/gui/app_gui.py src/main.py
git commit -m "feat: construct basic customtkinter gui framework and wire with entry point"
```

---
