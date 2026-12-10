"""도서 ORM 모델."""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Book(Base):
    __tablename__ = "books"
    # 지운 도서의 번호를 다시 쓰지 않는다(예전 주소가 다른 책을 가리키지 않게).
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    author: Mapped[str] = mapped_column(String(50), nullable=False)
    published_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memo: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    # 도서 1 : N 대여 기록 (양방향: Loan.book과 짝)
    # 삭제 정책: cascade="all, delete-orphan". 도서를 지우면 그 도서의 대여 기록도 함께 지운다.
    #   폐기한 책의 대여 기록은 책 정보 없이 남아도 쓸 데가 없고, 화면에서 "어떤 책"인지 보여 줄 수도 없기 때문이다.
    #   단, 대여 중인 책은 아직 돌아오지 않은 책이므로 BookService.delete_book이 삭제를 막는다(반납 후 삭제).
    loans: Mapped[list["Loan"]] = relationship(  # noqa: F821
        back_populates="book",
        cascade="all, delete-orphan",
        order_by="Loan.id.desc()",
    )
