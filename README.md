# Codyssey 6-3 작은 도서관 도서 대여 서비스

6-2에서 만든 도서 관리 앱(FastAPI + SQLAlchemy + Jinja2)에 로그인, 회원, 대여 기록을 더해 도서 대여 서비스로 확장했습니다.

- 인증: 세션 기반(방식 A). `starlette`의 `SessionMiddleware`가 서명된 쿠키에 회원 번호를 저장합니다.
- 모델 3개: 회원(Member), 도서(Book), 대여 기록(Loan). 회원 1:N 대여, 도서 1:N 대여, 둘 다 양방향입니다.
- 상태 변경: 대여 기록이 **대여중 → 반납완료**로 바뀝니다.
- 보너스: 전역 예외 처리, 검색/필터, 비밀번호 해싱과 회원가입을 구현했습니다. 소셜 로그인과 외부 배포는 하지 않았습니다.

## 실행 환경

| 항목 | 버전 |
|---|---|
| Python | 3.14.7 |
| fastapi | 0.166.0 |
| uvicorn | 0.56.0 |
| SQLAlchemy | 2.1.10 |
| Jinja2 | 3.1.6 |
| python-multipart | 0.0.34 |
| bcrypt | 5.1.0 |
| itsdangerous | 2.2.0 |
| starlette | 1.10.0 (fastapi 설치 시 함께 설치) |
| DB | SQLite (`database.db`, 처음 실행할 때 생성) |

미션이 허용한 패키지(fastapi, uvicorn, sqlalchemy, jinja2, python-multipart, bcrypt, itsdangerous, starlette)만 씁니다. 비밀번호 해싱은 passlib 없이 bcrypt를 직접 썼습니다.

## 실행 방법

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

브라우저에서 http://localhost:8000 을 엽니다. 처음 실행하면 테이블을 만들고 테스트 계정 2개와 샘플 도서 6권을 넣습니다.

세션 서명 키는 환경 변수 `SESSION_SECRET`으로 줄 수 있습니다. 없으면 서버를 켤 때마다 새로 만들기 때문에, 재시작하면 다시 로그인해야 합니다.

```powershell
$env:SESSION_SECRET = "아무도 모르는 긴 문자열"
```

서버를 켰을 때의 출력입니다.

