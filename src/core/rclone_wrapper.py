import subprocess
import re
import os
import urllib.request
import zipfile
import shutil
import ctypes

class RcloneWrapper:
    def __init__(self, rclone_path=None):
        if rclone_path is None or rclone_path == "rclone":
            # Thử tìm trong tools
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            tools_dir = os.path.join(base_dir, "tools")
            self.rclone_path = os.path.join(tools_dir, "rclone.exe")
        else:
            self.rclone_path = rclone_path
            
    def check_and_download_rclone(self, progress_callback=None) -> bool:
        # Nếu đã tồn tại file rclone.exe
        if os.path.exists(self.rclone_path):
            return True
            
        # Kiểm tra xem có trong PATH hệ thống không
        try:
            subprocess.run(["rclone", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.rclone_path = "rclone"
            return True
        except FileNotFoundError:
            pass
            
        # Tiến hành tải về tools/rclone.exe từ internet
        try:
            tools_dir = os.path.dirname(self.rclone_path)
            os.makedirs(tools_dir, exist_ok=True)
            
            url = "https://downloads.rclone.org/rclone-current-windows-amd64.zip"
            zip_path = os.path.join(tools_dir, "rclone.zip")
            
            if progress_callback:
                progress_callback("Đang tải rclone.exe từ downloads.rclone.org...")
                
            urllib.request.urlretrieve(url, zip_path)
            
            if progress_callback:
                progress_callback("Đang giải nén rclone...")
                
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                for file_info in zip_ref.infolist():
                    if file_info.filename.endswith("rclone.exe"):
                        with zip_ref.open(file_info) as source, open(self.rclone_path, "wb") as target:
                            shutil.copyfileobj(source, target)
                            break
            
            # Xóa file zip tạm
            if os.path.exists(zip_path):
                os.remove(zip_path)
            return True
        except Exception as e:
            print(f"Error downloading rclone: {e}")
            return False
        
    def check_rclone_installed(self) -> bool:
        return os.path.exists(self.rclone_path) or self.rclone_path == "rclone"
        
    def create_remote(self, name: str) -> bool:
        """Tạo cấu hình remote Google Drive mới và kích hoạt xác thực trình duyệt OAuth."""
        try:
            # Lệnh tạo remote Google Drive tương tác OAuth: rclone config create <name> drive
            process = subprocess.run(
                [self.rclone_path, "config", "create", name, "drive"], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE
            )
            return process.returncode == 0
        except Exception as e:
            print(f"Error creating remote: {e}")
            return False

    def verify_remote(self, name: str) -> bool:
        """Kiểm tra tính hoạt động của remote bằng cách lấy dung lượng lưu trữ."""
        try:
            process = subprocess.run(
                [self.rclone_path, "about", f"{name}:"], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE
            )
            return process.returncode == 0
        except Exception:
            return False
            
    def list_directories(self, remote_name: str) -> list:
        """Trả về danh sách các thư mục cấp 1 trên remote Google Drive."""
        try:
            process = subprocess.run(
                [self.rclone_path, "lsd", f"{remote_name}:"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                encoding='utf-8',
                errors='ignore'
            )
            folders = []
            if process.returncode == 0:
                for line in process.stdout.splitlines():
                    parts = line.strip().split(maxsplit=4)
                    if len(parts) >= 5:
                        folders.append(parts[4])
            return folders
        except Exception as e:
            print(f"Error listing directories: {e}")
            return []
            
    def copy_drive(self, source: str, dest: str, include_shared: bool = False, callback=None, callback_active=None, callback_completed=None, callback_log=None, callback_checks=None):
        cmd = [
            self.rclone_path, "copy", 
            source, dest, 
            "--progress", 
            "--ignore-existing",
            "--use-mmap",
            "-v",
            "--transfers", "8",
            "--checkers", "16",
            "--fast-list",
            "--drive-chunk-size", "64M",
            "--drive-server-side-across-configs",
            "--drive-stop-on-upload-limit"
        ]
        if include_shared:
            cmd.append("--drive-shared-with-me")
        
        self.process = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT, 
            universal_newlines=False
        )
        self.is_paused = False
        self.is_stopped_by_user = False
        
        prog_regex = re.compile(r"Transferred:\s+([\d\.]+\s+\w+)\s+/\s+([\d\.]+\s+\w+),\s+([\d\.-]+%?),\s+([\d\.]+\s+\w+/s|-)?,\s+ETA\s+([\w\d\.-]+)")
        active_regex = re.compile(r"\*\s+(.+?):\s*([\d\.]+%)\s*/")
        completed_regex = re.compile(r"INFO\s+:\s+(.+?):\s+Copied")
        log_regex = re.compile(r"(ERROR|WARNING|NOTICE|INFO)\s+:\s+(.+)$")
        checks_regex = re.compile(r"Checks:\s+(\d+)\s+/\s+(\d+),\s+([\d\.-]+%?)")
        
        active_files = {}
        
        while True:
            line = self.process.stdout.readline()
            if not line:
                break
            line_str = line.decode('utf-8', errors='ignore').strip()
            
            if "Transferring:" in line_str:
                active_files.clear()
            
            match = prog_regex.search(line_str)
            if match and callback:
                transferred = f"{match.group(1)} / {match.group(2)}"
                # Chuyển đổi phần trăm từ chuỗi (ví dụ "10%" hoặc "-") sang float
                perc_str = match.group(3).replace('%', '')
                try:
                    percentage = float(perc_str)
                except ValueError:
                    percentage = 0.0
                speed = match.group(4) if match.group(4) else "0 B/s"
                eta = f"ETA {match.group(5)}"
                callback(percentage, speed, transferred, eta)

            match_active = active_regex.search(line_str)
            if match_active:
                filename = match_active.group(1).strip()
                file_perc = match_active.group(2).strip()
                active_files[filename] = file_perc
                if callback_active:
                    callback_active(list(active_files.items())[:5])

            match_completed = completed_regex.search(line_str)
            if match_completed:
                filename = match_completed.group(1).strip()
                if filename in active_files:
                    del active_files[filename]
                if callback_completed:
                    callback_completed(filename)
                if callback_active:
                    callback_active(list(active_files.items())[:5])
                    
            match_log = log_regex.search(line_str)
            if match_log and callback_log:
                level = match_log.group(1).strip()
                msg = match_log.group(2).strip()
                # Không in trùng các dòng đã xử lý bởi callback_completed
                if "Copied" not in msg and "matching" not in msg:
                    callback_log(f"[{level}] {msg}")

            match_checks = checks_regex.search(line_str)
            if match_checks and callback_checks:
                checked = match_checks.group(1)
                total_checks = match_checks.group(2)
                percent_checks = match_checks.group(3)
                callback_checks(checked, total_checks, percent_checks)
                
        self.process.wait()
        return self.process.returncode

    def delete_remote(self, name: str) -> bool:
        """Xóa cấu hình remote khỏi rclone.conf."""
        try:
            process = subprocess.run(
                [self.rclone_path, "config", "delete", name], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE
            )
            return process.returncode == 0
        except Exception as e:
            print(f"Error deleting remote {name}: {e}")
            return False

    def pause_copy(self) -> bool:
        """Tạm dừng tiến trình sao chép."""
        if hasattr(self, 'process') and self.process and self.process.poll() is None:
            if not self.is_paused:
                if suspend_process(self.process.pid):
                    self.is_paused = True
                    return True
        return False

    def resume_copy(self) -> bool:
        """Tiếp tục tiến trình sao chép."""
        if hasattr(self, 'process') and self.process and self.process.poll() is None:
            if self.is_paused:
                if resume_process(self.process.pid):
                    self.is_paused = False
                    return True
        return False

    def stop_copy(self) -> bool:
        """Dừng hẳn tiến trình sao chép."""
        if hasattr(self, 'process') and self.process and self.process.poll() is None:
            try:
                self.is_stopped_by_user = True
                if self.is_paused:
                    self.resume_copy()
                self.process.kill()
                return True
            except Exception as e:
                print(f"Error stopping copy: {e}")
                return False
        return False


def suspend_process(pid: int) -> bool:
    """Tạm ngưng tiến trình trên Windows dùng NtSuspendProcess."""
    try:
        PROCESS_SUSPEND_RESUME = 0x0800
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_SUSPEND_RESUME, False, pid)
        if handle:
            ctypes.windll.ntdll.NtSuspendProcess(handle)
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        return False
    except Exception as e:
        print(f"Error suspending process {pid}: {e}")
        return False


def resume_process(pid: int) -> bool:
    """Tiếp tục tiến trình trên Windows dùng NtResumeProcess."""
    try:
        PROCESS_SUSPEND_RESUME = 0x0800
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_SUSPEND_RESUME, False, pid)
        if handle:
            ctypes.windll.ntdll.NtResumeProcess(handle)
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        return False
    except Exception as e:
        print(f"Error resuming process {pid}: {e}")
        return False
