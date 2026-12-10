"""로그인 확인과 회원가입 규칙."""

import re

from app.auth.github import GitHubProfile

from app.auth.passwords import hash_password, verify_password
from app.errors import FormError
from app.models.member import Member
from app.repositories.member_repository import MemberRepository
from app.schemas.member import SignupForm

USERNAME_PATTERN = re.compile(r"[a-z0-9_]{4,20}")


class AuthService:
    def __init__(self, members: MemberRepository):
        self.members = members

    def authenticate(self, username: str, password: str) -> Member | None:
        """아이디와 비밀번호가 맞으면 회원, 아니면 None.

        아이디가 없는 경우와 비밀번호가 틀린 경우를 구분해 알려 주지 않는다(어느 아이디가 있는지 드러나지 않게).
        """
        member = self.members.get_by_username(username.strip())
        if member is None or member.password_hash is None:  # GitHub로만 가입한 회원은 비밀번호 로그인 불가
            return None
        if not verify_password(password, member.password_hash):
            return None
        return member

    def signup(self, form: SignupForm) -> Member:
        username = form.username.strip()
        name = form.name.strip()
        errors = {}
        if not USERNAME_PATTERN.fullmatch(username):
            errors["username"] = "아이디는 영어 소문자, 숫자, 밑줄(_)로 4~20자입니다."
        elif self.members.get_by_username(username) is not None:
            errors["username"] = "이미 쓰고 있는 아이디입니다."
        if name == "" or len(name) > 30:
            errors["name"] = "이름을 1~30자로 입력해 주세요."
        if len(form.password) < 8:
            errors["password"] = "비밀번호는 8자 이상입니다."
        elif len(form.password.encode("utf-8")) > 72:
            errors["password"] = "비밀번호가 너무 깁니다(72바이트 이하)."
        if form.password != form.password_confirm:
            errors["password_confirm"] = "비밀번호 확인이 일치하지 않습니다."
        if errors:
            raise FormError(errors)
        member = Member(username=username, name=name, password_hash=hash_password(form.password))
        return self.members.add(member)

    def login_with_github(self, profile: GitHubProfile) -> Member:
        """GitHub 계정으로 로그인. 처음 온 GitHub 계정이면 회원을 새로 만든다(비밀번호 없음)."""
        member = self.members.get_by_github_id(profile.id)
        if member is not None:
            return member
        username = f"gh_{profile.login.lower()}"[:30]
        if not USERNAME_PATTERN.fullmatch(username) or self.members.get_by_username(username) is not None:
            username = f"gh_{profile.id}"  # 영문 소문자/숫자/_ 규칙에 안 맞거나 이미 있으면 숫자 id로 만든다.
        name = (profile.name or profile.login)[:30]
        return self.members.add(Member(username=username, name=name, password_hash=None, github_id=profile.id))
