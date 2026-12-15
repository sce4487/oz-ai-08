# 기본 개념(1)

## 1. 전체 요청 및 데이터 처리 흐름도 (실행 시점)
손님(클라이언트)이 요청을 보냈을 때, 각 폴더가 어떤 순서로 바통을 터치하며 데이터를 처리하는지 나타낸 그림

```
[ 클라이언트 (웹/앱) ]
         │  ▲
         │  │  ① 요청 (Request: JSON) / ⑦ 응답 (Response: JSON)
         ▼  │
┌──────────────────────────────────────────────────────────────────────┐
│  FastAPI 서버 (진입점: app/main.py)                                  │
│                                                                      │
│   ┌───────────────────────┐       ┌───────────────────────────────┐  │
│   │ 1. 안내 데스크        │──────▶│ 검증기 (app/schemas/)         │  │
│   │    (app/apis/)        │◀──────│ - 입력값 규격/타입 검사       │  │
│   └───────────┬───────────┘       └───────────────────────────────┘  │
│               │ ② 검증된 데이터 전달                                 │
│               ▼                                                      │
│   ┌───────────────────────┐       ┌───────────────────────────────┐  │
│   │ 2. 핵심 실무자        │◀ ─ ─ ─│ 환경 설정 (app/core/config.py)│  │
│   │    (app/services/)    │       │ - 비밀키, DB 주소 등 로드     │  │
│   └───────────┬───────────┘       └───────────────────────────────┘  │
│               │ ③ 비즈니스 로직 처리 후 저장/조회 지시               │
│               ▼                                                      │
│   ┌───────────────────────┐       ┌───────────────────────────────┐  │
│   │ 3. 창고 관리자        │──────▶│ 테이블 설계도 (app/models/)   │  │
│   │    (app/repositories/)│◀──────│ - SQLAlchemy 테이블 규격      │  │
│   └───────────┬───────────┘       └───────────────────────────────┘  │
└───────────────┼──────────────────────────────────────────────────────┘
                │ ④ DB 세션 연결 (app/core/db/databases.py)
                ▼
      ┌───────────────────┐
      │   데이터베이스    │  ⑤ 실제 데이터 저장 (INSERT) / 조회 (SELECT)
      │  (MySQL/Postgres) │  ⑥ 처리 결과 반환 (역순으로 전달)
      └───────────────────┘
```
## 2. 개발 환경 및 DB 테이블 구축 흐름도 (준비 시점)
서버를 실행하기 전에 개발자들이 환경을 맞추고, DB에 테이블을 생성하는 과정
```
[ 1. 개발 환경 통일 ]
  pyproject.toml (필요한 도구 목록) ──(uv 설치)──▶ uv.lock (팀원 전체 버전 고정)

[ 2. DB 테이블 생성 (마이그레이션) ]
  app/models/*.py (파이썬 클래스로 테이블 설계)
         │
         ▼  (alembic revision --autogenerate)
  Alembic 마이그레이션 파일 생성 (변경 내역 기록)
         │
         ▼  (alembic upgrade head)
  실제 데이터베이스(DB)에 테이블 자동 생성 및 업데이트 완료!
```

**외부 통신 (apis + schemas)**: 손님을 맞이하고 주문서 양식을 검사하는 프론트 데스크
**내부 처리 (services + core)**: 설정값을 참고해 실제 업무 규칙을 수행하는 실무 팀
**데이터 저장 (repositories + models + databases.py)**: 설계도대로 창고(DB)에 물건을 넣고 빼는 물류 팀
**사전 준비 (pyproject.toml + uv.lock + Alembic)**: 작업 환경을 세팅하고 창고 선반(테이블)을 미리 짜두는 기반 공사

---
# 기본 개념(2)

## 1. 웹 통신의 기본: 요청(Request)과 응답(Response)
✅개념: 웹 서비스는 데이터를 달라고 요청하는 클라이언트(브라우저/앱)와 데이터를 처리해 돌려주는 서버(FastAPI)의 대화로 이루어짐

