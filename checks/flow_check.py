"""실행 중인 서버(http://127.0.0.1:8000)에 실제 HTTP 요청을 보내 인증, 인가, 대여/반납 흐름을 확인한다.

실행: 서버를 켠 뒤 다른 터미널에서 python checks/flow_check.py
- 표준 라이브러리만 쓴다. 회원마다 쿠키 저장소(CookieJar)를 따로 둬서 브라우저 두 개처럼 동작한다.
- 리다이렉트는 따라가지 않고 상태 코드와 Location을 직접 본다.
- 빌린 책은 마지막에 모두 반납하고, 만든 도서는 지운다. 회원가입으로 만든 확인용 계정은 남는다.
"""

import http.cookiejar
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000")
results = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Browser:
    """쿠키를 기억하는 간단한 클라이언트."""

    def __init__(self):
        self.opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def go(self, method, path, data=None):
        body = None if data is None else urllib.parse.urlencode(data).encode("utf-8")
        req = urllib.request.Request(BASE + path, data=body, method=method)
        try:
            with self.opener.open(req) as response:
                return response.status, response.headers.get("Location"), response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            return error.code, error.headers.get("Location"), error.read().decode("utf-8")

    def get(self, path):
        return self.go("GET", path)

    def post(self, path, data=None):
        return self.go("POST", path, data or {})


def check(name, condition, detail=""):
    results.append(condition)
    print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))


def loan_id_from(location):
    match = re.fullmatch(r"/app/loans/(\d+)", location or "")
    return None if match is None else match.group(1)


