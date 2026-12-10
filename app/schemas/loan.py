"""대여 기록 화면용 값. 관계(loan.member, loan.book)에서 이름과 제목을 꺼내 평평하게 담는다."""

from datetime import date, datetime

from pydantic import BaseModel

from app.models.loan import Loan, LoanStatus


class LoanView(BaseModel):
    id: int
    member_id: int
    member_name: str
    book_id: int
    book_title: str
    status: LoanStatus
    loaned_at: datetime
    due_date: date
    returned_at: datetime | None

    @classmethod
    def from_loan(cls, loan: Loan) -> "LoanView":
        return cls(
            id=loan.id,
            member_id=loan.member_id,
            member_name=loan.member.name,
            book_id=loan.book_id,
            book_title=loan.book.title,
            status=loan.status,
            loaned_at=loan.loaned_at,
            due_date=loan.due_date,
            returned_at=loan.returned_at,
        )

    @property
    def status_label(self):
        return self.status.label

    @property
    def is_on_loan(self):
        return self.status is LoanStatus.ON_LOAN

    @property
    def is_overdue(self):
        """반납 예정일이 지났는데 아직 대여중이면 연체. 상태 값이 아니라 날짜로 계산해서 보여 준다."""
        return self.is_on_loan and self.due_date < date.today()

    @property
    def loaned_text(self):
        return self.loaned_at.strftime("%Y-%m-%d %H:%M")

    @property
    def returned_text(self):
        return "-" if self.returned_at is None else self.returned_at.strftime("%Y-%m-%d %H:%M")