```
INFO:     Started server process [10792]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

## 테스트 계정

계정은 DB에 저장합니다(`app/seed.py`가 처음 실행할 때 넣음). 비밀번호는 bcrypt 해시로만 저장됩니다. 확인용 가짜 계정이라 실제 서비스 비밀번호와 관계없습니다.

| 아이디 | 비밀번호 | 이름 |
|---|---|---|
| librarian | library1234 | 테스트사서 |
| reader | reader1234 | 테스트회원 |

`/signup`에서 새 계정을 만들 수도 있습니다.

## 공개/보호 경로 정책

| 구분 | 경로 | 로그인 없이 접근하면 |
|---|---|---|
| 공개 | `/` | 홈. 로그인 여부에 따라 내용이 다름 |
| 공개 | `/login` (GET, POST) | 로그인 화면 |
| 공개 | `/signup` (GET, POST) | 회원가입 화면 |
| 공개 | `/logout` (POST) | 세션을 비우고 홈으로 |
| 보호 | `/app/books/**` | 303 → `/login?next=원래주소`, "로그인이 필요한 화면입니다" 안내 |
| 보호 | `/app/loans/**` | 위와 같음 |

보호 경로는 라우터 단위로 묶었습니다. `/app` 아래 라우터를 만들 때 `APIRouter(prefix=..., dependencies=[Depends(require_login)])`로 걸어 두어서, 처리 함수 하나하나에 검사를 붙이지 않아도 빠지는 경로가 없습니다. POST 요청이 막히면 POST 주소로 되돌아갈 수 없으므로 `next`를 도서 목록으로 둡니다.

## 주요 기능 경로

| 메서드 | 경로 | 기능 | 결과 |
|---|---|---|---|
| GET | `/` | 홈 (로그인하면 지금 빌린 책 표시) | 200 |
| GET | `/login` | 로그인 폼 (이미 로그인했으면 next로 이동) | 200 |
| POST | `/login` | 로그인 | 성공 303 → next, 실패 401 + 안내 |
| POST | `/logout` | 로그아웃 | 303 → `/` |
| GET | `/signup` | 회원가입 폼 | 200 |
| POST | `/signup` | 회원가입 후 바로 로그인 | 성공 303 → `/app/books`, 실패 422 + 필드별 안내 |
| GET | `/app/books` | 도서 목록, `?q=` 검색, `?availability=available\|loaned` 필터 | 200 |
| GET | `/app/books/new` | 도서 등록 폼 | 200 |
| POST | `/app/books` | 도서 등록 | 303 → 상세, 실패 422 |
| GET | `/app/books/{id}` | 도서 상세 + 이 책의 대여 기록(회원 이름 포함) | 200, 없으면 404 |
| GET | `/app/books/{id}/edit` | 도서 수정 폼 | 200 |
| POST | `/app/books/{id}/edit` | 도서 수정 | 303 → 상세, 실패 422 |
| POST | `/app/books/{id}/delete` | 도서 삭제 (대여 중이면 거부) | 303 → 목록 |
| POST | `/app/books/{id}/borrow` | 대여: 대여중 기록 생성 | 303 → 대여 상세 |
| GET | `/app/loans` | 내 대여 기록, `?status=on_loan\|returned` 필터 | 200 |
| GET | `/app/loans/{id}` | 대여 상세 (내 기록만) | 200, 남의 기록은 404 |
| POST | `/app/loans/{id}/return` | 반납: 대여중 → 반납완료 | 303 → 대여 상세 |

## 도메인 모델과 연관관계

```
members 1 ──< loans >── 1 books
```

| 모델 | 주요 필드 | 관계 |
|---|---|---|
| Member (`members`) | id, username(고유), password_hash, name, created_at | `loans`: 1:N, `Loan.member`와 양방향 |
| Book (`books`) | id, title, author, published_year, memo, created_at, updated_at | `loans`: 1:N, `Loan.book`과 양방향 |
| Loan (`loans`) | id, member_id(FK), book_id(FK), status, loaned_at, due_date, returned_at | `member`, `book`: N:1 |

관계 데이터가 화면에 나오는 곳

- 도서 상세: `book.loans`로 이 책을 누가 언제 빌렸는지 표로 보여 줍니다(회원 이름은 `loan.member.name`).
- 내 대여 기록: `member.loans`로 목록을 만들고, 도서 제목은 `loan.book.title`에서 가져옵니다.
- 도서 목록의 대여 가능/대여중 표시도 `book.loans`의 상태로 계산합니다.

부모를 지울 때 자식 처리 정책(이유는 모델 파일 주석에 적었습니다)

| 관계 | 정책 | 이유 요약 |
|---|---|---|
| Book → Loan | `cascade="all, delete-orphan"`, FK `ON DELETE CASCADE` | 폐기한 책의 대여 기록은 어떤 책인지 보여 줄 수 없어 함께 지운다. 단 대여 중인 책은 서비스에서 삭제를 막는다. |
| Member → Loan | cascade 없음, `passive_deletes="all"`, FK `ON DELETE RESTRICT` | 대여 기록은 장부라 회원과 함께 사라지면 안 된다. 기록이 있는 회원은 DB가 삭제를 막는다(회원 탈퇴 기능은 범위 밖). |

SQLite는 외래 키 검사가 기본으로 꺼져 있어서, `app/database.py`에서 연결할 때마다 `PRAGMA foreign_keys = ON`을 실행합니다.

## 상태 변경: 대여중 → 반납완료

상태를 바꾸는 코드는 `app/services/loan_service.py`의 `LoanService.return_loan` 한 곳에만 있습니다. 라우터는 요청을 받아 서비스를 부르고 결과 화면으로 보내는 일만 합니다.

| 규칙 | 위반하면 |
|---|---|
| 대여중인 책은 다시 빌릴 수 없다 | 도서 상세로 돌아와 "이미 대여 중인 도서입니다." |
| 한 회원은 동시에 3권까지 | "동시에 3권까지만 빌릴 수 있습니다." |
| 대여 기간은 14일 (반납 예정일 = 대여일 + 14) | - |
| 자기 대여 기록만 보고 반납할 수 있다 | 404 "대여 기록을 찾을 수 없습니다." |
| 반납완료 기록은 다시 반납할 수 없다 | "이미 반납된 대여입니다." |
| 대여 중인 책은 삭제할 수 없다 | "대여 중인 도서는 삭제할 수 없습니다." |

연체는 상태 값으로 저장하지 않고, 대여중이면서 반납 예정일이 오늘보다 앞이면 화면에 "연체" 표시를 붙입니다.

## 요청 흐름 (인증 → 도메인 → 화면)

```
브라우저 ── 쿠키(library_session) ──> SessionMiddleware: request.session 복원
  └─ /app/** 라우터
       └─ Depends(require_login)
            └─ Depends(get_current_member): 세션의 member_id로 DB에서 회원 조회
                 없으면 LoginRequiredError ─> 전역 처리기 ─> 303 /login?next=...
       └─ Depends(get_loan_service): DB 세션 → 저장소 → 서비스 조립
       └─ 서비스: 규칙 검사, 상태 변경 (위반하면 BusinessRuleError, NotFoundError)
       └─ 303 리다이렉트 + 세션에 안내 문구(flash) ─> GET 화면에서 Jinja2로 렌더링
```

헤더 UI는 `app/templating.py`의 context processor가 모든 화면에 `current_member`를 넣어 바뀝니다. 로그인 전에는 [회원가입] [로그인], 로그인 후에는 [도서 목록] [내 대여] "OOO님 환영합니다" [로그아웃]이 보입니다.

## 프로젝트 구조

```
app/
  main.py              앱 생성, 세션 미들웨어, 라우터 등록, 전역 예외 처리기
  database.py          엔진, 세션, 외래 키 PRAGMA, get_db
  errors.py            커스텀 예외(LoginRequiredError, NotFoundError, BusinessRuleError, FormError)
  seed.py              테스트 계정과 샘플 도서
  templating.py        Jinja2 설정, 로그인 정보/안내 문구 context processor
  auth/                인증·인가
    passwords.py         bcrypt 해싱과 확인
    session.py           로그인/로그아웃 때 세션에 쓰고 지우는 값, flash
    dependencies.py      get_current_member, require_login
  routers/             요청/응답 처리
    home.py  auth.py  books.py  loans.py  deps.py(서비스 조립)
  services/            비즈니스 로직
    auth_service.py  book_service.py  loan_service.py
  repositories/        데이터 접근(SQLAlchemy 쿼리)
    member_repository.py  book_repository.py  loan_repository.py
  models/              ORM 모델
    member.py  book.py  loan.py
  schemas/             화면에 넘기는 값(Pydantic)
  templates/           Jinja2 템플릿 (base, home, auth/, books/, loans/, error)
checks/
  flow_check.py        실행 중인 서버에 요청을 보내 전체 흐름 확인
  show_db.py           database.db를 sqlite3로 직접 읽어 확인
docs/screenshots/      화면 캡처
```

## 인증 방식 선택 이유 (초안)

> 아래는 초안입니다. 직접 고른 이유를 자기 말로 고쳐 써 주세요.

- 이 서비스는 서버가 HTML을 그려서 보내는 SSR 앱이라, 브라우저가 쿠키를 자동으로 붙여 보내는 세션 방식이 가장 단순합니다. JWT를 쓰면 토큰을 쿠키나 헤더에 담는 방법을 따로 정해야 합니다.
- 로그아웃하면 세션을 비우는 것으로 끝납니다. JWT는 만료 전까지 토큰이 유효해서 로그아웃 처리가 더 복잡합니다.
- 세션 쿠키에는 회원 번호와 이름만 넣고, 서명(itsdangerous)되어 있어 사용자가 내용을 바꾸면 무시됩니다.
- 대신 서명 키가 새면 세션을 위조할 수 있으므로 키는 환경 변수로만 넣습니다.

## 보너스 과제

| 과제 | 상태 | 구현 위치 |
|---|---|---|
| 1. 전역 예외 처리 | 완료 | `app/errors.py`, `app/main.py`의 `@app.exception_handler` 5개. 로그인 필요, 없는 데이터(404), 규칙 위반, 잘못된 형식(400), 없는 주소(404)를 같은 안내 화면(`error.html`)이나 안내 문구로 보여 줍니다. |
| 2. 검색/필터 | 완료 | `BookRepository.list`가 검색어와 대여 상태 조건을 받은 것만 붙여 쿼리를 만듭니다. 대여 상태 필터는 관계를 쓰는 `Book.loans.any(Loan.status == ON_LOAN)`입니다. 내 대여 기록도 상태로 거를 수 있습니다. |
| 3. OAuth2 소셜 로그인 | 안 함 | Google/GitHub OAuth 앱 등록이 필요합니다. |
| 4. 비밀번호 해싱과 회원가입 | 완료 | `app/auth/passwords.py`(bcrypt), `AuthService.signup`. 아이디 중복, 길이, 비밀번호 확인을 검사하고 DB에는 해시만 저장합니다. |
| 5. 외부 배포 | 안 함 | 배포 서비스 계정이 필요합니다. |

## 동작 확인

서버를 켠 뒤 `python checks/flow_check.py`를 실행했습니다. 표준 라이브러리 `urllib`과 `http.cookiejar`로 회원마다 쿠키를 따로 들고 요청을 보내며, 리다이렉트는 따라가지 않고 상태 코드와 이동 주소를 직접 봅니다. 아래는 DB를 새로 만든 상태에서 실행한 출력입니다.

```
# 1. 로그인 전
[PASS] 홈은 공개, [로그인] 버튼이 보이고 환영 문구는 없음 (200)
[PASS] GET /app/books -> 로그인 화면으로 (303 Location: /login?next=/app/books)
[PASS] GET /app/books/1 -> 로그인 화면으로 (303 Location: /login?next=/app/books/1)
[PASS] GET /app/loans -> 로그인 화면으로 (303 Location: /login?next=/app/loans)
[PASS] GET /app/books/new -> 로그인 화면으로 (303 Location: /login?next=/app/books/new)
[PASS] POST 대여도 막힘 -> 로그인 화면으로 (303 Location: /login?next=/app/books)
[PASS] 로그인 화면에 '로그인이 필요한 화면' 안내 (200)
# 2. 로그인
[PASS] 틀린 비밀번호 -> 401, 실패 안내, 세션 없음 (401)
[PASS] 다른 사이트 next는 무시하고 도서 목록으로 (303 Location: /app/books)
[PASS] 로그인 후 '테스트사서님 환영합니다', [로그아웃], 성공 안내 (200)
# 3. 대여 (대여 가능 -> 대여중)
[PASS] 상세: 대여 가능, [대여하기] 버튼
[PASS] POST 대여 -> 303 -> 대여 상세 (303 Location: /app/loans/1)
[PASS] 대여 상세: 상태 '대여중', [반납하기], 반납 예정일 안내
[PASS] 같은 책 다시 대여 -> 거부, 도서 상세로 돌아와 안내 (Location: /app/books/1)
[PASS] 도서 상세에 대여 기록(관계 데이터): 회원 이름과 상태
[PASS] 필터 '대여중'에 이 책만
[PASS] 대여 중인 책 삭제 -> 거부 (Location: /app/books/1)
# 4. 다른 회원
[PASS] 다른 회원의 대여 기록 -> 404 안내 (404)
[PASS] 다른 회원이 반납 시도 -> 404, 상태 그대로 (404)
[PASS] reader의 대여 기록은 비어 있음
# 5. 반납 (대여중 -> 반납완료)
[PASS] POST 반납 -> 303 -> 대여 상세 (303 Location: /app/loans/1)
[PASS] 상태 '반납완료', 반납일시 기록, [반납하기] 사라짐, 변경 안내
[PASS] 한 번 더 반납 -> 거부
[PASS] 내 대여 기록 필터 '반납완료'에 표시
# 6. 동시 대여 3권 제한
[PASS] 4권째 대여 -> 거부 (Location: /app/books/5)
[PASS] 홈에 지금 빌린 책 3권 표시
# 7. 도서 CRUD와 삭제 정책
[PASS] 도서 등록 -> 303 -> 상세 (303 Location: /app/books/7)
[PASS] 반납된 기록만 있는 도서 삭제 -> 303 -> 목록 (303 Location: /app/books)
[PASS] 도서와 함께 대여 기록도 삭제됨(cascade) (404)
# 8. 회원가입
[PASS] 잘못된 가입 입력 -> 422, 필드별 안내 (422)
[PASS] 가입 -> 303 -> 도서 목록, 바로 로그인됨 (303 Location: /app/books)
[PASS] 가입 환영 안내와 환영 문구
[PASS] 같은 아이디로 다시 가입 -> 거부 (422)
# 9. 로그아웃과 공통 오류 화면
[PASS] 로그아웃 -> 303 -> 홈 (303 Location: /)
[PASS] 홈에 로그아웃 안내와 [로그인] 버튼
[PASS] 로그아웃 뒤 보호 경로 -> 로그인 화면으로 (303 Location: /login?next=/app/loans)
[PASS] 없는 주소 -> 공통 안내 화면 404 (404)
[PASS] 잘못된 번호 형식 -> 공통 안내 화면 400 (400)
[PASS] 없는 도서 -> 공통 안내 화면 404 (404)
39/39 passed
```

확인 뒤 `python checks/show_db.py`로 DB를 직접 읽은 결과입니다. 비밀번호는 bcrypt 해시(`$2b$12$...`)로만 있고, 대여 기록은 모두 반납완료 상태로 남았습니다. 외래 키 삭제 정책도 모델에 적은 대로 만들어졌습니다.

```
DB 파일: database.db
- books: 6행
- loans: 4행
- members: 3행

[members] id, username, name, password_hash(앞 12자)
(1, 'librarian', '테스트사서', '$2b$12$WjGSZ...')
(2, 'reader', '테스트회원', '$2b$12$cjlpd...')
(3, 'check_1796895698', '확인회원', '$2b$12$.Pb3v...')

[loans] id, 회원, 도서, status, due_date, returned_at
(1, '테스트사서', '바람이 머무는 골목', 'RETURNED', '2026-12-24', '2026-12-10 18:41:37.745838')
(2, '테스트사서', '새벽 세 시의 시', 'RETURNED', '2026-12-24', '2026-12-10 18:41:38.049841')
(3, '테스트사서', '조선의 장터 이야기', 'RETURNED', '2026-12-24', '2026-12-10 18:41:38.084979')
(4, '테스트사서', '별을 세는 물리학', 'RETURNED', '2026-12-24', '2026-12-10 18:41:38.127019')

[외래 키 정의]
loans.book_id -> books.id ON DELETE CASCADE
loans.member_id -> members.id ON DELETE RESTRICT
```

## 화면

로그인 전 홈: [회원가입] [로그인]만 보이고, 도서 기능은 로그인해야 쓸 수 있다고 안내합니다.

![로그인 전 홈](docs/screenshots/home-logged-out.jpg)

로그인하지 않고 `/app/loans`에 들어가면 로그인 화면으로 이동하고 안내가 뜹니다.

![보호 경로 접근](docs/screenshots/login-required.jpg)

비밀번호가 틀리면 401과 함께 실패 안내가 보입니다.

![로그인 실패](docs/screenshots/login-failed.jpg)

로그인 후 도서 목록: 헤더에 "테스트사서님 환영합니다"와 [로그아웃], 목록에 대여 상태와 필터가 보입니다.

![도서 목록](docs/screenshots/books-list.jpg)

[대여하기]를 누른 뒤의 대여 상세: 상태 **대여중**, 반납 예정일, [반납하기] 버튼.

![대여중](docs/screenshots/loan-on-loan.jpg)

[반납하기]를 누른 뒤: 상태가 **반납완료**로 바뀌고 반납일시가 기록되며 [반납하기] 버튼이 사라집니다.

![반납완료](docs/screenshots/loan-returned.jpg)

도서 상세: 도서 정보 아래에 이 책의 대여 기록(관계 데이터)이 회원 이름과 함께 나옵니다.

![도서 상세](docs/screenshots/book-detail.jpg)
