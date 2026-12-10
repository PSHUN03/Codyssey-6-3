"""대여와 반납 (보호 경로). 상태 변경은 모두 POST -> 303 리다이렉트로 처리한다.

  POST /app/books/{id}/borrow    대여 -> 303 -> 대여 상세 (대여중)
  GET  /app/loans                내 대여 기록 (?status=on_loan|returned)
  GET  /app/loans/{id}           대여 상세 (상태, 대여일, 반납 예정일, 반납일)
  POST /app/loans/{id}/return    반납: 대여중 -> 반납완료 -> 303 -> 대여 상세
"""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from app.auth.dependencies import require_login
from app.auth.session import flash
from app.models.member import Member
from app.routers.deps import get_loan_service
from app.services.loan_service import LoanService
from app.templating import templates

router = APIRouter(prefix="/app", dependencies=[Depends(require_login)])


@router.post("/books/{book_id}/borrow")
def borrow_book(request: Request, book_id: int, member: Member = Depends(require_login), service: LoanService = Depends(get_loan_service)):
    loan = service.borrow(member, book_id)
    flash(request, f"'{loan.book_title}'을(를) 빌렸습니다. {loan.due_date}까지 반납해 주세요.")
    return RedirectResponse(f"/app/loans/{loan.id}", status_code=303)


@router.get("/loans")
def my_loans(request: Request, status: str = "", member: Member = Depends(require_login), service: LoanService = Depends(get_loan_service)):
    loans = service.list_my_loans(member, status)
    return templates.TemplateResponse(request, "loans/list.html", {"loans": loans, "status": status, "member_name": member.name})


@router.get("/loans/{loan_id}")
def loan_detail(request: Request, loan_id: int, member: Member = Depends(require_login), service: LoanService = Depends(get_loan_service)):
    loan = service.get_my_loan(member, loan_id)
    return templates.TemplateResponse(request, "loans/detail.html", {"loan": loan})


@router.post("/loans/{loan_id}/return")
def return_book(request: Request, loan_id: int, member: Member = Depends(require_login), service: LoanService = Depends(get_loan_service)):
    loan = service.return_loan(member, loan_id)
    flash(request, f"'{loan.book_title}' 반납을 처리했습니다. 상태: 대여중 → {loan.status_label}")
    return RedirectResponse(f"/app/loans/{loan.id}", status_code=303)
