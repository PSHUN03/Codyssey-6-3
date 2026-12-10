"""대여와 반납: 이 서비스의 핵심 상태 변경 로직.

상태는 대여중(ON_LOAN) -> 반납완료(RETURNED) 한 방향으로만 바뀐다. 바꾸는 코드는 return_loan 한 곳뿐이다.
규칙:
- 이미 대여중인 책은 다시 빌릴 수 없다(한 권씩 관리).
- 한 회원은 동시에 최대 3권까지 빌릴 수 있다.
- 대여 기간은 14일이다.
- 자기 대여 기록만 보고 반납할 수 있다. 다른 회원의 기록은 없는 것처럼 안내한다.
- 이미 반납된 기록은 다시 반납할 수 없다(두 번 눌러도 상태가 꼬이지 않게).
"""

from datetime import date, datetime, timedelta

from app.errors import BusinessRuleError, NotFoundError
from app.models.loan import Loan, LoanStatus
from app.models.member import Member
from app.repositories.book_repository import BookRepository
from app.repositories.loan_repository import LoanRepository
from app.schemas.loan import LoanView

LOAN_DAYS = 14
MAX_ACTIVE_LOANS = 3


class LoanService:
    def __init__(self, loans: LoanRepository, books: BookRepository):
        self.loans = loans
        self.books = books

    def borrow(self, member: Member, book_id: int) -> LoanView:
        book = self.books.get(book_id)
        if book is None:
            raise NotFoundError(f"{book_id}번 도서를 찾을 수 없습니다.")
        if self.loans.active_loan_for_book(book_id) is not None:
            raise BusinessRuleError("이미 대여 중인 도서입니다.", f"/app/books/{book_id}")
        if self.loans.count_active_for_member(member.id) >= MAX_ACTIVE_LOANS:
            raise BusinessRuleError(f"동시에 {MAX_ACTIVE_LOANS}권까지만 빌릴 수 있습니다. 반납 후 다시 빌려 주세요.", f"/app/books/{book_id}")
        loan = Loan(member=member, book=book, status=LoanStatus.ON_LOAN,
                    loaned_at=datetime.now(), due_date=date.today() + timedelta(days=LOAN_DAYS))
        return LoanView.from_loan(self.loans.add(loan))

    def return_loan(self, member: Member, loan_id: int) -> LoanView:
        """대여중 -> 반납완료. 반납 시각을 기록한다."""
        loan = self._find_own(member, loan_id)
        if loan.status is not LoanStatus.ON_LOAN:
            raise BusinessRuleError("이미 반납된 대여입니다.", f"/app/loans/{loan_id}")
        loan.status = LoanStatus.RETURNED
        loan.returned_at = datetime.now()
        return LoanView.from_loan(self.loans.save(loan))

    def list_my_loans(self, member: Member, status: str | None = None) -> list[LoanView]:
        wanted = None
        if status == "on_loan":
            wanted = LoanStatus.ON_LOAN
        elif status == "returned":
            wanted = LoanStatus.RETURNED
        if wanted is None:
            loans = member.loans  # 회원 -> 대여 기록 관계(member.loans)를 그대로 쓴다.
        else:
            loans = self.loans.list_for_member(member.id, wanted)
        return [LoanView.from_loan(loan) for loan in loans]

    def get_my_loan(self, member: Member, loan_id: int) -> LoanView:
        return LoanView.from_loan(self._find_own(member, loan_id))

    def _find_own(self, member: Member, loan_id: int) -> Loan:
        loan = self.loans.get(loan_id)
        if loan is None or loan.member_id != member.id:
            raise NotFoundError(f"{loan_id}번 대여 기록을 찾을 수 없습니다.")
        return loan
