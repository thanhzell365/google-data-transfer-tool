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
