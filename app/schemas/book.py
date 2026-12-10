"""화면과 서비스 사이에서 주고받는 도서 데이터 모양. 템플릿에는 ORM 객체 대신 이 값들을 넘긴다."""

from datetime import datetime

from pydantic import BaseModel

from app.schemas.loan import LoanView


class BookForm(BaseModel):
    """폼에서 받은 값(문자열 그대로). 검증은 BookService가 한다."""

    title: str = ""
    author: str = ""
    published_year: str = ""
    memo: str = ""


class BookView(BaseModel):
    id: int
    title: str
    author: str
    published_year: int | None
    memo: str | None
    created_at: datetime
    updated_at: datetime
    is_available: bool  # 지금 대여 중인 기록이 없으면 True

    @property
    def created_text(self):
        return self.created_at.strftime("%Y-%m-%d %H:%M")

    @property
    def updated_text(self):
        return self.updated_at.strftime("%Y-%m-%d %H:%M")


class BookDetailView(BookView):
    """상세 화면용: 이 도서의 대여 기록(book.loans 관계)까지 담는다."""

    loans: list[LoanView]
