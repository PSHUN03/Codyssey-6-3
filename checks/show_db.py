"""database.db에 실제로 저장된 행을 SQLAlchemy 없이 sqlite3 모듈로 직접 읽어 확인한다.

실행: python checks/show_db.py
비밀번호 해시는 앞부분만 보여 준다(원래 비밀번호는 DB 어디에도 없다).
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "database.db"


def main():
    connection = sqlite3.connect(DB_PATH)
    print(f"DB 파일: {DB_PATH.name}")
    for (name,) in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        print(f"- {name}: {connection.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0]}행")
    print("\n[members] id, username, name, password_hash(앞 12자)")
    for row in connection.execute("SELECT id, username, name, substr(password_hash, 1, 12) || '...' FROM members ORDER BY id"):
        print(row)
    print("\n[loans] id, 회원, 도서, status, due_date, returned_at")
    query = """
        SELECT l.id, m.name, b.title, l.status, l.due_date, l.returned_at
        FROM loans l JOIN members m ON m.id = l.member_id JOIN books b ON b.id = l.book_id
        ORDER BY l.id
    """
    for row in connection.execute(query):
        print(row)
    print("\n[외래 키 정의]")
    for table in ("loans",):
        for fk in connection.execute(f"PRAGMA foreign_key_list({table})"):
            print(f"{table}.{fk[3]} -> {fk[2]}.{fk[4]} ON DELETE {fk[6]}")
    connection.close()


if __name__ == "__main__":
    main()
