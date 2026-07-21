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
