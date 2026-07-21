import shutil

def check_free_space(path: str) -> int:
    """Trả về dung lượng đĩa trống theo bytes tại đường dẫn chỉ định."""
    total, used, free = shutil.disk_usage(path)
    return free
