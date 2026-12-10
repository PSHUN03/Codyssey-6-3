"""GitHub 소셜 로그인 흐름 확인. 실제 GitHub 대신 이 스크립트 안의 가짜 GitHub 서버를 쓴다.

실행: python checks/oauth_check.py  (서버를 따로 켤 필요 없음)
- 가짜 GitHub(127.0.0.1:8765)를 스레드로 띄운다. 승인 화면은 사용자가 바로 [Authorize]를 누른 것처럼 콜백으로 돌려보낸다.
- 앱을 임시 DB로 두 번 띄운다: 8002(GitHub 설정 없음), 8001(가짜 GitHub 설정).
- 우리 앱 코드(state 확인, code -> token 교환, 사용자 조회, 회원 생성/재사용)는 실제와 똑같이 동작한다.
  실제 GitHub와 다른 점은 승인 화면이 없다는 것뿐이다.
"""

import http.cookiejar
import http.server
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
FAKE = "http://127.0.0.1:8765"
CLIENT_ID, CLIENT_SECRET = "fake-client-id", "fake-client-secret"
FAKE_USER = {"id": 990001, "login": "Fake-Octo", "name": "가짜깃허브"}
issued_codes = set()
results = []


class FakeGitHub(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        if url.path == "/login/oauth/authorize":
            code = f"code-{len(issued_codes) + 1}"
            issued_codes.add(code)
            target = query["redirect_uri"] + "?" + urllib.parse.urlencode({"code": code, "state": query.get("state", "")})
            self.send_response(302)
            self.send_header("Location", target)
            self.end_headers()
        elif url.path == "/user":
            if self.headers.get("Authorization") == "Bearer fake-token":
                self.send_json(FAKE_USER)
            else:
                self.send_json({"message": "Bad credentials"}, 401)
        else:
            self.send_json({"message": "Not Found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        form = dict(urllib.parse.parse_qsl(self.rfile.read(length).decode("utf-8")))
        if self.path == "/login/oauth/access_token":
            ok = form.get("client_id") == CLIENT_ID and form.get("client_secret") == CLIENT_SECRET and form.get("code") in issued_codes
            if ok:
                issued_codes.discard(form["code"])  # code는 한 번만 쓸 수 있다(실제 GitHub와 같게).
                self.send_json({"access_token": "fake-token", "token_type": "bearer", "scope": "read:user"})
            else:
                self.send_json({"error": "bad_verification_code"})
        else:
            self.send_json({"message": "Not Found"}, 404)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Browser:
    def __init__(self, base):
        self.base = base
        self.opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def go(self, method, url, data=None):
        if url.startswith("/"):
            url = self.base + url
        body = None if data is None else urllib.parse.urlencode(data).encode("utf-8")
        try:
            with self.opener.open(urllib.request.Request(url, data=body, method=method)) as response:
                return response.status, response.headers.get("Location"), response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            return error.code, error.headers.get("Location"), error.read().decode("utf-8")


def check(name, condition, detail=""):
    results.append(condition)
    print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))


def start_app(port, db_path, github):
    env = dict(os.environ, DATABASE_URL=f"sqlite:///{db_path}")
    for key in ("GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET", "GITHUB_OAUTH_URL", "GITHUB_API_URL"):
        env.pop(key, None)
    if github:
        env.update(GITHUB_CLIENT_ID=CLIENT_ID, GITHUB_CLIENT_SECRET=CLIENT_SECRET, GITHUB_OAUTH_URL=FAKE, GITHUB_API_URL=FAKE)
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)], cwd=PROJECT, env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1)
            return process
        except OSError:
            time.sleep(0.1)
    process.terminate()
    raise RuntimeError("앱이 시작되지 않았습니다.")