✅연결되는 항목: app/apis/, app/main.py
이해 포인트: 
- 클라이언트가 특정 주소(URL)로 데이터를 보내는 것이 **요청**
- 서버가 그 결과를 돌려주는 것이 **응답** 
- **FastAPI**는 이 요청을 받아 응답을 만들어내는 백엔드 서버 프레임워크

## 2. 데이터 교환 언어: JSON과 데이터 검증(Validation)
✅개념: 
- JSON: 클라이언트와 서버가 데이터를 주고받을 때 사용하는 표준 텍스트 형식
  - 파이썬의 딕셔너리({"email": "test@test.com"})와 똑같이 생김

✅연결되는 항목: app/schemas/ (Pydantic)

✅이해 포인트: 
- **Pydantic**: 사용자가 나이를 숫자가 아닌 글자로 보내거나 필수 항목을 빼먹고 보내는 것을 방지하기 위해 입구에서 **데이터가 올바른 형식인지 자동으로 검사**해 주는 문지기
- **schemas**: 이 **검사 기준**을 적어두는 곳

## 3. 계층화 아키텍처
✅개념: 하나의 파일에 모든 코드를 다 적으면 나중에 수정이 불가능해지므로 역할별로 코드를 쪼개어 관리하는 설계 방식

✅연결되는 항목: apis ➔ services ➔ repositories

✅이해 포인트:
- 안내 데스크 (apis): 요청을 받고 응답을 내보내는 입출구 역할만 함
- 실무 담당자 (services): 실제 규칙과 계산(비밀번호 암호화, 중복 체크 등) 처리
- 자료실 담당자 (repositories): 창고(DB)에 가서 데이터를 꺼내오거나 넣는 단순 작업만 수행

## 4. 데이터베이스(DB)와 세션(Session)
✅개념: 
- 데이터베이스(DB): 서버를 껐다 켜도 회원 정보나 게시글이 사라지지 않도록 영구적으로 저장하는 창고 
- 세션(Session): 서버가 DB와 대화를 나누기 위해 잠시 연결해 둔 '통신 통로(전화선)'

✅연결되는 항목: app/core/db/databases.py

✅이해 포인트: 요청이 들어올 때마다 전화선(세션)을 연결해 DB 작업을 처리하고, 작업이 끝나면 반드시 전화를 끊어(db.close()) 서버 자원이 낭비되지 않게 관리해야 함

## 5. ORM (Object-Relational Mapping)
✅개념: 
- 원래 데이터베이스와 대화하려면 SQL이라는 전용 언어를 써야 함.
- ORM은 파이썬 코드(클래스/객체)를 작성하면 알아서 SQL 언어로 번역해 주는 통역사 도구

✅연결되는 항목: SQLAlchemy, app/models/

✅이해 포인트: 파이썬 개발자가 복잡한 SQL 쿼리를 직접 쓰지 않고, 익숙한 파이썬 클래스(class User:) 형태로 DB 테이블을 다루기 위해 SQLAlchemy라는 ORM 라이브러리를 사용함

## 6. 마이그레이션 (Migration)
✅개념: 파이썬 코드(app/models/)로 테이블 설계도를 작성하거나 수정했을 때, 이 변경 사항을 실제 데이터베이스에 반영해 주는 작업(DB 버전 관리)

✅연결되는 항목: Alembic

✅이해 포인트: 코드상에서 User 클래스에 phone_number라는 줄을 하나 추가했다고 해서 실제 DB 테이블에 칸이 저절로 생기지 않음. 이때 Alembic을 실행하면 코드와 DB의 차이를 감지해 실제 DB 테이블 구조를 안전하게 업데이트해 줌

## 7. 환경 변수 (Environment Variables)
✅개념: DB 비밀번호, API 비밀키처럼 외부에 절대 노출되면 안 되는 민감한 설정값을 코드 안에 직접 적지 않고, 별도의 숨김 파일(.env)에 분리해 관리하는 방식

