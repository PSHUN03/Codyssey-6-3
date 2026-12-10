"""라우터가 Depends로 쓰는 인증/인가 함수.

- get_current_member: 로그인했으면 Member, 아니면 None. 공개 화면(홈 등)에서 UI를 바꿀 때 쓴다.
- require_login: 로그인하지 않았으면 LoginRequiredError를 낸다.
  /app 라우터 전체에 APIRouter(dependencies=[Depends(require_login)])로 걸어서,
  보호 경로의 어떤 처리 함수도 이 검사를 건너뛸 수 없게 했다.
"""

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.auth.session import log_out, session_member_id
from app.database import get_db
from app.errors import LoginRequiredError
from app.models.member import Member
from app.repositories.member_repository import MemberRepository


def get_current_member(request: Request, db: Session = Depends(get_db)) -> Member | None:
    member_id = session_member_id(request)
    if member_id is None:
        return None
    member = MemberRepository(db).get(member_id)
    if member is None:  # 세션에는 있는데 DB에 없는 회원(예: DB를 새로 만든 뒤)이면 세션을 비운다.
        log_out(request)
    return member


def require_login(request: Request, member: Member | None = Depends(get_current_member)) -> Member:
    if member is None:
        path = request.url.path
        if request.method != "GET":  # POST 주소로 되돌아가면 안 되므로, 폼 제출이었다면 목록으로 보낸다.
            path = "/app/books"
        elif request.url.query:
            path += "?" + request.url.query
        raise LoginRequiredError(path)
    return member
