"""회원 데이터 접근."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.member import Member


class MemberRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, member_id: int) -> Member | None:
        return self.db.get(Member, member_id)

    def get_by_username(self, username: str) -> Member | None:
        return self.db.scalar(select(Member).where(Member.username == username))

    def get_by_github_id(self, github_id: int) -> Member | None:
        return self.db.scalar(select(Member).where(Member.github_id == github_id))

    def count(self) -> int:
        return self.db.scalar(select(func.count()).select_from(Member))

    def add(self, member: Member) -> Member:
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member
