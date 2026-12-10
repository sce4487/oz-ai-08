# FastAPI 기반 AI 웹 백엔드 개발 및 프론트엔드 연동 정리

> **학습 범위:** 개발 환경 구축과 Git 협업, 요구사항 분석 및 API 명세 설계부터 FastAPI 계층형 아키텍처, 비동기 ORM과 마이그레이션, JWT 인증·보안, REST API 설계, PyTorch AI 모델 서빙, 프론트엔드 연동까지의 핵심 개념과 원리 정리

---

## 전체 학습 흐름 (기반 구축 → 설계 → 구현 → 연동)

웹 백엔드와 AI 추론 기능을 하나의 서비스로 연결하기 위해 학습하고 익혀야 하는 핵심 영역을 단계별로 정리함.

| 순서 | 학습 단계 | 핵심 개념 및 키워드 |
| :--- | :--- | :--- |
| **1단계** | **개발 환경 통일과 환경변수 분리** | `uv`, `pyproject.toml`, `uv.lock`, `.env`, `pydantic-settings` |
| **2단계** | **Git · GitHub 브랜치 및 병합 전략** | `main` · `dev` · `feat/*`, Pull Request, Merge 전략 3종, 충돌 해결 |
| **3단계** | **요구사항 정의서 분석과 API 명세서 설계** | 기능(`REQ-*`)·비기능(`NFR-*`) 요구사항, API 계약서, 요구사항 추적 |
| **4단계** | **FastAPI 동작 원리와 계층화 아키텍처** | ASGI/Uvicorn, `Depends`, `apis` → `schemas` → `services` → `repositories` → `models` |
| **5단계** | **비동기 DB(ORM)와 스키마 버전 관리** | `SQLAlchemy 2.0`, `AsyncSession`, 트랜잭션, `selectinload`, `Alembic` |
| **6단계** | **인증·인가(JWT)와 보안 방어 원리** | `Argon2` 해싱, Access/Refresh 이중 토큰, `HttpOnly` 쿠키, 토큰 무효화 |
| **7단계** | **REST API 검증 규칙과 파일·트랜잭션 처리** | `Pydantic v2`, HTTP 상태 코드·멱등성, `multipart/form-data`, 고아 파일 방지 |
| **8단계** | **AI 모델(PyTorch) 서빙과 프론트엔드 연동** | `lifespan` 로딩, `weights_only=True`, `run_in_threadpool`, 스키마 일치, 캐싱 |

---

## 1단계. 개발 환경 통일과 환경변수 분리

### 1.1. 의존성 관리: `requirements.txt` vs `uv`와 `uv.lock`
* **`requirements.txt`의 한계:** 설치할 패키지 이름만 나열한 단순 텍스트 파일이라 하위 패키지(간접 의존성) 버전까지 고정되지 않음. 설치 시점이나 OS에 따라 서로 다른 버전이 설치되어 *"내 컴퓨터에서는 동작하지만 동료 컴퓨터에서는 오류가 나는"* 환경 불일치 문제가 발생함.
* **`uv` + `pyproject.toml` + `uv.lock` 구조:**
  * **`pyproject.toml`:** 프로젝트 메타데이터, 요구 Python 버전(`>=3.12`), 직접 설치해야 하는 핵심 패키지 목록(`fastapi`, `sqlalchemy`, `torch` 등)을 정의하는 표준 명세 파일임.
  * **`uv.lock`:** `uv`가 모든 직접·간접 의존성 트리를 계산해 **실제 설치될 정확한 버전과 해시값을 고정 기록한 잠금 파일**임.
  * **재현성 확보:** `pyproject.toml`과 `uv.lock`을 Git으로 함께 관리하면, 팀원 누구나 `uv sync` 한 줄로 100% 동일한 가상환경(`.venv`)을 초고속으로 구성할 수 있음.

```bash
uv sync                          # pyproject.toml과 uv.lock 기준으로 가상환경 패키지 동기화
uv add <패키지명>                 # 패키지 설치와 동시에 pyproject.toml 및 uv.lock 자동 갱신
uv run alembic upgrade head      # 가상환경 활성화 없이 최신 DB 스키마 반영
uv run fastapi run app/main.py   # 프로덕션 모드로 FastAPI 서버 실행
```

