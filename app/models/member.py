"""회원 ORM 모델. 로그인 계정이기도 하다."""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Member(Base):
    __tablename__ = "members"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)  # 로그인 아이디
    # bcrypt 해시. 원래 비밀번호는 저장하지 않는다. GitHub로만 가입한 회원은 비밀번호가 없어 NULL이다.
    password_hash: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # GitHub 계정 번호(소셜 로그인). 아이디(login)는 바뀔 수 있어서 바뀌지 않는 숫자 id로 회원을 찾는다.
    github_id: Mapped[int | None] = mapped_column(Integer, nullable=True, unique=True)
    name: Mapped[str] = mapped_column(String(30), nullable=False)  # 화면에 보이는 이름
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)

    # 회원 1 : N 대여 기록 (양방향: Loan.member와 짝)
    # 삭제 정책: 회원을 지워도 대여 기록은 지우지 않는다.
    #   대여 기록은 "누가 어떤 책을 언제 빌리고 반납했는지"를 남기는 장부라서, 회원과 함께 사라지면 안 된다.
    #   그래서 cascade에 delete를 넣지 않았고, passive_deletes="all"로 SQLAlchemy가 member_id를 NULL로 바꾸려 하지 않게 했다.
    #   대여 기록이 남아 있는 회원을 지우려 하면 DB의 외래 키(ON DELETE RESTRICT)가 막는다. (회원 탈퇴 기능은 범위 밖)
    loans: Mapped[list["Loan"]] = relationship(  # noqa: F821
        back_populates="member",
        passive_deletes="all",
        order_by="Loan.id.desc()",
    )
