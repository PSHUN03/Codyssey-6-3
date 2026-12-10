"""회원가입 폼 값."""

from pydantic import BaseModel


class SignupForm(BaseModel):
    username: str = ""
    name: str = ""
    password: str = ""
    password_confirm: str = ""