### 1.2. 민감 정보와 설정 분리 (`.env` + `pydantic-settings`)
* **설정 분리의 원칙 (Twelve-Factor App):** DB 접속 주소(`DATABASE_URL`), JWT 서명 비밀키(`SECRET_KEY`) 같은 민감 정보를 소스코드에 하드코딩하면 GitHub 저장소에 노출되는 보안 사고로 이어지며, 개발·테스트·운영 환경별 설정 전환도 어려움.
* **동작 구조:**
  * 실제 비밀값은 프로젝트 루트의 `.env` 파일에 작성하고 `.gitignore`에 등록해 Git 추적을 차단함. (협업 시에는 키 이름만 비워둔 `.env.example`을 공유함)
  * `app/core/config.py`에서 `pydantic-settings`의 `BaseSettings`를 상속받은 `Settings` 클래스를 정의해 `.env` 값을 읽고 자료형 검증을 거친 뒤 `settings` 객체로 애플리케이션 전역에 공급함.

---

## 2단계. Git · GitHub 브랜치 및 병합 전략

### 2.1. 브랜치 구조와 역할 (GitHub Flow 변형)
여러 개발자가 동시에 백엔드와 프론트엔드 코드를 수정할 때 작업 충돌을 줄이고 안정적인 코드를 유지하기 위한 브랜치 운영 구조임.
* **`main`:** 검증이 완료되어 언제든 배포·제출할 수 있는 안정 코드만 유지하는 기준 브랜치 (직접 `push` 금지).
* **`dev`:** 각자 개발한 기능 브랜치를 통합하고 프론트-백엔드 연동 및 통합 테스트를 수행하는 개발 기준 브랜치.
* **`feat/<작업명>`:** 개인별 담당 API나 화면 기능을 독립적으로 구현하는 작업 브랜치.

### 2.2. GitHub의 3가지 Merge 전략 비교
Pull Request(PR) 리뷰 후 대상 브랜치로 코드를 병합할 때 이력 관리 목적에 맞는 전략을 선택해야 함.

| 병합 방식 | 동작 원리 | 장단점 및 활용 시점 |
| :--- | :--- | :--- |
| **Squash and merge** | 작업 브랜치의 여러 자잘한 커밋을 **하나의 커밋으로 압축**해 대상 브랜치에 추가 | `dev` 브랜치 히스토리가 기능(PR) 단위로 깔끔하게 정리됨. **기능 브랜치 → `dev` 병합 시 가장 권장됨** |
| **Create a merge commit** | 두 브랜치의 모든 커밋 이력을 남기면서 **병합 커밋(Merge commit)을 별도 생성** | 브랜치가 언제 분기되고 합쳐졌는지 모든 작업 기록이 보존됨. **`dev` → `main` 통합 병합 시 적합** |
| **Rebase and merge** | 작업 브랜치 커밋들을 대상 브랜치 최신 커밋 뒤로 **일직선으로 재배치** | Merge commit 없는 선형 이력을 만들 수 있으나, 커밋 해시가 재작성되므로 **이미 공유된 공용 브랜치에서는 주의 필요** |

### 2.3. 협업 중 충돌(Conflict) 방지 규칙
* 작업 시작 전 항상 `git switch dev && git pull origin dev`로 최신 코드를 내려받아 작업 브랜치에 반영함.
* 동일 파일을 여러 명이 수정해야 할 때는 병합 순서를 먼저 정하고, 파일 내부에서도 **담당자별 함수/TODO 블록** 단위로 작업 영역을 분리함.
* `pyproject.toml`, `uv.lock`, 공통 의존성(`dependencies.py`)처럼 프로젝트 전체에 영향을 주는 파일은 지정된 담당자 1명만 수정하도록 관리함.

---

## 3단계. 요구사항 정의서 분석과 API 명세서 설계

코드를 작성하기 전에 시스템이 무엇을 해야 하는지(요구사항 정의서)를 분석하고, 프론트엔드와 백엔드가 어떤 규격으로 통신할지(API 명세서)를 먼저 합의해야 구현 중 재작업을 막을 수 있음.

