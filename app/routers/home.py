"""홈 화면(공개). 로그인 여부에 따라 보이는 내용이 다르다."""

from fastapi import APIRouter, Depends, Request

from app.auth.dependencies import get_current_member
from app.models.member import Member
from app.routers.deps import get_book_service, get_loan_service
from app.services.book_service import BookService
from app.services.loan_service import LoanService
from app.templating import templates

router = APIRouter()


@router.get("/")
def home(
    request: Request,
    member: Member | None = Depends(get_current_member),
    books: BookService = Depends(get_book_service),
    loans: LoanService = Depends(get_loan_service),
):
    context = {"book_count": books.count_books(), "on_loan": []}
    if member is not None:
        context["on_loan"] = loans.list_my_loans(member, "on_loan")
    return templates.TemplateResponse(request, "home.html", context)