def main():
    guest = Browser()
    print("# 1. 로그인 전")
    status, _, body = guest.get("/")
    check("홈은 공개, [로그인] 버튼이 보이고 환영 문구는 없음", status == 200 and ">로그인</a>" in body and "환영합니다" not in body, f"{status}")
    for path in ["/app/books", "/app/books/1", "/app/loans", "/app/books/new"]:
        status, location, _ = guest.get(path)
        check(f"GET {path} -> 로그인 화면으로", status == 303 and location == "/login?next=" + urllib.parse.quote(path), f"{status} Location: {location}")
    status, location, _ = guest.post("/app/books/1/borrow")
    check("POST 대여도 막힘 -> 로그인 화면으로", status == 303 and location == "/login?next=/app/books", f"{status} Location: {location}")
    status, _, body = guest.get("/login?next=/app/books")
    check("로그인 화면에 '로그인이 필요한 화면' 안내", status == 200 and "로그인이 필요한 화면입니다" in body, f"{status}")

    print("# 2. 로그인")
    status, location, body = guest.post("/login", {"username": "librarian", "password": "wrong-password", "next": "/app/books"})
    check("틀린 비밀번호 -> 401, 실패 안내, 세션 없음", status == 401 and "아이디 또는 비밀번호가 올바르지 않습니다." in body and location is None, f"{status}")
    status, location, _ = guest.post("/login", {"username": "librarian", "password": "library1234", "next": "//evil.example.com"})
    check("다른 사이트 next는 무시하고 도서 목록으로", status == 303 and location == "/app/books", f"{status} Location: {location}")
    librarian = guest
    status, _, body = librarian.get("/app/books")
    check("로그인 후 '테스트사서님 환영합니다', [로그아웃], 성공 안내", status == 200 and "테스트사서님 환영합니다" in body
          and "로그아웃" in body and "테스트사서님, 로그인했습니다." in body, f"{status}")

    print("# 3. 대여 (대여 가능 -> 대여중)")
    status, _, body = librarian.get("/app/books/1")
    check("상세: 대여 가능, [대여하기] 버튼", "대여 가능" in body and "/app/books/1/borrow" in body)
    status, location, _ = librarian.post("/app/books/1/borrow")
    loan_id = loan_id_from(location)
    check("POST 대여 -> 303 -> 대여 상세", status == 303 and loan_id is not None, f"{status} Location: {location}")
    status, _, body = librarian.get(location)
    check("대여 상세: 상태 '대여중', [반납하기], 반납 예정일 안내", "대여중" in body and f"/app/loans/{loan_id}/return" in body and "반납해 주세요" in body)
    status, location, _ = librarian.post("/app/books/1/borrow")
    status, _, body = librarian.get(location)
    check("같은 책 다시 대여 -> 거부, 도서 상세로 돌아와 안내", location == "/app/books/1" and "이미 대여 중인 도서입니다." in body, f"Location: {location}")
    check("도서 상세에 대여 기록(관계 데이터): 회원 이름과 상태", "테스트사서" in body and re.search(r"대여 기록 \(\d+건\)", body) is not None and "대여하기" not in body)
    status, _, body = librarian.get("/app/books?availability=loaned")
    check("필터 '대여중'에 이 책만", "바람이 머무는 골목" in body and "별을 세는 물리학" not in body)
    status, location, _ = librarian.post("/app/books/1/delete")
    status, _, body = librarian.get(location)
    check("대여 중인 책 삭제 -> 거부", location == "/app/books/1" and "대여 중인 도서는 삭제할 수 없습니다" in body, f"Location: {location}")

    print("# 4. 다른 회원")
    reader = Browser()
    reader.post("/login", {"username": "reader", "password": "reader1234", "next": "/app/loans"})
    status, _, body = reader.get(f"/app/loans/{loan_id}")
    check("다른 회원의 대여 기록 -> 404 안내", status == 404 and "대여 기록을 찾을 수 없습니다" in body, f"{status}")
    status, _, body = reader.post(f"/app/loans/{loan_id}/return")
    check("다른 회원이 반납 시도 -> 404, 상태 그대로", status == 404, f"{status}")
    status, _, body = reader.get("/app/loans")
    check("reader의 대여 기록은 비어 있음", "테스트회원님의 대여 기록" in body and "대여 기록이 없습니다" in body)

    print("# 5. 반납 (대여중 -> 반납완료)")
    status, location, _ = librarian.post(f"/app/loans/{loan_id}/return")
    check("POST 반납 -> 303 -> 대여 상세", status == 303 and location == f"/app/loans/{loan_id}", f"{status} Location: {location}")
    status, _, body = librarian.get(location)
    check("상태 '반납완료', 반납일시 기록, [반납하기] 사라짐, 변경 안내", "반납완료" in body and "대여중 → 반납완료" in body
          and f"/app/loans/{loan_id}/return" not in body)
    status, location, _ = librarian.post(f"/app/loans/{loan_id}/return")
    status, _, body = librarian.get(location)
    check("한 번 더 반납 -> 거부", "이미 반납된 대여입니다." in body)
    status, _, body = librarian.get("/app/loans?status=returned")
    check("내 대여 기록 필터 '반납완료'에 표시", "바람이 머무는 골목" in body and "반납완료" in body)

    print("# 6. 동시 대여 3권 제한")
    extra = []
    for book_id in (2, 3, 4):
        _, location, _ = librarian.post(f"/app/books/{book_id}/borrow")
        extra.append(loan_id_from(location))
    _, location, _ = librarian.post("/app/books/5/borrow")
    _, _, body = librarian.get(location)
    check("4권째 대여 -> 거부", all(extra) and location == "/app/books/5" and "3권까지만" in body, f"Location: {location}")
    status, _, body = librarian.get("/")
    check("홈에 지금 빌린 책 3권 표시", "지금 빌린 책은 3권" in body)
    for each in extra:
        librarian.post(f"/app/loans/{each}/return")

    print("# 7. 도서 CRUD와 삭제 정책")
    status, location, _ = librarian.post("/app/books", {"title": "확인용 도서", "author": "확인 저자", "published_year": "2024", "memo": ""})
    new_id = (location or "").rsplit("/", 1)[-1]
    check("도서 등록 -> 303 -> 상세", status == 303 and new_id.isdigit(), f"{status} Location: {location}")
    _, loc, _ = librarian.post(f"/app/books/{new_id}/borrow")
    librarian.post(f"/app/loans/{loan_id_from(loc)}/return")
    status, location, _ = librarian.post(f"/app/books/{new_id}/delete")
    check("반납된 기록만 있는 도서 삭제 -> 303 -> 목록", status == 303 and location == "/app/books", f"{status} Location: {location}")
    status, _, body = librarian.get(f"/app/loans/{loan_id_from(loc)}")
    check("도서와 함께 대여 기록도 삭제됨(cascade)", status == 404, f"{status}")

    print("# 8. 회원가입")
    newbie = Browser()
    username = f"check_{int(time.time())}"
    status, _, body = newbie.post("/signup", {"username": "AB", "name": "", "password": "short", "password_confirm": "x"})
    check("잘못된 가입 입력 -> 422, 필드별 안내", status == 422 and "4~20자" in body and "8자 이상" in body and "일치하지 않습니다" in body, f"{status}")
    status, location, _ = newbie.post("/signup", {"username": username, "name": "확인회원", "password": "check12345", "password_confirm": "check12345"})
    check("가입 -> 303 -> 도서 목록, 바로 로그인됨", status == 303 and location == "/app/books", f"{status} Location: {location}")
    status, _, body = newbie.get("/app/books")
    check("가입 환영 안내와 환영 문구", "확인회원님, 가입을 환영합니다." in body and "확인회원님 환영합니다" in body)
    status, _, body = Browser().post("/signup", {"username": username, "name": "중복", "password": "check12345", "password_confirm": "check12345"})
    check("같은 아이디로 다시 가입 -> 거부", status == 422 and "이미 쓰고 있는 아이디입니다." in body, f"{status}")

    print("# 9. 로그아웃과 공통 오류 화면")
    status, location, _ = librarian.post("/logout")
    check("로그아웃 -> 303 -> 홈", status == 303 and location == "/", f"{status} Location: {location}")
    status, _, body = librarian.get("/")
    check("홈에 로그아웃 안내와 [로그인] 버튼", "로그아웃했습니다." in body and ">로그인</a>" in body and "환영합니다" not in body)
    status, location, _ = librarian.get("/app/loans")
    check("로그아웃 뒤 보호 경로 -> 로그인 화면으로", status == 303 and location.startswith("/login"), f"{status} Location: {location}")
    status, _, body = reader.get("/no-such-page")
    check("없는 주소 -> 공통 안내 화면 404", status == 404 and "페이지를 찾을 수 없습니다" in body, f"{status}")
    status, _, body = reader.get("/app/books/abc")
    check("잘못된 번호 형식 -> 공통 안내 화면 400", status == 400 and "잘못된 요청입니다" in body, f"{status}")
    status, _, body = reader.get("/app/books/9999")
    check("없는 도서 -> 공통 안내 화면 404", status == 404 and "9999번 도서를 찾을 수 없습니다." in body, f"{status}")

    print(f"{sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