### 3.1. 요구사항 정의서 분석: 기능(`REQ`) vs 비기능(`NFR`)
* **기능 요구사항 (`REQ-*`):** 시스템이 사용자에게 제공해야 하는 구체적인 동작과 비즈니스 조건을 정의함.
  * *회원 (`REQ-USER`):* 가입 직후 권한을 `pending`(승인 대기)으로 부여해 관리자 승인 전까지 업무 접근 차단, 탈퇴 시 회원 개인정보는 즉시 삭제하되 환자 의료 데이터는 보존.
  * *환자 · 진료기록 (`REQ-PTNT`, `REQ-MDR`):* 등록 기능은 사내 의료인(`medical team`)으로 제한하고, 조회·수정·삭제는 승인된 전체 직원(`staff` 이상)에게 허용.
  * *AI 예측 (`REQ-PRED`):* 동일 진료기록에 대해 동일 모델로 이미 분석한 결과가 있다면 AI 재추론 없이 기존 저장 결과를 즉시 반환(결과 재사용).
* **비기능 요구사항 (`NFR-*`):** 기능의 품질, 보안, 성능 기준을 수치로 검증하기 위한 제약 조건임.
  * *보안 (`NFR-USER-001 ~ 002`):* JWT 기반 인증·인가 적용, 비밀번호 마스킹 및 복잡도 규칙 강제.
  * *API 응답 성능 (`NFR-USER-003`, `NFR-PTNT-001`, `NFR-MDR-001`, `NFR-PRED-002`):* 모든 API는 **3초 이내**에 응답해야 하며, 이를 객관적으로 검증하기 위해 `app/main.py` 미들웨어에서 `X-Process-Time` 응답 헤더를 기록하도록 설계함.
  * *AI 모델 평가 (`NFR-PRED-001`):* 검증 데이터셋 기준 `Recall ≥ 0.90`, `Accuracy ≥ 0.80` 기준 충족 여부를 평가 스크립트(`worker/evaluate.py`)로 측정하고, 기준 미달 시 원인과 개선 방향을 문서화함.

### 3.2. API 명세서의 역할과 필수 구성 요소
API 명세서는 백엔드 개발자 간 코드 일관성을 맞추고, 프론트엔드(`static/apis.js`, `static/pages.js`)와 오차 없이 연결하기 위한 **사전 계약서**임.
* **공통 규칙(0장):** Base URL(`/api/v1`), 인증 헤더(`Authorization: Bearer <token>`), 공통 응답 스키마(`UserResponse`, `PatientResponse`, `AiAnalysisResponse`), Enum 값 매핑 규칙, 공통 오류 JSON 형식(`{"detail": "한국어 메시지"}`).
* **엔드포인트별 상세 정의:**
  * HTTP 메서드와 URL 경로 (예: `GET /api/v1/admin/users`, `PATCH /api/v1/admin/users/role`)
  * 경로 파라미터, 쿼리 파라미터, 요청 본문(JSON 또는 `multipart/form-data`)의 필드명·자료형·필수 여부
  * 성공 시 HTTP 상태 코드(`200`, `201`, `204`)와 응답 JSON 예시
  * 실패 상황별 HTTP 상태 코드(`400`, `401`, `403`, `404`, `409`, `422`)와 정확한 `detail` 문구
* **요구사항 추적표 및 통합 테스트 시나리오:** 명세서 끝에 `요구사항 ID ↔ 구현 파일 ↔ 테스트 케이스`를 연결해 구현 완료 후 누락된 요구사항이 없는지 검수하는 기준으로 활용함.

---

## 4단계. FastAPI 동작 원리와 계층화 아키텍처

### 4.1. FastAPI 핵심 실행 메커니즘
* **ASGI와 Uvicorn:** 기존 파이썬 웹 표준(WSGI)은 한 번에 하나의 요청을 동기식으로 처리하지만, FastAPI는 비동기 표준인 **ASGI**를 기반으로 동작함. **Uvicorn**은 외부 HTTP 요청을 받아 FastAPI 애플리케이션으로 전달하는 고성능 ASGI 웹 서버임.
* **의존성 주입 (`Depends`):** DB 세션 연결, 현재 로그인 사용자 조회, 권한 검사처럼 여러 API에서 반복되는 사전 작업을 별도 함수로 분리한 뒤 엔드포인트 매개변수에 `Depends(...)`로 선언하면 FastAPI가 요청 시점에 자동으로 실행해 결과를 주입해 줌.

