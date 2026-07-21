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
