"""세션 쿠키 읽기/쓰기.

SessionMiddleware(starlette)가 request.session 사전을 서명된 쿠키로 저장한다.
쿠키 내용은 서명(itsdangerous)되어 있어 사용자가 member_id를 바꾸면 서명이 깨져 무시된다.
비밀번호나 해시는 세션에 넣지 않고, 회원 번호와 화면에 보일 이름만 넣는다.
"""

from fastapi import Request

from app.models.member import Member


def log_in(request: Request, member: Member) -> None:
    # 로그인 전 세션 내용을 지우고 새로 쓴다(로그인 전후 세션이 이어지지 않게).
    request.session.clear()
    request.session["member_id"] = member.id
    request.session["member_name"] = member.name


def log_out(request: Request) -> None:
    request.session.clear()


def session_member_id(request: Request) -> int | None:
    return request.session.get("member_id")


def flash(request: Request, text: str, kind: str = "ok") -> None:
    """다음 화면에 한 번만 보여 줄 안내 문구. 리다이렉트(PRG) 뒤 화면에서 꺼내 쓴다."""
    request.session["flash"] = {"kind": kind, "text": text}


def pop_flash(request: Request) -> dict | None:
    return request.session.pop("flash", None)