### 4.2. 계층화 아키텍처(Layered Architecture)와 디렉터리 구조
하나의 파일에 라우팅, 검증, 비즈니스 로직, SQL 쿼리를 모두 섞어 쓰면 유지보수가 불가능해지므로 역할과 책임(SoC)에 따라 5개 계층으로 분리함.

```text
AH_web_development_assignment/
├── app/
│   ├── main.py              # FastAPI 앱 진입점, lifespan(AI 모델 로드), 미들웨어, 라우터 등록
│   ├── core/                # 공통 설정(config.py), 보안(security.py), 권한(dependencies.py), DB(databases.py)
│   ├── models/              # [5. ORM 계층] DB 테이블 스키마를 파이썬 클래스로 정의
│   ├── schemas/             # [2. 검증/직렬화 계층] Pydantic 입출력 데이터 규격 및 검증
│   ├── repositories/        # [4. 데이터 접근 계층] SQLAlchemy 비동기 DB 조회·저장 쿼리 전담
│   ├── services/            # [3. 비즈니스 로직 계층] 핵심 업무 규칙, 예외 판단, AI 추론 조율
│   └── apis/                # [1. 프레젠테이션 계층] HTTP URL 라우팅, 의존성 주입, 응답 반환
├── worker/                  # AI 추론 모듈 (model.py: SimpleCNN 구조·예측, models/*.pth 가중치)
├── alembic/                 # DB 스키마 변경 이력(마이그레이션) 관리
├── static/                  # 프론트엔드 SPA (index.html, apis.js, pages.js, utils.js, templates/)
├── docs/                    # 일차별 요구사항 분석, API 설계 명세서, 테스트 결과 보고서
└── media/xray/              # 업로드된 실제 흉부 X-Ray 이미지 파일 저장소 (Git 추적 제외)
```

### 4.3. 하나의 HTTP 요청이 처리되는 실행 흐름

```text
[클라이언트 요청]
       │
       ▼
1. app/apis/ (프레젠테이션 계층)
   - URL과 HTTP 메서드를 연결하고, Depends()로 DB 세션과 사용자 권한을 주입받음
       │  ↔  2. app/schemas/ (검증·직렬화 계층)
       │        - 입력 JSON/쿼리의 타입·길이를 검사하고, 응답 시 비밀번호 등 민감 필드를 제외함
       ▼
3. app/services/ (비즈니스 로직 계층)
   - "이메일 중복 여부", "본인 권한 변경 차단", "X-Ray 누락 시 400 반환" 등 업무 규칙 처리
       │
       ▼
4. app/repositories/ (데이터 접근 계층)  ↔  5. app/models/ (ORM 계층)
   - SQLAlchemy 비동기 세션으로 실제 SELECT, INSERT, UPDATE, DELETE 쿼리 실행
       │
       ▼
[SQLite 데이터베이스] ──▶ 결과를 역순으로 전달해 최종 JSON 응답 반환
```

---

## 5단계. 비동기 DB(ORM)와 스키마 버전 관리

### 5.1. 비동기 SQLAlchemy 2.0과 세션 생명주기 (`databases.py`)
* **`create_async_engine(..., pool_pre_ping=True)`:** 비동기 DB 드라이버(`aiosqlite`)를 통해 연결 풀(Connection Pool)을 생성하며, 쿼리 실행 전 유효한 연결인지 자동 점검함.
* **`AsyncSessionLocal(..., expire_on_commit=False)`:** `commit()` 완료 후에도 ORM 객체의 속성에 접근할 때 암묵적인 추가 DB 조회(Lazy Load)가 발생해 비동기 컨텍스트 오류가 나지 않도록 방지함.
* **트랜잭션 제어 (`flush` vs `commit` vs `rollback`):**
  * `flush()`: SQL을 DB에 미리 전송해 자동 생성된 PK(`id`)를 확보하되 트랜잭션은 확정하지 않은 중간 상태임.
  * `commit()`: 변경 사항을 DB에 영구 확정함.
  * `rollback()`: 처리 중 예외 발생 시 현재 트랜잭션의 모든 변경을 취소해 데이터 정합성을 유지함.
