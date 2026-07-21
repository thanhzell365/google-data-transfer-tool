import customtkinter as ctk
import os
import threading
import zipfile
import shutil
import webbrowser
import time
from tkinter import filedialog, messagebox
from src.core.rclone_wrapper import RcloneWrapper
from src.core.db import init_db, mark_as_uploaded, is_uploaded
from src.core.metadata_processor import process_metadata
from src.core.photo_uploader import GooglePhotosUploader
from src.utils.disk_utils import check_free_space

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

DB_PATH = "upload_history.db"

class GoogleDataTransferApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Google Data Transfer Tool (1TB Migration)")
        self.geometry("900x670")
        
        # Khởi tạo db lịch sử
        init_db(DB_PATH)
        
        # Wrapper Rclone
        self.wrapper = RcloneWrapper()
        self.source_connected = False
        self.dest_connected = False
        
        self.drive_stats = {
            "percentage": 0.0,
            "speed": "0 B/s",
            "transferred": "0 B",
            "eta": "-",
            "checked": "0",
            "total_checks": "0",
            "percent_checks": "0%"
        }
        
        # Tạo Hệ thống Tab
        self.tabview = ctk.CTkTabview(self, width=860, height=630)
        self.tabview.pack(padx=20, pady=10)
        
        self.tab_drive = self.tabview.add("Google Drive")
        self.tab_photos = self.tabview.add("Google Photos")
        
        self.setup_drive_tab()
        self.setup_photos_tab()
        
        # Kiểm tra và tự động tải rclone.exe ngầm khi khởi động
        self.check_and_setup_rclone()
        
    def check_and_setup_rclone(self):
        self.lbl_src_status.configure(text="🟡 Đang kiểm tra công cụ Rclone...", text_color="yellow")
        self.lbl_dest_status.configure(text="🟡 Đang kiểm tra công cụ Rclone...", text_color="yellow")
        
        def run_setup():
            def log_progress(msg):
                self.txt_drive_log.insert("end", f"[SYSTEM] {msg}\n")
                self.txt_drive_log.see("end")
                
            success = self.wrapper.check_and_download_rclone(progress_callback=log_progress)
            if success:
                self.txt_drive_log.insert("end", "[SYSTEM] Rclone đã sẵn sàng hoạt động. Đang kiểm tra cấu hình cũ...\n")
                self.txt_drive_log.see("end")
                
                # Xác thực tự động tài khoản nguồn
                self.lbl_src_status.configure(text="🟡 Đang kiểm tra tài khoản nguồn cũ...", text_color="yellow")
                src_ok = self.wrapper.verify_remote("gdrive_src")
                if src_ok:
                    self.lbl_src_status.configure(text="🟢 Đã kết nối tài khoản nguồn (gdrive_src)", text_color="green")
                    self.source_connected = True
                    self.update_source_folders()
                else:
                    self.lbl_src_status.configure(text="🔴 Chưa kết nối tài khoản nguồn", text_color="red")
                    self.source_connected = False
                
                # Xác thực tự động tài khoản đích
                self.lbl_dest_status.configure(text="🟡 Đang kiểm tra tài khoản đích cũ...", text_color="yellow")
                dest_ok = self.wrapper.verify_remote("gdrive_dest")
                if dest_ok:
                    self.lbl_dest_status.configure(text="🟢 Đã kết nối tài khoản đích (gdrive_dest)", text_color="green")
                    self.dest_connected = True
                else:
                    self.lbl_dest_status.configure(text="🔴 Chưa kết nối tài khoản đích", text_color="red")
                    self.dest_connected = False
                    
                self.check_drive_ready()
            else:
                self.lbl_src_status.configure(text="❌ Lỗi cấu hình Rclone", text_color="red")
                self.lbl_dest_status.configure(text="❌ Lỗi cấu hình Rclone", text_color="red")
                self.txt_drive_log.insert("end", "[ERROR] Không thể tự động tải Rclone.exe. Vui lòng tải rclone.exe thủ công và đặt vào thư mục 'tools/'\n")
                
        threading.Thread(target=run_setup, daemon=True).start()
        
    def setup_drive_tab(self):
        frame = ctk.CTkFrame(self.tab_drive, fg_color="transparent")
        frame.pack(padx=20, pady=10, fill="both", expand=True)
        
        lbl_title = ctk.CTkLabel(frame, text="SAO CHÉP GOOGLE DRIVE TRỰC TIẾP (CLOUD-TO-CLOUD)", font=("Arial", 16, "bold"))
        lbl_title.pack(pady=5)
        
        lbl_info = ctk.CTkLabel(frame, text="Nhấn kết nối các tài khoản. Trình duyệt web sẽ mở ra để bạn cấp quyền đăng nhập OAuth cho Rclone.", font=("Arial", 11))
        lbl_info.pack(pady=2)
        
        # Tạo bảng điều khiển phía trên gồm 2 cột để tiết kiệm không gian dọc
        ctrl_panel = ctk.CTkFrame(frame, fg_color="transparent")
        ctrl_panel.pack(fill="x", pady=5)
        
        left_col = ctk.CTkFrame(ctrl_panel, fg_color="#1A252F", border_width=1, border_color="#34495E")
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 5), pady=5)
        
        right_col = ctk.CTkFrame(ctrl_panel, fg_color="#1A252F", border_width=1, border_color="#34495E")
        right_col.pack(side="right", fill="both", expand=True, padx=(5, 0), pady=5)
        
        # --- CỘT TRÁI: Đăng nhập ---
        lbl_sec1 = ctk.CTkLabel(left_col, text="1. Kết nối tài khoản Google", font=("Arial", 13, "bold"), text_color="#3498DB")
        lbl_sec1.pack(anchor="w", padx=15, pady=(10, 5))
        
        # Nhóm nguồn
        src_frame = ctk.CTkFrame(left_col, fg_color="transparent")
        src_frame.pack(fill="x", padx=15, pady=2)
        self.btn_conn_src = ctk.CTkButton(src_frame, text="Đăng nhập Nguồn (Cũ)", height=28, command=self.conn_source_drive)
        self.btn_conn_src.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.btn_logout_src = ctk.CTkButton(src_frame, text="Đăng xuất", fg_color="#C0392B", hover_color="#922B21", height=28, width=70, command=self.logout_source_drive)
        self.btn_logout_src.pack(side="right")
        
        self.lbl_src_status = ctk.CTkLabel(left_col, text="🔴 Chưa kết nối tài khoản nguồn", font=("Arial", 10))
        self.lbl_src_status.pack(anchor="w", padx=15, pady=(0, 5))
        
        # Nhóm đích
        dest_frame = ctk.CTkFrame(left_col, fg_color="transparent")
        dest_frame.pack(fill="x", padx=15, pady=2)
        self.btn_conn_dest = ctk.CTkButton(dest_frame, text="Đăng nhập Đích (Mới)", height=28, command=self.conn_dest_drive)
        self.btn_conn_dest.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.btn_logout_dest = ctk.CTkButton(dest_frame, text="Đăng xuất", fg_color="#C0392B", hover_color="#922B21", height=28, width=70, command=self.logout_dest_drive)
        self.btn_logout_dest.pack(side="right")
        
        self.lbl_dest_status = ctk.CTkLabel(left_col, text="🔴 Chưa kết nối tài khoản đích", font=("Arial", 10))
        self.lbl_dest_status.pack(anchor="w", padx=15, pady=(0, 10))
        
        # --- CỘT PHẢI: Thiết lập copy ---
        lbl_sec2 = ctk.CTkLabel(right_col, text="2. Cấu hình & Sao chép", font=("Arial", 13, "bold"), text_color="#2ECC71")
        lbl_sec2.pack(anchor="w", padx=15, pady=(10, 5))
        
        # Chọn thư mục nguồn
        src_fold_frame = ctk.CTkFrame(right_col, fg_color="transparent")
        src_fold_frame.pack(fill="x", padx=15, pady=2)
        lbl_src_folder = ctk.CTkLabel(src_fold_frame, text="Thư mục nguồn:", font=("Arial", 11))
        lbl_src_folder.pack(side="left", padx=(0, 5))
        self.cmb_src_folder = ctk.CTkOptionMenu(src_fold_frame, values=["[Toàn bộ Drive]"], height=28)
        self.cmb_src_folder.pack(side="right", fill="x", expand=True)

        # Thư mục đích
        dest_fold_frame = ctk.CTkFrame(right_col, fg_color="transparent")
        dest_fold_frame.pack(fill="x", padx=15, pady=2)
        lbl_dest_folder = ctk.CTkLabel(dest_fold_frame, text="Thư mục đích:", font=("Arial", 11))
        lbl_dest_folder.pack(side="left", padx=(0, 9))
        self.ent_dest_folder = ctk.CTkEntry(dest_fold_frame, placeholder_text="Mặc định: thư mục gốc", height=28)
        self.ent_dest_folder.pack(side="right", fill="x", expand=True)
        
        # Checkbox shared with me
        self.chk_shared = ctk.CTkCheckBox(right_col, text="Bao gồm các tệp Shared with me", font=("Arial", 11))
        self.chk_shared.pack(anchor="w", padx=15, pady=(5, 10))
        
        # --- PHẦN THỰC THI & TIẾN TRÌNH (BÊN DƯỚI) ---
        self.btn_start_drive = ctk.CTkButton(frame, text="BẮT ĐẦU SAO CHÉP DRIVE", state="disabled", fg_color="green", hover_color="darkgreen", height=35, font=("Arial", 13, "bold"), command=self.start_drive_copy)
        self.btn_start_drive.pack(pady=5, fill="x")
        
        self.ctrl_frame = ctk.CTkFrame(frame, fg_color="transparent")
        self.btn_pause_resume = ctk.CTkButton(self.ctrl_frame, text="Tạm dừng", fg_color="#D35400", hover_color="#A04000", height=28, state="disabled", command=self.toggle_pause_resume)
        self.btn_pause_resume.pack(side="left", fill="x", expand=True, padx=(0, 5), pady=2)
        
        self.btn_stop_sync = ctk.CTkButton(self.ctrl_frame, text="Dừng hẳn", fg_color="#C0392B", hover_color="#922B21", height=28, state="disabled", command=self.stop_drive_copy)
        self.btn_stop_sync.pack(side="right", fill="x", expand=True, padx=(5, 0), pady=2)
        
        self.progress_drive = ctk.CTkProgressBar(frame, width=800)
        self.progress_drive.pack(pady=5)
        self.progress_drive.set(0)
        
        self.lbl_drive_stats = ctk.CTkLabel(frame, text="Tiến trình: 0% | Tốc độ: -- MB/s | Đã chuyển: 0 GB | Còn lại: --", font=("Arial", 11))
        self.lbl_drive_stats.pack(pady=2)
        
        # Khu vực các tệp đang truyền tải (Active Transfers)
        lbl_active_title = ctk.CTkLabel(frame, text="Tệp đang truyền tải:", font=("Arial", 11, "bold"))
        lbl_active_title.pack(anchor="w", pady=(5, 2))
        
        self.active_frame = ctk.CTkFrame(frame, height=65, fg_color="#1B2631")
        self.active_frame.pack(fill="x", pady=2)
        self.active_frame.pack_propagate(False)
        
        self.lbl_active_files = ctk.CTkLabel(self.active_frame, text="Chưa có tệp nào đang truyền tải...", anchor="w", justify="left", font=("Arial", 10), text_color="darkgray")
        self.lbl_active_files.pack(padx=10, pady=5, fill="both", expand=True)
        
        # Nhãn tiêu đề cho log hoàn thành
        lbl_log_title = ctk.CTkLabel(frame, text="Lịch sử tệp đã hoàn thành sao chép:", font=("Arial", 11, "bold"))
        lbl_log_title.pack(anchor="w", pady=(5, 2))
        
        self.txt_drive_log = ctk.CTkTextbox(frame, height=200)
        self.txt_drive_log.pack(pady=5, fill="both", expand=True)
        
    def conn_source_drive(self):
        if not self.wrapper.check_rclone_installed():
            messagebox.showerror("Lỗi", "Công cụ Rclone chưa sẵn sàng.")
            return
            
        self.lbl_src_status.configure(text="🟡 Đang xác thực qua trình duyệt web...", text_color="yellow")
        self.btn_conn_src.configure(state="disabled")
        
        def run_auth():
            # Tạo remote tên "gdrive_src"
            success = self.wrapper.create_remote("gdrive_src")
            if success and self.wrapper.verify_remote("gdrive_src"):
                self.lbl_src_status.configure(text="🟢 Đã kết nối tài khoản nguồn (gdrive_src)", text_color="green")
                self.source_connected = True
                self.check_drive_ready()
                self.update_source_folders()
            else:
                self.lbl_src_status.configure(text="🔴 Xác thực thất bại hoặc bị hủy", text_color="red")
            self.btn_conn_src.configure(state="normal")
            
        threading.Thread(target=run_auth, daemon=True).start()
        
    def update_source_folders(self):
        self.txt_drive_log.insert("end", "[INFO] Đang quét danh sách thư mục từ tài khoản nguồn...\n")
        self.txt_drive_log.see("end")
        
        def run_scan():
            folders = self.wrapper.list_directories("gdrive_src")
            if folders:
                self.cmb_src_folder.configure(values=["[Toàn bộ Drive]"] + folders)
                self.cmb_src_folder.set("[Toàn bộ Drive]")
                self.txt_drive_log.insert("end", f"[INFO] Đã tìm thấy {len(folders)} thư mục ở tài khoản nguồn.\n")
            else:
                self.txt_drive_log.insert("end", "[INFO] Không tìm thấy thư mục nào hoặc chỉ có file lẻ ở tài khoản nguồn.\n")
            self.txt_drive_log.see("end")
            
        threading.Thread(target=run_scan, daemon=True).start()
        
    def conn_dest_drive(self):
        if not self.wrapper.check_rclone_installed():
            messagebox.showerror("Lỗi", "Công cụ Rclone chưa sẵn sàng.")
            return
            
        self.lbl_dest_status.configure(text="🟡 Đang xác thực qua trình duyệt web...", text_color="yellow")
        self.btn_conn_dest.configure(state="disabled")
        
        def run_auth():
            # Tạo remote tên "gdrive_dest"
            success = self.wrapper.create_remote("gdrive_dest")
            if success and self.wrapper.verify_remote("gdrive_dest"):
                self.lbl_dest_status.configure(text="🟢 Đã kết nối tài khoản đích (gdrive_dest)", text_color="green")
                self.dest_connected = True
                self.check_drive_ready()
            else:
                self.lbl_dest_status.configure(text="🔴 Xác thực thất bại hoặc bị hủy", text_color="red")
            self.btn_conn_dest.configure(state="normal")
            
        threading.Thread(target=run_auth, daemon=True).start()
        
    def check_drive_ready(self):
        if self.source_connected and self.dest_connected:
            self.btn_start_drive.configure(state="normal")
        else:
            self.btn_start_drive.configure(state="disabled")
            
    def logout_source_drive(self):
        if not self.source_connected:
            messagebox.showinfo("Thông báo", "Tài khoản nguồn chưa kết nối.")
            return
        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn đăng xuất tài khoản Nguồn?"):
            if self.wrapper.delete_remote("gdrive_src"):
                self.source_connected = False
                self.lbl_src_status.configure(text="🔴 Chưa kết nối tài khoản nguồn", text_color="red")
                self.check_drive_ready()
                self.cmb_src_folder.configure(values=["[Toàn bộ Drive]"])
                self.cmb_src_folder.set("[Toàn bộ Drive]")
                self.txt_drive_log.insert("end", "[SYSTEM] Đã đăng xuất tài khoản nguồn (gdrive_src).\n")
                self.txt_drive_log.see("end")
            else:
                messagebox.showerror("Lỗi", "Không thể đăng xuất tài khoản nguồn.")
                
    def logout_dest_drive(self):
        if not self.dest_connected:
            messagebox.showinfo("Thông báo", "Tài khoản đích chưa kết nối.")
            return
        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn đăng xuất tài khoản Đích?"):
            if self.wrapper.delete_remote("gdrive_dest"):
                self.dest_connected = False
                self.lbl_dest_status.configure(text="🔴 Chưa kết nối tài khoản đích", text_color="red")
                self.check_drive_ready()
                self.txt_drive_log.insert("end", "[SYSTEM] Đã đăng xuất tài khoản đích (gdrive_dest).\n")
                self.txt_drive_log.see("end")
            else:
                messagebox.showerror("Lỗi", "Không thể đăng xuất tài khoản đích.")

    def update_active_files(self, files_list):
        if not files_list:
            self.lbl_active_files.configure(text="Chưa có tệp nào đang truyền tải...", text_color="darkgray")
            return
        lines = []
        for filename, progress in files_list:
            lines.append(f"⚡ [{progress}] {filename}")
        self.lbl_active_files.configure(text="\n".join(lines), text_color="#F1C40F")

    def handle_file_completed(self, filename):
        self.txt_drive_log.insert("end", f"[SUCCESS] Đã sao chép xong: {filename}\n")
        self.txt_drive_log.see("end")

    def handle_rclone_log(self, log_msg):
        self.txt_drive_log.insert("end", f"{log_msg}\n")
        self.txt_drive_log.see("end")

    def refresh_drive_stats(self):
        pct = self.drive_stats["percentage"]
        spd = self.drive_stats["speed"]
        trans = self.drive_stats["transferred"]
        eta = self.drive_stats["eta"]
        chk = self.drive_stats["checked"]
        tot = self.drive_stats["total_checks"]
        
        status_text = f"Tiến trình: {pct}% | Tốc độ: {spd} | Đã chuyển: {trans} | Còn lại: {eta}"
        try:
            if int(tot) > 0:
                status_text += f" | Đang quét/so khớp: {chk}/{tot} tệp"
        except ValueError:
            pass
        self.lbl_drive_stats.configure(text=status_text)

    def toggle_pause_resume(self):
        if not self.wrapper.is_paused:
            if self.wrapper.pause_copy():
                self.btn_pause_resume.configure(text="Tiếp tục", fg_color="green", hover_color="darkgreen")
                self.lbl_drive_stats.configure(text="Tiến trình: ĐANG TẠM DỪNG...")
                self.txt_drive_log.insert("end", "[SYSTEM] Tiến trình đồng bộ đã được TẠM DỪNG.\n")
                self.txt_drive_log.see("end")
        else:
            if self.wrapper.resume_copy():
                self.btn_pause_resume.configure(text="Tạm dừng", fg_color="#D35400", hover_color="#A04000")
                self.txt_drive_log.insert("end", "[SYSTEM] Tiếp tục tiến trình đồng bộ.\n")
                self.txt_drive_log.see("end")

    def stop_drive_copy(self):
        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn DỪNG HẲN tiến trình đồng bộ?"):
            if self.wrapper.stop_copy():
                self.btn_stop_sync.configure(state="disabled")
                self.btn_pause_resume.configure(state="disabled")
                self.txt_drive_log.insert("end", "[SYSTEM] Đang yêu cầu dừng tiến trình...\n")
                self.txt_drive_log.see("end")

    def start_drive_copy(self):
        self.btn_start_drive.configure(state="disabled")
        self.txt_drive_log.insert("end", "[SYSTEM] Khởi chạy tiến trình sao chép Google Drive...\n")
        self.txt_drive_log.see("end")
        self.ctrl_frame.pack(fill="x", before=self.progress_drive)
        self.btn_pause_resume.configure(state="normal", text="Tạm dừng", fg_color="#D35400", hover_color="#A04000")
        self.btn_stop_sync.configure(state="normal")
        threading.Thread(target=self._run_drive_copy, daemon=True).start()
        
    def _run_drive_copy(self):
        # Reset stats
        self.drive_stats = {
            "percentage": 0.0,
            "speed": "0 B/s",
            "transferred": "0 B",
            "eta": "-",
            "checked": "0",
            "total_checks": "0",
            "percent_checks": "0%"
        }
        
        def update_progress(percentage, speed, transferred, eta):
            if self.wrapper.is_paused:
                return
            self.progress_drive.set(percentage / 100.0)
            self.drive_stats["percentage"] = percentage
            self.drive_stats["speed"] = speed
            self.drive_stats["transferred"] = transferred
            self.drive_stats["eta"] = eta
            self.refresh_drive_stats()
            
        def update_checks(checked, total, percent):
            if self.wrapper.is_paused:
                return
            self.drive_stats["checked"] = checked
            self.drive_stats["total_checks"] = total
            self.drive_stats["percent_checks"] = percent
            self.refresh_drive_stats()
            
        # Đọc thư mục nguồn cần sao chép
        src_folder = self.cmb_src_folder.get()
        rclone_src = "gdrive_src:"
        
        # Đọc thư mục đích trên tài khoản mới
        dest_folder = self.ent_dest_folder.get().strip()
        rclone_dest = "gdrive_dest:"
        
        if src_folder and src_folder != "[Toàn bộ Drive]":
            rclone_src = f"gdrive_src:{src_folder}"
            if dest_folder:
                rclone_dest = f"gdrive_dest:{dest_folder}/{src_folder}"
            else:
                rclone_dest = f"gdrive_dest:{src_folder}"
        else:
            if dest_folder:
                rclone_dest = f"gdrive_dest:{dest_folder}"
            
        # Kiểm tra trạng thái checkbox Shared With Me
        include_shared = self.chk_shared.get() == 1
        
        # Gọi Rclone sao chép từ gdrive_src sang gdrive_dest
        ret_code = self.wrapper.copy_drive(
            rclone_src, rclone_dest, 
            include_shared=include_shared, 
            callback=update_progress,
            callback_active=self.update_active_files,
            callback_completed=self.handle_file_completed,
            callback_log=self.handle_rclone_log,
            callback_checks=update_checks
        )
        
        is_stopped = self.wrapper.is_stopped_by_user
        
        self.btn_pause_resume.configure(state="disabled")
        self.btn_stop_sync.configure(state="disabled")
        self.ctrl_frame.pack_forget()
        self.lbl_active_files.configure(text="Chưa có tệp nào đang truyền tải...", text_color="darkgray")
        
        if ret_code == 0:
            self.txt_drive_log.insert("end", "[SUCCESS] Hoàn thành sao chép Google Drive thành công!\n")
            messagebox.showinfo("Hoàn thành", "Sao chép Google Drive đã hoàn thành!")
        elif is_stopped:
            self.txt_drive_log.insert("end", "[SYSTEM] Tiến trình đồng bộ đã bị DỪNG HẲN bởi người dùng.\n")
            self.txt_drive_log.see("end")
            messagebox.showinfo("Đã dừng", "Tiến trình sao chép đã được dừng theo yêu cầu.")
        else:
            self.txt_drive_log.insert("end", f"[ERROR] Sao chép Drive thất bại với mã lỗi: {ret_code}\n")
            messagebox.showerror("Thất bại", "Sao chép Google Drive gặp lỗi!")
            
        self.btn_start_drive.configure(state="normal")

    # ================= GOOGLE PHOTOS TAB =================
    
    def setup_photos_tab(self):
        frame = ctk.CTkFrame(self.tab_photos, fg_color="transparent")
        frame.pack(padx=20, pady=10, fill="both", expand=True)
        
        lbl_title = ctk.CTkLabel(frame, text="SAO CHÉP GOOGLE PHOTOS CUỐN CHIẾU QUA TAKEOUT", font=("Arial", 16, "bold"))
        lbl_title.pack(pady=5)
        
        # Gom 3 bước cấu hình vào một Panel ngang chia làm 3 cột
        config_panel = ctk.CTkFrame(frame, fg_color="transparent")
        config_panel.pack(fill="x", pady=5)
        
        # Cột 1: Bước 1
        col1 = ctk.CTkFrame(config_panel, fg_color="#1A252F", border_width=1, border_color="#34495E")
        col1.pack(side="left", fill="both", expand=True, padx=(0, 5), pady=5)
        
        lbl_step1 = ctk.CTkLabel(col1, text="Bước 1: Tải ảnh từ Takeout", font=("Arial", 12, "bold"), text_color="#3498DB")
        lbl_step1.pack(anchor="w", padx=15, pady=(10, 5))
        self.btn_takeout = ctk.CTkButton(col1, text="Mở trang Google Takeout", height=28, command=self.open_takeout_link)
        self.btn_takeout.pack(fill="x", padx=15, pady=(5, 10))
        
        # Cột 2: Bước 2
        col2 = ctk.CTkFrame(config_panel, fg_color="#1A252F", border_width=1, border_color="#34495E")
        col2.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        
        lbl_step2 = ctk.CTkLabel(col2, text="Bước 2: Cấp secrets API", font=("Arial", 12, "bold"), text_color="#2ECC71")
        lbl_step2.pack(anchor="w", padx=15, pady=(10, 5))
        self.btn_select_secrets = ctk.CTkButton(col2, text="Chọn client_secrets.json", height=28, command=self.select_secrets)
        self.btn_select_secrets.pack(fill="x", padx=15, pady=5)
        self.lbl_secrets_path = ctk.CTkLabel(col2, text="Chưa chọn client_secrets.json", font=("Arial", 10), text_color="yellow")
        self.lbl_secrets_path.pack(anchor="w", padx=15, pady=(0, 10))
        
        # Cột 3: Bước 3
        col3 = ctk.CTkFrame(config_panel, fg_color="#1A252F", border_width=1, border_color="#34495E")
        col3.pack(side="left", fill="both", expand=True, padx=(5, 0), pady=5)
        
        lbl_step3 = ctk.CTkLabel(col3, text="Bước 3: Chọn ZIP Takeout", font=("Arial", 12, "bold"), text_color="#E67E22")
        lbl_step3.pack(anchor="w", padx=15, pady=(10, 5))
        self.btn_select_zip = ctk.CTkButton(col3, text="Chọn thư mục ZIP", height=28, command=self.select_zip_dir)
        self.btn_select_zip.pack(fill="x", padx=15, pady=5)
        self.lbl_zip_path = ctk.CTkLabel(col3, text="Chưa chọn thư mục", font=("Arial", 10), text_color="yellow")
        self.lbl_zip_path.pack(anchor="w", padx=15, pady=(0, 10))
        
        # Nút Bắt đầu
        self.btn_start_photos = ctk.CTkButton(frame, text="BẮT ĐẦU XỬ LÝ & UPLOAD GOOGLE PHOTOS", fg_color="green", hover_color="darkgreen", height=35, font=("Arial", 13, "bold"), command=self.start_photos_copy)
        self.btn_start_photos.pack(pady=5, fill="x")
        
        # Trạng thái tiến trình
        self.lbl_photos_status = ctk.CTkLabel(frame, text="Trạng thái: Sẵn sàng", font=("Arial", 11))
        self.lbl_photos_status.pack(pady=2)
        
        self.txt_photos_log = ctk.CTkTextbox(frame, height=220)
        self.txt_photos_log.pack(pady=5, fill="both", expand=True)
        
    def open_takeout_link(self):
        webbrowser.open("https://takeout.google.com")
        
    def select_secrets(self):
        path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if path:
            self.client_secrets_path = path
            self.lbl_secrets_path.configure(text=f"Đã chọn: {os.path.basename(path)}", text_color="green")
            
    def select_zip_dir(self):
        path = filedialog.askdirectory()
        if path:
            self.zip_dir_path = path
            self.lbl_zip_path.configure(text=f"Đã chọn: {path}", text_color="green")
            
    def start_photos_copy(self):
        if not hasattr(self, 'client_secrets_path') or not os.path.exists(self.client_secrets_path):
            messagebox.showerror("Lỗi", "Vui lòng chọn file client_secrets.json hợp lệ!")
            return
        if not hasattr(self, 'zip_dir_path') or not os.path.exists(self.zip_dir_path):
            messagebox.showerror("Lỗi", "Vui lòng chọn thư mục chứa file ZIP Takeout!")
            return
            
        self.btn_start_photos.configure(state="disabled")
        threading.Thread(target=self._run_photos_copy, daemon=True).start()
        
    def _run_photos_copy(self):
        self.txt_photos_log.insert("end", "[INFO] Khởi chạy tiến trình xử lý Photos cuốn chiếu...\n")
        self.txt_photos_log.see("end")
        
        try:
            uploader = GooglePhotosUploader(self.client_secrets_path)
            self.txt_photos_log.insert("end", "[INFO] Đang xác thực tài khoản Google Photos đích...\n")
            self.txt_photos_log.see("end")
            uploader.authenticate() 
            self.txt_photos_log.insert("end", "[SUCCESS] Đã đăng nhập tài khoản Google Photos đích.\n")
        except Exception as e:
            self.txt_photos_log.insert("end", f"[ERROR] Lỗi cấu hình xác thực Google Photos: {e}\n")
            self.btn_start_photos.configure(state="normal")
            return
            
        # Tìm tất cả file zip trong thư mục
        zip_files = [f for f in os.listdir(self.zip_dir_path) if f.lower().endswith('.zip')]
        if not zip_files:
            self.txt_photos_log.insert("end", "[WARNING] Không tìm thấy file ZIP nào trong thư mục được chọn!\n")
            self.btn_start_photos.configure(state="normal")
            return
            
        for zip_file in zip_files:
            zip_path = os.path.join(self.zip_dir_path, zip_file)
            self.txt_photos_log.insert("end", f"\n[INFO] Đang xử lý file cuốn chiếu: {zip_file}...\n")
            self.txt_photos_log.see("end")
            
            # Kiểm tra dung lượng đĩa trước khi giải nén
            free_bytes = check_free_space(self.zip_dir_path)
            free_gb = free_bytes / (1024**3)
            self.txt_photos_log.insert("end", f"[INFO] Dung lượng ổ đĩa trống hiện tại: {free_gb:.2f} GB\n")
            if free_gb < 20.0:  # Bảo vệ ổ đĩa dưới 20GB
                self.txt_photos_log.insert("end", "[CRITICAL] Dung lượng đĩa trống dưới 20GB! Tạm dừng tiến trình.\n")
                messagebox.showwarning("Cảnh báo", "Dung lượng ổ đĩa trống dưới 20GB. Hãy dọn dẹp ổ đĩa rồi tiếp tục.")
                self.btn_start_photos.configure(state="normal")
                return
                
            # Tạo thư mục giải nén tạm
            temp_extract_dir = os.path.join(self.zip_dir_path, "_temp_extract")
            if os.path.exists(temp_extract_dir):
                shutil.rmtree(temp_extract_dir)
            os.makedirs(temp_extract_dir, exist_ok=True)
            
            # Giải nén
            try:
                self.txt_photos_log.insert("end", f"[INFO] Đang giải nén {zip_file} vào thư mục tạm...\n")
                self.txt_photos_log.see("end")
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(temp_extract_dir)
            except Exception as e:
                self.txt_photos_log.insert("end", f"[ERROR] Lỗi khi giải nén file {zip_file}: {e}\n")
                continue
                
            # Duyệt qua các tệp tin để sửa metadata và tải lên
            uploaded_count = 0
            skipped_count = 0
            
            for root, dirs, files in os.walk(temp_extract_dir):
                for file in files:
                    if file.lower().endswith('.json'):
                        continue
                    
                    media_path = os.path.join(root, file)
                    json_path = media_path + ".json"
                    
                    if is_uploaded(DB_PATH, media_path):
                        skipped_count += 1
                        continue
                    
                    # Xác định tên Album dựa trên cấu trúc thư mục giải nén
                    relative_path = os.path.relpath(root, temp_extract_dir)
                    path_parts = relative_path.split(os.sep)
                    
                    # Loại bỏ thư mục gốc mặc định "Google Photos" của Takeout nếu có
                    if path_parts and path_parts[0] == "Google Photos":
                        path_parts = path_parts[1:]
                        
                    # Nếu đường dẫn rỗng hoặc là "." hoặc "" thì không tạo album riêng (đưa vào thư viện chính)
                    if not path_parts or path_parts == ["."] or path_parts == [""]:
                        album_name = None
                    else:
                        album_name = path_parts[-1] # Lấy tên thư mục con gần nhất làm tên album
                    
                    # Sửa metadata EXIF
                    if os.path.exists(json_path):
                        process_metadata(media_path, json_path)
                        
                    # Upload
                    try:
                        album_display = f"album '{album_name}'" if album_name else "thư viện chính"
                        self.txt_photos_log.insert("end", f" -> Đang tải {file} lên {album_display}...\n")
                        self.txt_photos_log.see("end")
                        
                        # Tải lên thực tế
                        uploader.upload_photo(media_path, album_name)
                        
                        mark_as_uploaded(DB_PATH, media_path)
                        uploaded_count += 1
                    except Exception as ex:
                        self.txt_photos_log.insert("end", f" [LỖI] Không thể upload {file}: {ex}\n")
            
            # Xóa file ZIP và thư mục tạm đã xử lý hoàn tất để giải phóng ổ cứng (Cuốn chiếu)
            try:
                shutil.rmtree(temp_extract_dir)
                os.remove(zip_path)
                self.txt_photos_log.insert("end", f"[SUCCESS] Đã xử lý xong {zip_file}. Tải lên thành công {uploaded_count} ảnh/video, bỏ qua {skipped_count} ảnh đã trùng. Đã xóa file ZIP và dọn dẹp thư mục tạm.\n")
                self.txt_photos_log.see("end")
            except Exception as e:
                self.txt_photos_log.insert("end", f"[WARNING] Không thể dọn dẹp file tạm của {zip_file}: {e}\n")
                
        messagebox.showinfo("Hoàn thành", "Tiến trình chuyển đổi Google Photos cuốn chiếu đã hoàn tất thành công!")
        self.btn_start_photos.configure(state="normal")