✅연결되는 항목: app/core/config.py

✅이해 포인트: 코드를 깃허브(GitHub)에 올릴 때 비밀번호가 함께 올라가는 사고를 막기 위해, 설정값은 .env에 숨기고 config.py가 이를 안전하게 불러와 프로젝트 전체에 전달함

## 8. 의존성 및 패키지 관리 (Dependency Management)
✅개념: 
- 의존성(패키지): 파이썬 기본 기능 외에 우리가 추가로 설치해 쓰는 외부 도구들(FastAPI, SQLAlchemy 등)

✅연결되는 항목: pyproject.toml, uv.lock

✅이해 포인트: 내 컴퓨터에서는 코드가 잘 돌아가는데 동료 컴퓨터에서는 라이브러리 버전이 달라 에러가 나는 것을 막기 위해, 필요한 도구 목록(pyproject.toml)과 정확한 버전 기록(uv.lock)을 파일로 남겨 팀원 모두가 똑같은 개발 환경을 세팅할 수 있게 함

💡 입문자를 위한 학습 순서 추천
- **큰 그림 먼저 보기**: 1번(요청/응답) ➔ 3번(계층 분리) 개념을 통해 데이터가 위에서 아래로 흐르는 구조를 먼저 익힙니다.
- **환경 세팅 이해하기**: 7번(환경 변수)과 8번(패키지 관리)을 통해 프로젝트의 뼈대가 어떻게 실행되는지 확인합니다.
- **데이터 다루기**: 2번(Pydantic)으로 입력값을 검증하고, 4~6번(DB, ORM, Alembic)을 통해 실제 데이터가 저장되는 과정을 실습해 보시면 전체 퍼즐이 맞춰집니다.

---

# fastAPI 부품
| 구분 | 도구 이름 | 정체 | 연결되는 폴더/파일 | 프로젝트 내 핵심 역할 |
| :--- | :--- | :--- | :--- | :--- |
| **1. 웹 통신 엔진** | **Starlette** (스탈렛) | 웹 프레임워크 (FastAPI 내장) | `app/main.py`<br>`app/apis/` | FastAPI의 심장 중 하나입니다. URL 라우팅, HTTP 요청/응답 처리 등 실제 웹 통신의 뼈대를 담당합니다. |
| **2. 데이터 검증기** | **Pydantic** (파이단틱) | 데이터 검증 라이브러리 (내장) | `app/schemas/` | 입구에서 들어오는 JSON 데이터 형식을 검사하고, 나가는 응답 데이터를 규격에 맞게 필터링합니다. |
| **3. 설정 관리자** | **pydantic-settings** | 환경변수 관리 라이브러리 | `app/core/config.py`<br>`.env` | 숨김 파일(`.env`)에 적힌 DB 비밀번호나 비밀키를 안전하게 불러오고 타입을 검증합니다. |
| **4. 실행 서버** | **Uvicorn** (유비콘) | ASGI 웹 서버 | 터미널 실행 명령어 | 작성한 FastAPI 파이썬 코드를 실제 네트워크 상에 띄워 외부 손님이 접속할 수 있게 엔진을 돌려줍니다. |
| **5. DB 통역사** | **SQLAlchemy** | ORM 라이브러리 | `app/models/`<br>`app/repositories/`<br>`databases.py` | 파이썬 클래스 코드를 SQL 언어로 번역해 데이터베이스와 대화하고 세션을 관리하게 해줍니다. |
| **6. DB 연결 드라이버** | **PyMySQL / asyncpg / psycopg2** 등 | DB 전용 드라이버 | `databases.py` (`DATABASE_URL`) | SQLAlchemy가 번역한 SQL을 실제 특정 DB(MySQL, PostgreSQL 등)에 물리적으로 전달해 주는 통신 케이블입니다. *(SQLite는 파이썬에 기본 내장)* |
| **7. DB 버전 관리** | **Alembic** | 마이그레이션 도구 | `alembic/` 폴더 | `app/models/`의 테이블 설계 변경 사항을 추적해 실제 DB에 테이블을 생성/수정해 줍니다. |
| **8. 패키지 관리자** | **uv** | 패키지 및 의존성 관리 도구 | `pyproject.toml`<br>`uv.lock` | 프로젝트에 필요한 위 모든 도구들을 설치하고, 팀원 전체가 100% 동일한 버전 환경을 쓰도록 고정합니다. |
---
# 분담한 내용
```
1. 각 디렉터리는 어떤 역할을 수행하며, 작성해야 할 파일의 내용
app/schemas/
app/services/
app/apis/
3. 데이터 베이스 연결 설정
app/core/db/databases.py
```