* **SQLite 외래키 강제 활성화:** SQLite는 기본 설정에서 외래키 제약조건(`ON DELETE CASCADE`, `ON DELETE SET NULL`)이 비활성화되어 있으므로, 커넥션 생성 시마다 `PRAGMA foreign_keys=ON`을 실행해 참조 무결성을 보장함.

### 5.2. ORM 모델 설계와 N+1 문제 방지 (`app/models/`)
* **`ForeignKey`와 `relationship`의 구분:** `ForeignKey("patients.id")`는 실제 DB 테이블 컬럼에 참조 제약을 거는 설정이고, `relationship("Patient")`는 파이썬 코드에서 연관 객체를 탐색하기 위한 ORM 속성임.
* **N+1 쿼리 문제와 `selectinload`:** 진료기록과 연결된 X-Ray 이미지 목록을 조회할 때 기본 지연 로딩(Lazy Loading)을 쓰면 비동기 환경에서 에러가 나거나 불필요한 추가 쿼리가 반복 실행됨. 조회 시 `options(selectinload(MedicalRecord.xray_images))`를 명시해 연관 데이터를 한 번에 미리 로드해야 함.
* **SQLite 자동 증가 호환:** SQLite에서는 `BigInteger` 기본키에 `autoincrement`가 동작하지 않으므로 `BigInteger().with_variant(Integer, "sqlite")`로 정의해 호환성을 맞춤.

### 5.3. Alembic을 통한 DB 마이그레이션
`app/models/`의 파이썬 클래스를 수정해도 기존 DB 테이블 구조는 자동으로 바뀌지 않음. 운영 DB의 기존 데이터를 유지하면서 테이블·컬럼을 안전하게 변경하기 위해 Alembic으로 스키마 버전을 관리함.
1. `alembic/env.py`에 모든 ORM 모델이 등록된 `Base.metadata`를 연결함.
2. `uv run alembic revision --autogenerate -m "변경내용"`으로 현재 DB와 모델의 차이를 비교한 마이그레이션 파일을 생성함.
3. 생성된 스크립트의 `upgrade()`(적용)와 `downgrade()`(롤백) 코드를 반드시 직접 검토한 뒤 `uv run alembic upgrade head`로 DB에 반영함.

---

## 6단계. 인증·인가(JWT)와 보안 방어 원리

### 6.1. 비밀번호 암호화와 이중 토큰 구조
* **비밀번호 단방향 해싱 (`Argon2`):** 원본 비밀번호는 절대 저장하지 않으며, GPU 기반 무차별 대입 공격에 강한 `Argon2` 알고리즘(`pwdlib`)으로 해싱한 `hashed_password`만 DB에 저장함.
* **Access Token + Refresh Token 분리 설계:**
  * **Access Token (유효기간 30분):** 로그인 응답 본문(JSON)으로 전달되어 클라이언트 메모리에 보관되며, 매 API 호출 시 `Authorization: Bearer <token>` 헤더로 전송됨.
  * **Refresh Token (유효기간 7일):** `HttpOnly; SameSite=lax; Path=/api/v1/users` 속성의 쿠키로 발급함. 자바스크립트(`document.cookie`)로 읽을 수 없어 XSS 공격으로부터 토큰 탈취를 막고, 토큰 재발급 경로(`/refresh`) 호출 시에만 브라우저가 자동으로 첨부함.

### 6.2. 실무형 보안 방어 메커니즘
1. **계정 열거 공격(Account Enumeration) 방지:** 로그인 실패 시 "존재하지 않는 이메일"과 "비밀번호 불일치"를 구분하지 않고 동일한 `401` 문구(`이메일 또는 비밀번호가 일치하지 않습니다.`)를 반환해 가입된 이메일 유무를 추측하지 못하게 차단함.
2. **탈퇴 회원 ID 재사용 및 탈취 토큰 무효화 (`iat` & `token_version`):**
   * SQLite는 마지막 번호 회원이 삭제되면 다음 가입자에게 같은 `id`를 재할당할 수 있음. 이를 방어하기 위해 토큰 발급 시각(`iat`)이 회원의 가입 시각(`created_at`)보다 이르면 `401`로 차단함.
   * 로그아웃하거나 비밀번호를 변경할 때 회원의 `token_version` 컬럼 값을 1 증가시켜, 기존에 발급된 Access Token의 유효기간이 남았더라도 즉시 무효화되도록 검증함.
