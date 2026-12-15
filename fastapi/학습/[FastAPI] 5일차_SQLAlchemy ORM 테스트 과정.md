# SQLAlchemy 터미널 실습 체화 및 전체 파일 흐름 가이드

이 문서는 터미널에서 실습한 **SQLAlchemy ORM 테스트 과정**이 실제 프로젝트 파일(`connection.py` → `model.py` → `main.py`)과 어떻게 연결되는지 앞뒤 순서대로 정리한 복습·체화용 노트입니다.

---

## 1. 꼭 알아야 할 필수 개념 (Core Concepts)

실습 코드를 이해하기 위해 반드시 머릿속에 담아야 할 핵심 개념입니다.

1. **ORM (Object-Relational Mapping)**
   * SQL 쿼리(`INSERT INTO...`, `SELECT...`)를 직접 작성하지 않고, **파이썬 클래스(`Post`)와 객체(`post`)를 조작하면 데이터베이스 테이블(`posts`)에 자동으로 반영**해 주는 기술입니다.
2. **Engine (엔진)**
   * 파이썬 애플리케이션과 실제 데이터베이스(`app.db`)를 연결하는 **물리적 통로**입니다. (`create_engine`)
3. **Session (세션) & SessionFactory**
   * DB와 대화하며 데이터를 추가·조회·수정·삭제하는 작업 공간(트랜잭션 단위)입니다.
   * `session.add()`는 장바구니에 담는 대기 상태이고, **`session.commit()`을 호출해야 실제 DB에 영구 저장**됩니다.
4. **컨텍스트 매니저 (`with` 문) & 연결 누수(Connection Leak) 방지**
   * **연결 누수(Connection Leak)**: DB 연결을 열어둔 채로 `close()`하지 않아 사용 가능한 연결 통로가 고갈되고, 다른 요청이 DB에 연결할 수 없게 되는 장애 상황입니다.
   * `with` 문은 자원을 열고(`__enter__`) 사용 후 에러 여부와 관계없이 자동으로 반납(`__exit__` → `session.close()`)하여 연결 누수를 원천 차단합니다.
5. **`result.all()` vs `result.scalars().all()` (가로 vs 세로)**
   * **`.scalars()` (가로 방향)**: 한 줄(Row)의 튜플 껍데기 `(<Post>,)`를 벗기고 맨 앞(0번 칸) 알맹이(`Post` 객체)만 추출합니다.
   * **`.all()` (세로 방향)**: 위에서 아래까지 모든 행(Row)을 파이썬 리스트(`[...]`)로 모읍니다. (단건 조회 시에는 `.scalar()` 사용)
6. **변경 감지 (Dirty Checking) — 수정(Update) 시 `.add()`가 필요 없는 이유**
   * `select(Post)`로 DB에서 조회해 온 객체(`post`)는 이미 현재 `session`이 상태를 추적(관리)하고 있습니다.
   * 따라서 새로운 데이터를 넣을 때(Create)와 달리, 기존 데이터를 수정(Update)할 때는 속성값(`post.title = ...`)만 바꾼 뒤 `session.add(post)`를 다시 호출하지 않고 바로 **`session.commit()`만 호출해도 SQLAlchemy가 변경을 감지해 자동으로 `UPDATE` 쿼리를 실행**합니다.

---

## 2. 앞뒤 절차 순으로 보는 관련 파일 구조

터미널 실습을 기준으로 사전에 준비된 파일(앞단계)과 실습 후 확장된 웹 서버 파일(뒷단계)의 연결 흐름입니다.

```text
[1단계: connection.py]  ──▶  [2단계: model.py]  ──▶  [3단계: 터미널 실습]  ──▶  [4단계: main.py]
   DB 연결 통로 생성           테이블 설계도 정의        단독 실행 및 CRUD 검증      FastAPI 웹 API 연결
```

### [앞단계 1] `connection.py` — DB 연결 및 세션 공장 세팅
터미널에서 `from connection import engine, SessionFactory`로 불러와 사용한 핵심 기반 파일입니다.

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 1. SQLite 데이터베이스 파일 위치 지정
DATABASE_URL = "sqlite:///./app.db"

# 2. DB 연결 엔진 생성 (echo=True로 실행되는 SQL 로그 확인)
engine = create_engine(DATABASE_URL, echo=True, future=True)

# 3. 세션을 찍어내는 공장 생성
SessionFactory = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,  # commit() 이후에도 객체 데이터 유지 (API 응답 반환 시 필수)
)

# 4. [뒷단계 FastAPI용] SessionFactory를 직접 쓰지 않고 안전하게 세션을 열고 닫아 연결 누수를 막는 함수
def get_session():
    with SessionFactory() as session:
        yield session
```

### [앞단계 2] `model.py` — 데이터베이스 테이블 설계도 (`Post`)
터미널에서 `python -i model.py`로 직접 실행하여 문법 에러를 잡고 `Post` 클래스를 메모리에 올렸던 파일입니다.

```python
from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# 모든 ORM 모델이 상속받을 부모 클래스
class Base(DeclarativeBase):
    pass

