"""Jinja2 템플릿 설정.

context processor가 모든 화면에 두 값을 자동으로 넣는다.
- current_member: 로그인한 회원의 번호와 이름(세션에서 읽음). 없으면 None. 헤더 UI가 이 값으로 바뀐다.
- flash: 직전 요청이 남긴 안내 문구(한 번 보여 주면 사라짐).
- github_login: GitHub 소셜 로그인 설정 여부(버튼 표시용).
"""

from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.auth import github
from app.auth.session import pop_flash


def auth_context(request: Request) -> dict:
    member_id = request.session.get("member_id")
    current = None if member_id is None else {"id": member_id, "name": request.session.get("member_name")}
    return {"current_member": current, "flash": pop_flash(request), "github_login": github.is_enabled()}


templates = Jinja2Templates(directory=Path(__file__).resolve().parent / "templates", context_processors=[auth_context])
