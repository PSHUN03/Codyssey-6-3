"""처음 실행할 때 테스트 계정과 샘플 도서를 넣는다(이미 데이터가 있으면 아무것도 하지 않는다).

테스트 계정은 확인용 가짜 계정이며, 비밀번호도 DB에는 bcrypt 해시로만 저장된다.
"""

from sqlalchemy.orm import Session

from app.auth.passwords import hash_password
from app.models.book import Book
from app.models.member import Member

TEST_ACCOUNTS = [
    ("librarian", "library1234", "테스트사서"),
    ("reader", "reader1234", "테스트회원"),
]

SAMPLE_BOOKS = [
    ("바람이 머무는 골목", "서가온", 2019, "소설 서가 A-3"),
    ("새벽 세 시의 시", "백다솜", 2021, None),
    ("조선의 장터 이야기", "구마루", 2016, "역사 서가 C-1"),
    ("별을 세는 물리학", "도바다", 2020, "과학 서가 D-2, 기증 도서"),
    ("처음 만나는 SQL", "여사랑", 2024, "컴퓨터 서가 E-1"),
    ("파이썬으로 배우는 자료구조", "변아름", 2025, "컴퓨터 서가 E-1"),
]


def seed(db: Session) -> None:
    if db.query(Member).first() is None:
        for username, password, name in TEST_ACCOUNTS:
            db.add(Member(username=username, password_hash=hash_password(password), name=name))
    if db.query(Book).first() is None:
        for title, author, year, memo in SAMPLE_BOOKS:
            db.add(Book(title=title, author=author, published_year=year, memo=memo))
    db.commit()
