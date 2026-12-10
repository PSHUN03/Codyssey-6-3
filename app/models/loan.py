"""대여 기록 ORM 모델. 회원과 도서를 잇고, 대여 상태를 가진다."""

import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class LoanStatus(str, enum.Enum):
    """대여 상태. 바뀌는 방향은 ON_LOAN -> RETURNED 하나뿐이다(LoanService.return_loan)."""

    ON_LOAN = "ON_LOAN"
    RETURNED = "RETURNED"

    @property
    def label(self):
        return "대여중" if self is LoanStatus.ON_LOAN else "반납완료"


class Loan(Base):
    __tablename__ = "loans"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # 회원 쪽은 RESTRICT: 대여 기록이 있는 회원은 DB에서 지울 수 없다(Member.loans 주석 참고).
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="RESTRICT"), nullable=False)
    # 도서 쪽은 CASCADE: 도서를 지우면 대여 기록도 지운다(Book.loans 주석 참고).
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[LoanStatus] = mapped_column(Enum(LoanStatus, native_enum=False, length=10), nullable=False, default=LoanStatus.ON_LOAN)
    loaned_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # 반납 전에는 NULL

    # N : 1 관계. 대여 기록에서 회원과 도서로 바로 갈 수 있다(loan.member.name, loan.book.title).
    member: Mapped["Member"] = relationship(back_populates="loans")  # noqa: F821
    book: Mapped["Book"] = relationship(back_populates="loans")  # noqa: F821
