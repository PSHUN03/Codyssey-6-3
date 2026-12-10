"""GitHub OAuth2 소셜 로그인 (Authorization Code Flow).

흐름
1. /auth/github/login: 무작위 state를 세션에 저장하고 GitHub 승인 화면으로 보낸다.
2. 사용자가 GitHub에서 승인하면 GitHub가 /auth/github/callback?code=...&state=... 로 돌려보낸다.
3. state가 세션 값과 같은지 확인한다(다른 사이트가 만든 콜백 요청을 막는다).
4. 서버가 code와 client_secret으로 access token을 받는다(브라우저를 거치지 않는 서버 간 요청).
5. token으로 GitHub 사용자 정보(id, login, name)를 읽는다. 토큰은 저장하지 않고 버린다.

설정(환경 변수). 둘 중 하나라도 없으면 소셜 로그인 버튼을 숨긴다.
- GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET: GitHub OAuth App에서 발급. 비밀값은 저장소에 넣지 않는다.
- GITHUB_OAUTH_URL, GITHUB_API_URL: 기본값은 실제 GitHub. 확인 스크립트(checks/fake_github.py)가 가짜 서버로 바꿀 때만 쓴다.
외부 라이브러리를 쓰지 않으려고 표준 라이브러리 urllib로 요청한다.
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass


class GitHubLoginError(Exception):
    """GitHub와 주고받는 중 실패. 사용자에게는 로그인 화면에서 안내한다."""


@dataclass
class GitHubProfile:
    id: int
    login: str
    name: str | None


def _setting(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def is_enabled() -> bool:
    return bool(_setting("GITHUB_CLIENT_ID") and _setting("GITHUB_CLIENT_SECRET"))


def authorize_url(redirect_uri: str, state: str) -> str:
    query = urllib.parse.urlencode({
        "client_id": _setting("GITHUB_CLIENT_ID"),
        "redirect_uri": redirect_uri,
        "scope": "read:user",  # 공개 프로필만 읽는다.
        "state": state,
        "allow_signup": "false",
    })
    return f"{_setting('GITHUB_OAUTH_URL', 'https://github.com')}/login/oauth/authorize?{query}"


def _request_json(request: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise GitHubLoginError(f"GitHub 요청 실패: {error}") from error


def exchange_code(code: str, redirect_uri: str) -> str:
    """승인 code를 access token으로 바꾼다."""
    body = urllib.parse.urlencode({
        "client_id": _setting("GITHUB_CLIENT_ID"),
        "client_secret": _setting("GITHUB_CLIENT_SECRET"),
        "code": code,
        "redirect_uri": redirect_uri,
    }).encode("utf-8")
    request = urllib.request.Request(
        f"{_setting('GITHUB_OAUTH_URL', 'https://github.com')}/login/oauth/access_token",
        data=body, method="POST", headers={"Accept": "application/json"},
    )
    data = _request_json(request)
    token = data.get("access_token")
    if not token:  # code가 만료됐거나 이미 쓰인 경우 GitHub는 200과 함께 error 필드를 보낸다.
        raise GitHubLoginError(f"토큰 발급 실패: {data.get('error', 'unknown')}")
    return token


def fetch_profile(token: str) -> GitHubProfile:
    request = urllib.request.Request(
        f"{_setting('GITHUB_API_URL', 'https://api.github.com')}/user",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "small-library-app"},
    )
    data = _request_json(request)
    if "id" not in data or "login" not in data:
        raise GitHubLoginError("사용자 정보 형식이 올바르지 않습니다.")
    return GitHubProfile(id=int(data["id"]), login=str(data["login"]), name=data.get("name"))
