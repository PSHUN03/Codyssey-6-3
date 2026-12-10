"""GitHub 소셜 로그인 (공개 경로). 흐름 설명은 app/auth/github.py 참고.

  GET /auth/github/login      GitHub 승인 화면으로 보냄
  GET /auth/github/callback   GitHub가 돌려보내는 주소. 확인 후 로그인 -> 303 -> 도서 목록
"""

import secrets

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from app.auth import github
from app.auth.session import flash, log_in
from app.routers.deps import get_auth_service
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth/github")


def callback_url(request: Request) -> str:
    # 배포 환경(프록시 뒤)에서는 uvicorn --proxy-headers 덕분에 https 주소로 만들어진다.
    return str(request.url_for("github_callback"))


def fail(request: Request, text: str) -> RedirectResponse:
    flash(request, text, "error")
    return RedirectResponse("/login", status_code=303)


@router.get("/login")
def github_login(request: Request):
    if not github.is_enabled():
        return fail(request, "GitHub 로그인이 설정되지 않았습니다. 아이디와 비밀번호로 로그인해 주세요.")
    state = secrets.token_urlsafe(24)
    request.session["oauth_state"] = state
    return RedirectResponse(github.authorize_url(callback_url(request), state), status_code=303)


@router.get("/callback", name="github_callback")
def github_callback(request: Request, code: str = "", state: str = "", error: str = "",
                    service: AuthService = Depends(get_auth_service)):
    expected = request.session.pop("oauth_state", None)
    if error:  # 사용자가 GitHub 화면에서 [Cancel]을 누른 경우 등
        return fail(request, "GitHub 로그인을 취소했습니다.")
    if not code or expected is None or not secrets.compare_digest(state, expected):
        return fail(request, "GitHub 로그인 요청을 확인할 수 없습니다. 다시 시도해 주세요.")
    try:
        token = github.exchange_code(code, callback_url(request))
        profile = github.fetch_profile(token)
    except github.GitHubLoginError:
        return fail(request, "GitHub에서 정보를 받아오지 못했습니다. 잠시 뒤 다시 시도해 주세요.")
    member = service.login_with_github(profile)
    log_in(request, member)
    flash(request, f"{member.name}님, GitHub 계정으로 로그인했습니다.")
    return RedirectResponse("/app/books", status_code=303)
