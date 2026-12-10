"""요청마다 세션 -> 저장소 -> 서비스를 조립해 주는 Depends 함수들."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories.book_repository import BookRepository
from app.repositories.loan_repository import LoanRepository
from app.repositories.member_repository import MemberRepository
from app.services.auth_service import AuthService
from app.services.book_service import BookService
from app.services.loan_service import LoanService


def get_book_service(db: Session = Depends(get_db)) -> BookService:
    return BookService(BookRepository(db))


def get_loan_service(db: Session = Depends(get_db)) -> LoanService:
    return LoanService(LoanRepository(db), BookRepository(db))


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(MemberRepository(db))