# 실제 DB의 'posts' 테이블과 매핑되는 파이썬 클래스
class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
```

> **터미널 디버깅 체크포인트**: SQLAlchemy 2.0에서는 `Column`, `Integer`, `String`, `Text`, `DateTime` 같은 자료형을 `sqlalchemy.orm`이 아닌 `sqlalchemy`에서 가져와야 합니다.

### [뒷단계] `main.py` — 터미널에서 검증한 코드를 FastAPI API로 확장
터미널에서 한 줄씩 수동으로 입력했던 `SessionFactory()`, `select(Post)`, `scalars().all()`, `session.add()`, `session.commit()` 코드가 웹 요청 처리 함수 안으로 그대로 들어갑니다.

```python
from fastapi import FastAPI, Depends
from sqlalchemy import select
from connection import get_session
from model import Post

app = FastAPI(title="Moonjy Blog")

# 터미널에서 실행했던 조회(Read) 코드가 API 핸들러로 들어간 모습
@app.get("/posts")
def get_posts_handler(session=Depends(get_session)):
    stmt = select(Post)
    result = session.execute(stmt)
    posts = result.scalars().all()
    return posts
```

---

## 3. 터미널 재실습 체화 가이드 (따라 치면서 익히기)

에러 없이 깔끔하게 정리된 **터미널 실습 순서**입니다. 아래 명령어를 순서대로 직접 입력하면서 각 줄이 어떤 SQL 쿼리를 만들어내는지 눈으로 확인해 보세요.

### Step 1. 프로젝트 폴더 이동 및 파이썬 대화형 셸(`-i`) 실행
`-i` 옵션은 `model.py` 코드를 먼저 실행한 뒤, 파이썬 셸을 종료하지 않고 그대로 열어두어 바로 실험할 수 있게 해줍니다.

```bash
cd /Users/admin/Downloads/oz/ai-08/fastapi
source .venv/bin/activate
python -i model.py
```

### Step 2. 모델 로드 확인 및 실제 DB 테이블 생성 (`CREATE TABLE`)
`>>>` 프롬프트가 뜨면 아래 코드를 한 줄씩 입력합니다.

```python
# 1. model.py에 정의된 Post 클래스와 Base 메타데이터가 잘 불러와졌는지 확인
Post
Base.metadata

# 2. DB 연결 엔진을 불러와 실제 app.db 파일 안에 'posts' 테이블 생성
from connection import engine
Base.metadata.create_all(bind=engine)
```
* **확인 포인트**: 터미널에 `CREATE TABLE posts (...)` SQL 로그가 출력되면 성공입니다. (이미 테이블이 존재하면 `PRAGMA main.table_info("posts")`만 확인하고 넘어갑니다.)

### Step 3. 세션 열기 및 데이터 삽입 (`INSERT` - Create)
```python
# 1. 세션 공장을 불러와 작업 공간(session) 열기
from connection import SessionFactory
session = SessionFactory()

# 2. 파이썬 객체 생성 후 세션에 추가 및 DB 반영
post = Post(title="Python", content="Python 기초 문법 배우기")
session.add(post)
session.commit()
```
* **확인 포인트**: `session.commit()`을 입력하는 순간 `INSERT INTO posts (title, content) VALUES (?, ?)` SQL이 실행됩니다.

### Step 4. 데이터 조회 비교 1 — 특정 컬럼만 튜플로 조회 (`result.all()`)
```python
from sqlalchemy import select

# 1. 원하는 컬럼만 골라서 SELECT 쿼리 작성 및 SQL 문법 확인
statement = select(Post.id, Post.title, Post.content)
print(statement)

# 2. 쿼리 실행 후 결과를 튜플 리스트로 받기
result = session.execute(statement)
rows = result.all()
print(rows)
```
* **예상 출력**: `[(1, 'Python', 'Python 기초 문법 배우기')]` (튜플 형태로 반환)

### Step 5. 데이터 조회 비교 2 — 모델 객체 통째로 조회 (`result.scalars().all()`)
```python
# 1. Post 모델 전체 조회 쿼리 실행
statement = select(Post)
result = session.execute(statement)

# 2. 튜플 껍데기를 벗기고 Post 객체 알맹이만 리스트로 추출
posts = result.scalars().all()
print(posts)

# 3. 객체의 속성에 점(.)을 찍어 직관적으로 데이터 접근하기
posts[0].title
posts[0].created_at
```
* **예상 출력**: `posts[0].title` 입력 시 `'Python'` 출력

### Step 6. 데이터 수정(Dirty Checking) 및 세션 종료 체화
```python
# 1. 조회된 객체의 속성 수정 후 add() 없이 바로 commit() 테스트
posts[0].title = "Python ORM 마스터"
session.commit()  # UPDATE posts SET title=? WHERE posts.id = ? 자동 실행 확인!

# 2. 열어둔 DB 세션 반납
session.close()

# 3. 파이썬 대화형 셸 종료 (또는 Ctrl + D)
exit()
```

### 💡 보너스 체화 미션 (컨텍스트 매니저 `with` 버전으로 다시 해보기)
위 Step 3 ~ Step 6의 과정을 실무 방식인 `with` 문으로 한 번에 실행해 보며 `session.close()`가 자동화되는 느낌을 익혀보세요.

```python
from sqlalchemy import select
from connection import SessionFactory
from model import Post

with SessionFactory() as session:
    posts = session.execute(select(Post)).scalars().all()
    for p in posts:
        print(p.id, p.title, p.content)
# 들여쓰기가 끝나는 순간 session.close()가 자동으로 호출됩니다!
```