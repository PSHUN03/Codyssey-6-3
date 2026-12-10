"""FastAPI 앱 진입점. 실행: uvicorn app.main:app --reload (http://localhost:8000)

- SessionMiddleware: 로그인 정보를 서명된 쿠키 세션에 저장한다(인증 방식 A).
- 라우터: 공개(home, auth)와 보호(books, loans: /app/**)
- 전역 예외 처리기: 로그인 필요, 없는 데이터, 규칙 위반, 잘못된 주소를 한 가지 방식으로 안내한다.
"""

import os
import secrets
from urllib.parse import quote
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import RedirectResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

import app.models  # noqa: F401  모델을 불러와야 Base.metadata에 테이블이 등록된다.
from app.auth.session import flash
from app.database import Base, SessionLocal, engine
from app.errors import BusinessRuleError, LoginRequiredError, NotFoundError
from app.routers import auth, books, home, loans, oauth
from app.seed import seed
from app.templating import templates


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """시작할 때 테이블을 만들고, 비어 있으면 테스트 계정과 샘플 도서를 넣는다."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="작은 도서관 도서 대여", lifespan=lifespan)

# 세션 서명 키는 환경 변수 SESSION_SECRET에서 읽는다. 없으면 실행할 때마다 새로 만든다(재시작하면 다시 로그인해야 함).
# same_site="lax": 다른 사이트에서 보낸 POST 요청에는 세션 쿠키가 붙지 않는다.
# SESSION_HTTPS_ONLY=1(배포 환경): 쿠키를 https 연결에서만 보낸다. 로컬(http)에서는 꺼 둔다.
app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("SESSION_SECRET") or secrets.token_urlsafe(32),
    session_cookie="library_session",
    max_age=8 * 60 * 60,
    same_site="lax",
    https_only=os.environ.get("SESSION_HTTPS_ONLY") == "1",
)
app.include_router(home.router)
app.include_router(auth.router)
app.include_router(oauth.router)
app.include_router(books.router)
app.include_router(loans.router)


def error_page(request: Request, status_code: int, title: str, message: str):
    context = {"title": title, "message": message, "status_code": status_code}
    return templates.TemplateResponse(request, "error.html", context, status_code=status_code)


@app.exception_handler(LoginRequiredError)
def login_required(request: Request, error: LoginRequiredError):
    flash(request, "로그인이 필요한 화면입니다. 로그인해 주세요.", "error")
    return RedirectResponse(f"/login?next={quote(error.next_path)}", status_code=303)


@app.exception_handler(NotFoundError)
def not_found(request: Request, error: NotFoundError):
    return error_page(request, 404, "찾을 수 없습니다", error.message)


@app.exception_handler(BusinessRuleError)
def business_rule(request: Request, error: BusinessRuleError):
    if error.redirect_to:
        flash(request, error.message, "error")
        return RedirectResponse(error.redirect_to, status_code=303)
    return error_page(request, 409, "처리할 수 없습니다", error.message)


@app.exception_handler(RequestValidationError)
def bad_request(request: Request, _error: RequestValidationError):
    return error_page(request, 400, "잘못된 요청입니다", "주소나 입력 형식이 올바르지 않습니다.")


@app.exception_handler(StarletteHTTPException)
def http_error(request: Request, error: StarletteHTTPException):
    if error.status_code == 404:
        return error_page(request, 404, "페이지를 찾을 수 없습니다", "주소를 다시 확인해 주세요.")
    if error.status_code == 405:
        return error_page(request, 405, "허용되지 않는 요청입니다", "이 주소는 이 방식으로 요청할 수 없습니다.")
    return error_page(request, error.status_code, "요청을 처리하지 못했습니다", str(error.detail))
