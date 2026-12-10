"""대여 기록 데이터 접근."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.loan import Loan, LoanStatus


class LoanRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, loan_id: int) -> Loan | None:
        return self.db.get(Loan, loan_id)

    def active_loan_for_book(self, book_id: int) -> Loan | None:
        query = select(Loan).where(Loan.book_id == book_id, Loan.status == LoanStatus.ON_LOAN)
        return self.db.scalar(query)

    def count_active_for_member(self, member_id: int) -> int:
        query = select(func.count()).select_from(Loan).where(Loan.member_id == member_id, Loan.status == LoanStatus.ON_LOAN)
        return self.db.scalar(query)

    def list_for_member(self, member_id: int, status: LoanStatus | None = None) -> list[Loan]:
        query = select(Loan).where(Loan.member_id == member_id)
        if status is not None:
            query = query.where(Loan.status == status)
        return list(self.db.scalars(query.order_by(Loan.id.desc())))

    def add(self, loan: Loan) -> Loan:
        self.db.add(loan)
        self.db.commit()
        self.db.refresh(loan)
        return loan

    def save(self, loan: Loan) -> Loan:
        self.db.commit()
        self.db.refresh(loan)
        return loan
