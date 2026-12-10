"""도서 CRUD (보호 경로 /app/books). 라우터 전체에 require_login이 걸려 있다.

  GET  /app/books              목록 (?q=검색어 &availability=available|loaned)
  GET  /app/books/new          등록 폼
  POST /app/books              등록 -> 303 -> 상세
  GET  /app/books/{id}         상세 + 이 책의 대여 기록(관계 데이터)
  GET  /app/books/{id}/edit    수정 폼
  POST /app/books/{id}/edit    수정 -> 303 -> 상세
  POST /app/books/{id}/delete  삭제 -> 303 -> 목록 (대여 중이면 거부)
"""

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app.auth.dependencies import require_login
from app.auth.session import flash
from app.errors import FormError
from app.routers.deps import get_book_service
from app.schemas.book import BookForm
from app.services.book_service import BookService
from app.templating import templates

router = APIRouter(prefix="/app/books", dependencies=[Depends(require_login)])


def book_form(title: str = Form(""), author: str = Form(""), published_year: str = Form(""), memo: str = Form("")) -> BookForm:
    """폼 필드를 Form()으로 받아 BookForm 하나로 묶는다. 등록과 수정이 함께 쓴다."""
    return BookForm(title=title, author=author, published_year=published_year, memo=memo)


def render_form(request: Request, mode: str, form: BookForm, errors=None, book_id=None, status_code=200):
    action = "/app/books" if mode == "create" else f"/app/books/{book_id}/edit"
    context = {"mode": mode, "form": form, "errors": errors or {}, "action": action, "book_id": book_id}
    return templates.TemplateResponse(request, "books/form.html", context, status_code=status_code)


@router.get("")
def list_books(request: Request, q: str = "", availability: str = "", service: BookService = Depends(get_book_service)):
    books = service.list_books(q, availability)
    context = {"books": books, "q": q.strip(), "availability": availability}
    return templates.TemplateResponse(request, "books/list.html", context)


@router.get("/new")
def new_book_form(request: Request):
    return render_form(request, "create", BookForm())


@router.post("")
def create_book(request: Request, form: BookForm = Depends(book_form), service: BookService = Depends(get_book_service)):
    try:
        book = service.create_book(form)
    except FormError as error:
        return render_form(request, "create", form, error.errors, status_code=422)
    flash(request, "도서를 등록했습니다.")
    return RedirectResponse(f"/app/books/{book.id}", status_code=303)


@router.get("/{book_id}")
def book_detail(request: Request, book_id: int, service: BookService = Depends(get_book_service)):
    book = service.get_book_detail(book_id)  # 없으면 NotFoundError -> 전역 처리기가 안내 화면을 보여 준다.
    return templates.TemplateResponse(request, "books/detail.html", {"book": book})


@router.get("/{book_id}/edit")
def edit_book_form(request: Request, book_id: int, service: BookService = Depends(get_book_service)):
    book = service.get_book(book_id)
    year = "" if book.published_year is None else str(book.published_year)
    form = BookForm(title=book.title, author=book.author, published_year=year, memo=book.memo or "")
    return render_form(request, "edit", form, book_id=book_id)


@router.post("/{book_id}/edit")
def update_book(request: Request, book_id: int, form: BookForm = Depends(book_form), service: BookService = Depends(get_book_service)):
    try:
        service.update_book(book_id, form)
    except FormError as error:
        return render_form(request, "edit", form, error.errors, book_id=book_id, status_code=422)
    flash(request, "도서 정보를 수정했습니다.")
    return RedirectResponse(f"/app/books/{book_id}", status_code=303)


@router.post("/{book_id}/delete")
def delete_book(request: Request, book_id: int, service: BookService = Depends(get_book_service)):
    title = service.delete_book(book_id)
    flash(request, f"'{title}'을(를) 삭제했습니다.")
    return RedirectResponse("/app/books", status_code=303)
