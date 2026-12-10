"""도서 데이터 접근. SQLAlchemy 세션으로 DB를 읽고 쓰는 코드는 저장소에만 둔다."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.book import Book
from app.models.loan import Loan, LoanStatus


class BookRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self, keyword: str | None = None, availability: str | None = None) -> list[Book]:
        """조건을 받은 것만 붙여 가며 쿼리를 만든다(동적 쿼리).

        - keyword: 제목이나 저자에 포함(LIKE)
        - availability: "available"이면 대여중 기록이 없는 책, "loaned"이면 대여중인 책
        대여 가능 여부를 화면에 그리려고 loans를 한 번에 함께 읽는다(selectinload, 책마다 따로 조회하지 않게).
        """
        query = select(Book).options(selectinload(Book.loans))
        if keyword:
            pattern = f"%{keyword}%"
            query = query.where(Book.title.like(pattern) | Book.author.like(pattern))
        on_loan = Book.loans.any(Loan.status == LoanStatus.ON_LOAN)
        if availability == "available":
            query = query.where(~on_loan)
        elif availability == "loaned":
            query = query.where(on_loan)
        return list(self.db.scalars(query.order_by(Book.id.desc())))

    def get(self, book_id: int) -> Book | None:
        return self.db.get(Book, book_id)

    def count(self) -> int:
        return self.db.scalar(select(func.count()).select_from(Book))

    def add(self, book: Book) -> Book:
        self.db.add(book)
        self.db.commit()
        self.db.refresh(book)
        return book

    def save(self, book: Book) -> Book:
        self.db.commit()
        self.db.refresh(book)
        return book

    def delete(self, book: Book) -> None:
        self.db.delete(book)  # Book.loans의 cascade 설정으로 이 책의 대여 기록도 함께 지운다.
        self.db.commit()