3. **권한 의존성 체이닝 (`dependencies.py`):**
   * 회원가입 직후 기본 권한은 `PENDING`이므로 관리자가 `STAFF`로 승인하기 전까지는 업무 API 접근을 `403`으로 차단함.
   * `CurrentUser`(인증 및 활성 여부) → `StaffUser`(`staff`·`admin` 권한) → `AdminUser` / `MedicalUser` 순서로 의존성을 계층화해 엔드포인트마다 중복 권한 검증 코드를 제거함.

---

## 7단계. REST API 검증 규칙과 파일·트랜잭션 처리

### 7.1. Pydantic v2 검증과 HTTP 상태 코드 · 멱등성
* **공통 검증 타입 재사용:** 이름 길이(1\~30자), 나이 범위(0\~150), 하이픈 없는 11자리 숫자 연락처(`PhoneNumber`)를 커스텀 검증 타입으로 정의해 등록·수정 스키마에서 일관되게 재사용함.
* **부분 수정(`PATCH`) 처리:** `model_dump(exclude_unset=True)`를 사용해 클라이언트가 요청 본문에 실제로 보낸 필드만 추출하여 수정하고, 보내지 않은 필드는 기존 값을 유지함.
* **HTTP 상태 코드의 명확한 분리:**
  * `200 OK` / `201 Created` / `204 No Content` (삭제 성공 시 응답 본문 없음)
  * `400 Bad Request`: 비즈니스 규칙 위반 (비밀번호 정책 위반, `min_age > max_age`, 본인 권한 변경 시도)
  * `401 Unauthorized`: 토큰 누락·만료·위조
  * `403 Forbidden`: 인증은 되었으나 권한 부족 (`PENDING` 계정, 비활성 계정, 비밀번호 변경 시 기존 비밀번호 불일치)
  * `404 Not Found`: 대상 회원·환자·진료기록 없음
  * `409 Conflict`: 중복 데이터 충돌 (이메일·차트 번호 중복)
  * `422 Unprocessable Entity`: Pydantic 입력 타입·형식 검증 실패
* **멱등성(Idempotency) 설계:** 로그아웃(`POST /logout`)은 토큰 유무나 만료 여부와 관계없이 항상 `200 OK`를 반환하도록 설계해 클라이언트 재시도 시 부작용이 없도록 처리함.

### 7.2. 파일 업로드·삭제와 DB 트랜잭션의 정합성 유지
DB 작업은 `rollback()`으로 되돌릴 수 있지만 **디스크에 저장된 X-Ray 파일은 DB가 자동으로 삭제하지 않으므로** 작업 순서가 매우 중요함.

```text
[진료기록 등록 시 파일-DB 정합성 보장 순서]
1. 권한(MedicalUser), 환자 존재(404), 차트 번호 중복(409)을 파일 저장 전에 먼저 검증
2. 확장자(jpg/jpeg/png), MIME 타입, 용량(10MB) 검사 후 <uuid4 hex>.<확장자>로 저장 (경로 조작·이름 충돌 방지)
3. DB에 medical_records와 xray_images를 단일 트랜잭션으로 저장 후 commit()
4. DB 저장 실패(except) 시 방금 저장한 디스크 파일을 즉시 삭제하여 고아 파일(Orphan File) 방지

[환자 삭제 시 파일-DB 정합성 보장 순서]
1. DB에서 환자를 지우기 전에 해당 환자의 xray_images.image_url 목록을 먼저 조회
2. DB 삭제(ON DELETE CASCADE로 하위 진료기록·X-Ray·AI 결과 일괄 삭제) 및 commit() 확정
3. DB 커밋 성공 이후에 디스크의 실제 이미지 파일들을 일괄 삭제 (DB 삭제 실패 시 파일만 지워지는 사고 방지)
```

