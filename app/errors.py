"""앱 전체에서 쓰는 예외. main.py의 전역 예외 처리기가 종류마다 같은 방식으로 사용자에게 안내한다.

- LoginRequiredError: 로그인 화면으로 보낸다(원래 가려던 주소를 next로 기억).
- NotFoundError: 안내 화면(404).
- BusinessRuleError: 규칙 위반(이미 대여 중 등). redirect_to가 있으면 그 화면으로 보내고 안내 문구를 띄운다(PRG 유지).
"""


class LoginRequiredError(Exception):
    def __init__(self, next_path: str):
        super().__init__("login required")
        self.next_path = next_path


class NotFoundError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class BusinessRuleError(Exception):
    def __init__(self, message: str, redirect_to: str | None = None):
        super().__init__(message)
        self.message = message
        self.redirect_to = redirect_to


class FormError(Exception):
    """폼 입력이 규칙에 맞지 않을 때. errors는 필드 이름 -> 안내 문구."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("invalid form")
        self.errors = errors