💡 디렉터리 = 폴더
- 일상적인 표현: 폴더 (Folder)
- 개발자 / 터미널 용어: 디렉터리 (Directory)
- 컴퓨터에 수많은 파일이 흩어져 있을 때, 책의 목차(Directory)처럼 파일들의 위치와 경로를 체계적으로 분류해 놓은 공간

📂 예시로 보는 디렉터리 구조
app/: app이라는 이름의 큰 디렉터리(폴더)
app/schemas/: app 디렉터리 안에 들어 있는 schemas라는 하위 디렉터리(폴더)
app/schemas/user.py: schemas 디렉터리 안에 들어 있는 user.py라는 실제 파이썬 코드 파일

📂 실제 폴더와 .py 파일 구조 예시
예를 들어 서비스에 회원(user) 기능과 게시글(post) 기능이 있다면, 실제 컴퓨터 폴더 안에는 아래처럼 .py 파일들이 들어감
```
app/
├── models/                  # [DB 테이블 설계도]를 적은 .py 파일들
│   ├── user.py              # 회원 테이블 구조 (id, email, password...)
│   └── post.py              # 게시글 테이블 구조 (id, title, content...)
│
├── schemas/                 # [데이터 검사 규칙]을 적은 .py 파일들
│   ├── user.py              # 회원가입 입력값 검사, 응답 필터 규칙
│   └── post.py              # 게시글 작성 입력값 검사, 응답 필터 규칙
│
├── repositories/            # [DB 저장/조회 코드]를 적은 .py 파일들
│   ├── user_repo.py         # DB에 회원 저장/찾기 함수
│   └── post_repo.py         # DB에 게시글 저장/찾기 함수
│
├── services/                # [핵심 비즈니스 로직]을 적은 .py 파일들
│   ├── user_service.py      # 중복 이메일 체크, 비밀번호 암호화 함수
│   └── post_service.py      # 작성자 권한 확인, 조회수 증가 처리 함수
│
└── apis/                    # [URL 주소 연결(API)]을 적은 .py 파일들
    ├── user_api.py          # POST /users, GET /users/{id} 주소 연결
    └── post_api.py          # POST /posts, GET /posts 주소 연결
```
이렇게 해두면 나중에 "회원가입할 때 이메일 검사 규칙을 고쳐야지!" 할 때, 수많은 코드 중에서 딱 app/schemas/user.py 파일 하나만 찾아서 열면 되니까 관리가 엄청나게 편해집니다!


## 밀키트(Meal Kit)로 이해하는 프레임워크 vs 라이브러리
1. 라이브러리 (식재료 / 조리 도구):
- 내가 직접 요리를 주도하면서, 필요할 때만 꺼내 쓰는 도구
- (예: 양파를 썰 때 칼을 쓰고, 데이터를 검사할 때 Pydantic을 불러와 씀)
2. 웹 프레임워크 (밀키트 / 레시피와 냄비가 세팅된 주방):
- 전체적인 틀과 흐름을 프레임워크가 쥐고 있습니다. 
- 정해진 폴더 구조(apis/, schemas/ 등)와 규칙에 맞춰 우리가 준비한 재료(코드)를 넣기만 하면, 프레임워크가 알아서 순서대로 조리해 웹 서버를 완성해 줌