---

## 8단계. AI 모델(PyTorch) 서빙과 프론트엔드 연동

### 8.1. PyTorch 모델 로딩과 비동기 추론 최적화 (`worker/model.py`)
* **서버 시작 시 1회 로딩 (`lifespan`):** 매 추론 요청마다 가중치 파일을 디스크에서 읽으면 응답 지연이 발생하므로, `app/main.py`의 `lifespan` 컨텍스트에서 서버 시작 시 `load_model()`을 한 번만 실행해 메모리에 상주시킴.
* **안전한 가중치 로드 (`weights_only=True`):** 모델 전체 객체(`model.pth`)는 파이썬 `pickle` 역직렬화 과정에서 악성 코드가 실행될 위험이 있으므로, 순수 텐서 가중치만 담긴 `state_dict` 파일을 `weights_only=True`, `map_location="cpu"` 옵션으로 안전하게 로드함.
* **학습-추론 전처리 일치:** 학습 시 적용한 `Grayscale → Resize(128, 128) → ToTensor` 파이프라인과 `SimpleCNN` 레이어 이름을 동일하게 유지하고, 추론 시 `model.eval()`과 `with torch.no_grad():`를 선언해 역전파 기울기 계산 비용과 메모리를 절약함.
* **CPU 연산 스레드풀 분리 (`run_in_threadpool`):** 파이토치 추론은 CPU를 점유하는 동기 연산이므로 `async def` 엔드포인트 안에서 직접 실행하면 이벤트 루프가 차단되어 다른 사용자의 요청까지 멈추게 됨. `await run_in_threadpool(predict_image, path)`로 별도 워커 스레드에서 실행해 서버 전체의 동시 처리 성능을 유지함.
* **동일 모델 결과 캐싱:** 동일 진료기록과 동일 모델(`MODEL_NAME`)로 이미 분석된 결과가 DB에 존재하면 AI 추론을 생략하고 기존 결과를 즉시 반환해 응답 속도를 대폭 단축함.

### 8.2. 프론트엔드 · 백엔드 연동 일치를 위한 핵심 점검 사항
1. **요청·응답 필드명 및 Enum 값 규격 일치:** DB 컬럼명(`phone`)과 API 응답 필드명(`phone_number`)을 Pydantic `validation_alias="phone"`으로 연결하고, API JSON에는 Enum의 소문자 `value`(`male`, `developer`, `staff`)를, DB에는 대문자 `name`(`M`, `DEV`, `STAFF`)을 사용하도록 양쪽 규격을 통일함.
2. **상태 코드 기반 UI 분기 일치:** 프론트엔드가 비밀번호 변경 화면에서 `400`을 받으면 새 비밀번호 규칙 위반 안내를 출력하므로, 기존 비밀번호 불일치는 `403`으로 분리해 화면 안내가 어긋나지 않게 설계함.
3. **`401` 토큰 자동 재발급과 무한 루프 방지:** Access Token 만료로 `401`이 반환되면 프론트엔드 공통 `request()` 래퍼가 `/api/v1/users/refresh`를 호출해 새 토큰을 발급받고 원래 실패한 API를 자동 재시도함. 재발급 실패 시 호출되는 `/logout`은 토큰이 만료되어도 항상 `200 OK`를 반환해 `401` 무한 루프를 차단함.
4. **브라우저 정적 파일 캐싱 관리:** 프론트엔드 JS(`utils.js`, `pages.js`) 수정 후 브라우저가 구버전 캐시 파일을 실행해 함수 누락 오류가 발생하지 않도록 강력 새로고침(`Cmd + Shift + R`)으로 최신 스크립트를 검증함.
5. **`NULL` 값 및 정적 미디어 경로 방어:** 백엔드 응답에서 `null`이 내려올 수 있는 필드(`gender`, `xray_image_url`, `heatmap_url`)가 화면에 `"null"` 문자열이나 깨진 이미지로 렌더링되지 않도록 조건 분기를 적용하고, DB의 `/media/xray/...` 경로와 실제 로컬 파일 존재 여부를 일치시킴.