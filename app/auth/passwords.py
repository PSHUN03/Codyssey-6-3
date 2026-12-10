"""비밀번호 해싱. DB에는 bcrypt 해시만 저장하고, 로그인 때 입력값을 같은 방식으로 확인한다.

bcrypt는 해시마다 무작위 salt를 넣고 계산을 일부러 느리게 해서, 해시가 새어도 원래 비밀번호를 찾기 어렵게 한다.
bcrypt는 72바이트까지만 쓰므로 그보다 긴 비밀번호는 회원가입 검증에서 막는다(AuthService).
"""

import bcrypt


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