## 프레임워크와 디렉토리
- 프레임워크(FastAPI): 웹 서버를 돌리기 위해 내 컴퓨터에 다운로드해 설치한 핵심 엔진 프로그램입니다.
  - 프레임워크 (FastAPI): 내 컴퓨터에 설치해 둔 '엑셀 프로그램' 그 자체
- 디렉터리 구조: FastAPI를 효율적으로 쓰기 위해 개발자들이 약속한 '정리 정돈 규칙(아키텍처 패턴)
  - 디렉터리 구조 (apis, services, models 등): 엑셀 파일을 깔끔하게 관리하려고 '연간 예산 시트', '가계부 시트', '제태크 시트'로 탭을 나누어 정리해 놓은 양식(서식)

---

📂 app/schemas/- 데이터 입출력 규격서 및 문지기
1️⃣ 역할
- 외부(클라이언트)와 서버가 JSON 형태로 데이터를 주고받을 때 데이터의 모양(규격)을 정의
- **들어올 때 (Request)**: 손님이 보낸 데이터의 타입과 조건이 맞는지 입구에서 자동 검사 (틀리면 서버 내부로 들이지 않고 즉시 에러 반환)
- **나갈 때 (Response)**: DB에서 꺼낸 데이터 중 비밀번호 같은 민감한 정보는 걸러내고, 화면(UI)에 필요한 안전한 정보만 포장해서 보냄

2️⃣ 사용하는 핵심 도구
- Pydantic (파이단틱): FastAPI에 기본 내장된 데이터 검증 라이브러리
- 이 폴더의 모든 파일은 Pydantic의 BaseModel 클래스를 상속받아 작성

- 클래스 (Class): 붕어빵을 찍어내는 '틀' (예: 이름과 나이라는 칸이 있는 설계도)
- 인스턴스/객체 (Object): 그 틀로 찍어낸 실제 '붕어빵' (예: 이름="김철수", 나이=25인 실제 데이터)

- BaseModel (부모 클래스): Pydantic 라이브러리가 미리 만들어 둔 '데이터 검사 기능이 내장된 만능 설계도'입니다. (들어온 데이터가 숫자인지 문자인지 자동으로 검사하는 기능이 이미 들어있습니다.)
- 상속 (Inheritance): 내가 새로 만드는 설계도에 BaseModel의 기능을 그대로 물려받는 것입니다. 코드로는 괄호 안에 넣어서 표현합니다.
```
from pydantic import BaseModel, EmailStr, Field

# 1. 회원가입 요청 시 받을 데이터 규격 (들어올 때 검사)
class UserCreate(BaseModel):
    email: EmailStr                                      # 이메일 형식이 아니면 자동 차단
    password: str = Field(..., min_length=8)             # 최소 8글자 이상 필수
    name: str = Field(..., min_length=2, max_length=20)  # 2~20글자 사이 필수

# 2. 회원정보 응답 시 보낼 데이터 규격 (나갈 때 필터링)
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    name: str
    # 주의: 보안상 password 필드는 여기에 적지 않아 자동으로 제외됨

    class Config:
        from_attributes = True  # DB 모델(SQLAlchemy) 데이터를 이 스키마로 자동 변환 허용
```

3️⃣ 폴더 안에 작성해야 할 파일 및 코드 내용
- 파일 구성: 기능(도메인)별로 .py 파일을 나누어 생성합니다. (예: user.py, post.py)

- 파일 내부 구성 (목적별 클래스 분리):
  - 요청용 스키마 (Create, Update): 클라이언트가 데이터를 생성하거나 수정할 때 보내야 할 항목과 세부 제약조건(글자 수, 이메일 형식 등)을 정의합니다.
  - 응답용 스키마 (Response): 서버가 처리를 마친 후 클라이언트에게 돌려줄 항목만 추려서 정의합니다. (DB 객체를 자동 변환하기 위해 from_attributes = True 옵션을 포함합니다.)

