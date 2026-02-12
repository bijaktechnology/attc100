import sqlite3
from datetime import datetime

DATABASE_NAME = 'attendance_data.db'

def init_db():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid INTEGER NOT NULL,
            user_id TEXT NOT NULL,
            timestamp DATETIME NOT NULL,
            status INTEGER,
            verify_type INTEGER,
            workcode INTEGER,
            reserved TEXT,
            synced_to_frappe BOOLEAN DEFAULT FALSE,
            frappe_docname TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(uid, user_id, timestamp)
        )
    ''')
    conn.commit()
    conn.close()

def insert_attendance_record(uid, user_id, timestamp, status, verify_type, workcode, reserved):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO attendance (uid, user_id, timestamp, status, verify_type, workcode, reserved)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (uid, user_id, timestamp, status, verify_type, workcode, reserved))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        # Record with same uid, user_id, timestamp already exists
        return False
    finally:
        conn.close()

def get_unsynced_records():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT uid, user_id, timestamp, status, verify_type, workcode, reserved
        FROM attendance
        WHERE synced_to_frappe = FALSE
        ORDER BY timestamp ASC
    ''')
    records = cursor.fetchall()
    conn.close()
    return records

def mark_record_as_synced(uid, user_id, timestamp, frappe_docname):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE attendance
        SET synced_to_frappe = TRUE, frappe_docname = ?
        WHERE uid = ? AND user_id = ? AND timestamp = ?
    ''', (frappe_docname, uid, user_id, timestamp))
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print(f"Database '{DATABASE_NAME}' initialized successfully.")
    # Example usage:
    # insert_attendance_record(1, '1001', datetime.now(), 0, 1, 0, '')
    # unsynced = get_unsynced_records()
    # print(f"Unsynced records: {unsynced}")
    # if unsynced:
    #     mark_record_as_synced(unsynced[0][0], unsynced[0][1], unsynced[0][2], 'EMP-CKIN-2026-00001')
    #     unsynced = get_unsynced_records()
    #     print(f"Unsynced records after sync: {unsynced}")
