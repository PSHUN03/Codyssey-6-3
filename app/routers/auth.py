"""로그인, 로그아웃, 회원가입(공개 경로)."""

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app.auth.dependencies import get_current_member
from app.auth.session import flash, log_in, log_out
from app.errors import FormError
from app.models.member import Member
from app.routers.deps import get_auth_service
from app.schemas.member import SignupForm
from app.services.auth_service import AuthService
from app.templating import templates

router = APIRouter()
DEFAULT_AFTER_LOGIN = "/app/books"


def safe_next(next_path: str) -> str:
    """로그인 뒤 돌아갈 주소. 이 사이트 안의 경로만 허용한다(다른 사이트로 보내는 주소는 무시)."""
    if next_path.startswith("/") and not next_path.startswith("//") and "\\" not in next_path:
        return next_path
    return DEFAULT_AFTER_LOGIN


@router.get("/login")
def login_form(request: Request, next: str = DEFAULT_AFTER_LOGIN, member: Member | None = Depends(get_current_member)):
    if member is not None:
        return RedirectResponse(safe_next(next), status_code=303)
    return templates.TemplateResponse(request, "auth/login.html", {"next": safe_next(next), "username": "", "error": None})


@router.post("/login")
def login(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    next: str = Form(DEFAULT_AFTER_LOGIN),
    service: AuthService = Depends(get_auth_service),
):
    member = service.authenticate(username, password)
    if member is None:
        context = {"next": safe_next(next), "username": username, "error": "아이디 또는 비밀번호가 올바르지 않습니다."}
        return templates.TemplateResponse(request, "auth/login.html", context, status_code=401)
    log_in(request, member)
    flash(request, f"{member.name}님, 로그인했습니다.")
    return RedirectResponse(safe_next(next), status_code=303)


@router.post("/logout")
def logout(request: Request):
    log_out(request)
    flash(request, "로그아웃했습니다.")
    return RedirectResponse("/", status_code=303)


@router.get("/signup")
def signup_form(request: Request):
    return templates.TemplateResponse(request, "auth/signup.html", {"form": SignupForm(), "errors": {}})


@router.post("/signup")
def signup(
    request: Request,
    username: str = Form(""),
    name: str = Form(""),
    password: str = Form(""),
    password_confirm: str = Form(""),
    service: AuthService = Depends(get_auth_service),
):
    form = SignupForm(username=username, name=name, password=password, password_confirm=password_confirm)
    try:
        member = service.signup(form)
    except FormError as error:
        form.password = form.password_confirm = ""  # 비밀번호는 화면에 다시 채우지 않는다.
        return templates.TemplateResponse(request, "auth/signup.html", {"form": form, "errors": error.errors}, status_code=422)
    log_in(request, member)
    flash(request, f"{member.name}님, 가입을 환영합니다.")
    return RedirectResponse(DEFAULT_AFTER_LOGIN, status_code=303)
