"""도서 비즈니스 로직: 입력 검증, 없는 도서 처리, 대여 중인 도서 삭제 금지, ORM -> 화면용 값 변환."""

from datetime import date

from app.errors import BusinessRuleError, FormError, NotFoundError
from app.models.book import Book
from app.models.loan import LoanStatus
from app.repositories.book_repository import BookRepository
from app.schemas.book import BookDetailView, BookForm, BookView
from app.schemas.loan import LoanView

AVAILABILITY_FILTERS = ("available", "loaned")


def is_available(book: Book) -> bool:
    for loan in book.loans:
        if loan.status is LoanStatus.ON_LOAN:
            return False
    return True


def to_view(book: Book) -> BookView:
    return BookView(
        id=book.id, title=book.title, author=book.author, published_year=book.published_year, memo=book.memo,
        created_at=book.created_at, updated_at=book.updated_at, is_available=is_available(book),
    )


class BookService:
    def __init__(self, repository: BookRepository):
        self.repository = repository

    # ---------------------------------------------------------- 조회
    def list_books(self, keyword: str | None = None, availability: str | None = None) -> list[BookView]:
        keyword = (keyword or "").strip() or None
        if availability not in AVAILABILITY_FILTERS:
            availability = None
        return [to_view(book) for book in self.repository.list(keyword, availability)]

    def count_books(self) -> int:
        return self.repository.count()

    def get_book(self, book_id: int) -> BookView:
        return to_view(self._find(book_id))

    def get_book_detail(self, book_id: int) -> BookDetailView:
        """도서와 그 도서의 대여 기록(book.loans 관계)을 함께 돌려준다."""
        book = self._find(book_id)
        loans = [LoanView.from_loan(loan) for loan in book.loans]
        return BookDetailView(**to_view(book).model_dump(), loans=loans)

    # ---------------------------------------------------------- 변경
    def create_book(self, form: BookForm) -> BookView:
        book = self.repository.add(Book(**self.validate(form)))
        return to_view(book)

    def update_book(self, book_id: int, form: BookForm) -> BookView:
        book = self._find(book_id)
        for name, value in self.validate(form).items():
            setattr(book, name, value)
        return to_view(self.repository.save(book))

    def delete_book(self, book_id: int) -> str:
        """대여 중인 도서는 지울 수 없다. 반납된 대여 기록은 cascade로 함께 지운다(Book.loans 주석)."""
        book = self._find(book_id)
        if not is_available(book):
            raise BusinessRuleError("대여 중인 도서는 삭제할 수 없습니다. 반납 후 삭제해 주세요.", f"/app/books/{book_id}")
        title = book.title
        self.repository.delete(book)
        return title

    # ---------------------------------------------------------- 내부
    def _find(self, book_id: int) -> Book:
        book = self.repository.get(book_id)
        if book is None:
            raise NotFoundError(f"{book_id}번 도서를 찾을 수 없습니다.")
        return book

    @staticmethod
    def validate(form: BookForm) -> dict:
        """폼 값을 검사해 저장할 값으로 바꾼다. 문제가 있으면 FormError.

        제목, 저자는 필수(100자, 50자 이하). 출판년도는 선택이며 1000부터 내년까지. 메모는 선택.
        """
        errors = {}
        title = form.title.strip()
        author = form.author.strip()
        year_text = form.published_year.strip()
        memo = form.memo.strip()

        if title == "":
            errors["title"] = "제목을 입력해 주세요."
        elif len(title) > 100:
            errors["title"] = "제목은 100자 이하로 입력해 주세요."
        if author == "":
            errors["author"] = "저자를 입력해 주세요."
        elif len(author) > 50:
            errors["author"] = "저자는 50자 이하로 입력해 주세요."

        year = None
        if year_text != "":
            max_year = date.today().year + 1
            if not year_text.isdigit():
                errors["published_year"] = "출판년도는 숫자로 입력해 주세요."
            elif not 1000 <= int(year_text) <= max_year:
                errors["published_year"] = f"출판년도는 1000부터 {max_year} 사이로 입력해 주세요."
            else:
                year = int(year_text)

        if errors:
            raise FormError(errors)
        return {"title": title, "author": author, "published_year": year, "memo": memo or None}
