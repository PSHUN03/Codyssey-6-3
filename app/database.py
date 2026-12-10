"""DB 연결과 세션 관리.

- 엔진: 프로젝트 폴더의 database.db(SQLite). 환경 변수 DATABASE_URL로 바꿀 수 있다.
- SQLite는 연결마다 외래 키 검사가 꺼진 채 시작하므로, 연결될 때마다 PRAGMA foreign_keys = ON을 실행한다.
- get_db: 요청 하나마다 세션을 열고 응답이 끝나면 닫는다. 라우터와 auth가 Depends(get_db)로 받는다.
"""

import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{PROJECT_DIR / 'database.db'}")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, _record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.close()


class Base(DeclarativeBase):
    """모든 ORM 모델의 부모 클래스."""


def get_db():
    """요청마다 새 세션을 주고, 요청이 끝나면(예외가 나도) 닫는다."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