💡 한 줄 요약

app/schemas/는 FastAPI의 Pydantic 도구를 사용해, "클라이언트가 서버로 보낼 데이터의 입력 규칙(Create/Update)"과 "서버가 클라이언트에게 돌려줄 출력 양식(Response)"을 정의하는 데이터 검문소 역할

---

📂 app/services/ - 비즈니스 로직 처리자 (실무 담당자)
1️⃣ 역할
- 우리 서비스만의 업무 규칙, 조건 판단, 데이터 가공을 실제로 수행하는 두뇌
- 예: "이미 가입된 이메일인가?", "비밀번호를 어떻게 암호화할 것인가?", "글 수정 권한이 있는 본인인가?" 등을 판단
- 직접 DB 쿼리를 짜지 않고, 검증과 가공을 마친 뒤 repositories/에 DB 저장/조회를 지시

2️⃣ 사용하는 핵심 도구
- 순수 파이썬 로직 + FastAPI 예외 처리(HTTPException): 비즈니스 규칙에 어긋날 때(예: 중복 가입) 에러 상황을 발생시키고, repositories/의 함수를 호출해 데이터를 주고 받음

3️⃣ 폴더 안에 작성해야 할 파일 및 코드 내용
- 파일 구성: 도메인별로 .py 파일을 나누어 작성합니다. (예: user_service.py, post_service.py)

- 파일 내부 구성:
  - DB 세션(db)과 검증된 스키마(UserCreate)를 매개변수로 받는 함수(또는 클래스) 작성
  - 중복 체크, 권한 확인 등 비즈니스 규칙 검증
  - 비밀번호 암호화, 데이터 계산 등 데이터 가공 후 repository 호출

```
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.schemas.user import UserCreate
from app.repositories import user_repo

def register_user(db: Session, user_in: UserCreate):
    # 1. 비즈니스 규칙 검사: 이메일 중복 여부 확인
    if user_repo.get_by_email(db, email=user_in.email):
        raise HTTPException(status_code=400, detail="이미 가입된 이메일입니다.")
    
    # 2. 데이터 가공: 비밀번호 암호화 (실제로는 bcrypt 등 암호화 함수 사용)
    hashed_password = f"encrypted_{user_in.password}"
    
    # 3. Repository에 실제 DB 저장 위임 후 결과 반환
    return user_repo.create_user(
        db=db, 
        email=user_in.email, 
        hashed_password=hashed_password, 
        name=user_in.name
    )
```
💡 한 줄 요약

app/services/는 중복 확인, 암호화, 권한 체크 같은 우리 서비스의 핵심 규칙(비즈니스 로직)을 처리한 뒤, 창고 담당자인 repositories/에 데이터 저장을 넘기는 실질적인 일꾼입니다.

---

📂 app/apis/ - API 엔드포인트 및 라우터 (안내 데스크)
1️⃣ 역할
- 외부 클라이언트가 접속할 URL 주소(/users)와 HTTP 메서드(GET, POST 등)를 연결하는 출입구
- 이곳에는 복잡한 계산이나 DB 코드를 적지 않고, **"요청 수신 ➔ schemas 검증 ➔ services 호출 ➔ 응답 반환"**의 흐름만 간결하게 연결함

2️⃣ 사용하는 핵심 도구
- FastAPI의 APIRouter & Depends: URL 경로를 묶어 관리하는 APIRouter와, DB 세션 등을 자동으로 연결해 주는 의존성 주입 도구 Depends를 사용함

3️⃣ 폴더 안에 작성해야 할 파일 및 코드 내용
- 파일 구성: 도메인별로 라우터 파일을 나누어 작성합니다. (예: user_api.py, post_api.py)

- 파일 내부 구성:
  - router = APIRouter(...)로 공통 URL 접두사(prefix)와 문서 태그(tags) 설정
  - @router.post(...), @router.get(...) 데코레이터로 세부 경로 및 응답 스키마(response_model) 지정
  - 요청 데이터와 Depends(get_db)를 받아 services/ 함수로 전달

