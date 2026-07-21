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