def run_checks(tmp):
    print("# 1. GitHub 설정이 없을 때")
    app = start_app(8002, Path(tmp) / "off.db", github=False)
    try:
        b = Browser("http://127.0.0.1:8002")
        _, _, body = b.go("GET", "/login")
        check("로그인 화면에 GitHub 버튼 없음", "GitHub로 로그인" not in body)
        status, location, _ = b.go("GET", "/auth/github/login")
        _, _, body = b.go("GET", location or "/login")
        check("/auth/github/login -> 로그인 화면, 설정 안내", status == 303 and location == "/login" and "설정되지 않았습니다" in body, f"{status} Location: {location}")
    finally:
        app.terminate()
        app.wait()

    print("# 2. GitHub 설정이 있을 때 (가짜 GitHub)")
    db_path = Path(tmp) / "on.db"
    app = start_app(8001, db_path, github=True)
    try:
        b = Browser("http://127.0.0.1:8001")
        _, _, body = b.go("GET", "/login")
        check("로그인 화면에 [GitHub로 로그인] 버튼", "GitHub로 로그인" in body)
        status, location, _ = b.go("GET", "/auth/github/login")
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(location or "").query))
        check("GitHub 승인 주소로 이동, client_id/redirect_uri/state 포함",
              status == 303 and location.startswith(FAKE + "/login/oauth/authorize?") and query.get("client_id") == CLIENT_ID
              and query.get("redirect_uri") == "http://127.0.0.1:8001/auth/github/callback" and len(query.get("state", "")) >= 20,
              f"{status} redirect_uri={query.get('redirect_uri')}")
        status, callback, _ = b.go("GET", location)
        check("GitHub 승인 -> 콜백 주소로 code와 state를 돌려줌", status == 302 and "/auth/github/callback?code=" in callback, f"{status}")
        status, location, _ = b.go("GET", callback)
        check("콜백 처리 -> 303 -> 도서 목록", status == 303 and location == "/app/books", f"{status} Location: {location}")
        _, _, body = b.go("GET", "/app/books")
        check("GitHub 이름으로 환영 문구와 로그인 안내", "가짜깃허브님 환영합니다" in body and "GitHub 계정으로 로그인했습니다" in body)
        status, location, _ = b.go("POST", "/app/books/1/borrow")
        check("GitHub 회원도 보호 기능(대여) 사용", status == 303 and (location or "").startswith("/app/loans/"), f"{status} Location: {location}")

        b.go("POST", "/logout")
        _, location, _ = b.go("GET", "/auth/github/login")
        _, callback, _ = b.go("GET", location)
        b.go("GET", callback)
        _, _, body = b.go("GET", "/app/loans")
        check("같은 GitHub 계정으로 다시 로그인 -> 같은 회원(앞서 빌린 기록이 보임)", "가짜깃허브님의 대여 기록" in body and "대여중" in body)

        print("# 3. 실패 상황")
        attacker = Browser("http://127.0.0.1:8001")
        _, location, _ = attacker.go("GET", "/auth/github/login")
        _, callback, _ = attacker.go("GET", location)
        forged = callback.split("&state=")[0] + "&state=forged-state"
        status, location, _ = attacker.go("GET", forged)
        _, _, body = attacker.go("GET", "/login")
        check("state가 다르면 거부", status == 303 and location == "/login" and "확인할 수 없습니다" in body, f"{status} Location: {location}")
        status, location, _ = Browser("http://127.0.0.1:8001").go("GET", callback)
        check("세션에 state가 없는 브라우저의 콜백 -> 거부", status == 303 and location == "/login", f"{status} Location: {location}")

        c = Browser("http://127.0.0.1:8001")
        c.go("GET", "/auth/github/login")
        status, location, _ = c.go("GET", "/auth/github/callback?error=access_denied&state=x")
        _, _, body = c.go("GET", "/login")
        check("GitHub에서 취소 -> 취소 안내", location == "/login" and "취소했습니다" in body, f"Location: {location}")

        d = Browser("http://127.0.0.1:8001")
        _, location, _ = d.go("GET", "/auth/github/login")
        _, callback, _ = d.go("GET", location)
        d.go("GET", callback)  # code 사용
        d.go("POST", "/logout")
        _, location, _ = d.go("GET", "/auth/github/login")
        state = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(location).query))["state"]
        used_code = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(callback).query))["code"]
        status, location, _ = d.go("GET", f"/auth/github/callback?code={used_code}&state={state}")
        _, _, body = d.go("GET", "/login")
        check("이미 쓴 code -> 토큰 발급 실패 안내", location == "/login" and "받아오지 못했습니다" in body, f"Location: {location}")
        status, _, body = Browser("http://127.0.0.1:8001").go("POST", "/login", {"username": "gh_990001", "password": "", "next": "/app/books"})
        check("GitHub로만 가입한 회원은 비밀번호 로그인 불가 -> 401", status == 401, f"{status}")
    finally:
        app.terminate()
        app.wait()

    print("# 4. DB에 저장된 회원")
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT id, username, name, github_id, password_hash IS NULL FROM members WHERE github_id IS NOT NULL").fetchall()
    connection.close()
    print("id, username, name, github_id, 비밀번호 없음:", rows)
    check("GitHub 회원은 1명(중복 생성 없음), 비밀번호 해시는 NULL", len(rows) == 1 and rows[0][3] == FAKE_USER["id"] and rows[0][4] == 1)
    check("login에 '-'가 있어 아이디 규칙에 안 맞으므로 gh_<숫자 id>로 생성", rows[0][1] == "gh_990001", rows[0][1])


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), FakeGitHub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            run_checks(tmp)
        finally:
            server.shutdown()
    print(f"{sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