```
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.db.databases import get_db
from app.schemas.user import UserCreate, UserResponse
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])

@router.post("/", response_model=UserResponse, status_code=201)
def create_user(
    user_in: UserCreate,              # 1. schemas로 요청 데이터 자동 검증
    db: Session = Depends(get_db)     # 2. DB 세션(통신 통로) 자동 연결
):
    # 3. services에 업무 위임 후, 결과를 UserResponse 규격에 맞춰 반환
    return user_service.register_user(db=db, user_in=user_in)
```

💡 한 줄 요약

app/apis/는 클라이언트의 요청을 가장 먼저 맞이하는 접수 창구로, 입력값을 schemas/로 검사한 뒤 services/에 작업을 넘기고 최종 결과물을 응답으로 돌려줍니다.

🔍 app/apis/ 내부의 실제 동작 순서

작성해 둔 app/apis/user_api.py 코드를 기준으로 보면, apis가 중간 다리(컨트롤러) 역할을 하며 바통을 주고받습니다.

apis/가 손님의 요청 수신 (POST /users)

apis/가 schemas/에게 입력값 검사 지시 ➔ 다시 apis/로 통과된 데이터 전달

apis/가 services/에게 실제 업무 처리 지시 ➔ 처리 완료 후 다시 apis/로 결과 전달

apis/가 결과물을 schemas/로 한 번 더 포장해서 손님에게 응답 반환


---

⚙️ 데이터베이스 연결 설정 (app/core/db/databases.py) - 서버와 데이터베이스(DB) 간의 통신 인프라 구축

1️⃣ 역할 
- FastAPI 서버가 실제 데이터베이스(MySQL, PostgreSQL, SQLite 등)와 데이터를 주고받을 수 있도록 연결 통로를 개통하고 안전하게 관리하는 핵심 설정 파일입니다.

2️⃣ 사용하는 핵심 도구
- SQLAlchemy: 파이썬에서 데이터베이스 연결과 ORM 기능을 총괄하는 라이브러리입니다.

3️⃣ 파일 안에 작성해야 할 4가지 핵심 구성 요소
- Engine (물리적 연결 통로): config.py의 DB 접속 주소를 받아 실제 DB와 통신할 연결 엔진과 커넥션 풀(Connection Pool)을 생성합니다.

- SessionLocal (작업 공간 생성기): API 요청이 들어올 때마다 독립적으로 DB 작업을 수행할 세션(Session)을 찍어내는 공장을 만듭니다. (autocommit=False로 실수 방지)

- Base (모델 상속용 기본 뼈대): app/models/에서 테이블 클래스를 만들 때 상속받을 부모 클래스(declarative_base())를 정의합니다.

- get_db (세션 대여 및 반납 관리자): 요청 시 DB 세션을 열어주고(yield), 작업이 끝나면 성공·실패 여부와 무관하게 무조건 세션을 닫아(close()) 서버 자원을 보호합니다.

```
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings  # .env에서 불러온 DB 주소 설정

# 1. DB 연결 엔진 생성
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True  # 쿼리 실행 전 DB 연결 상태가 유효한지 자동 체크
)

# 2. 독립적인 DB 작업 세션을 만들어주는 공장
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. app/models/의 테이블 클래스들이 상속받을 부모 클래스
Base = declarative_base()

# 4. API 요청마다 DB 세션을 빌려주고 작업 후 반드시 닫아주는 의존성 함수
def get_db():
    db = SessionLocal()
    try:
        yield db      # API 처리 동안 DB 세션 제공
    finally:
        db.close()    # 응답 완료 또는 에러 발생 시 세션 안전 종료
```

💡 한 줄 요약

databases.py는 서버와 DB 사이에 안전한 통신선(세션)을 개통해 주는 인프라 파일로, API 요청이 들어올 때마다 연결을 빌려주고 작업이 끝나면 확실하게 끊어주는 역할을 담당합니다.

