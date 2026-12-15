# FastAPI·SQLAlchemy 비동기(Async) 전환 및 Lifespan 정리

이 문서는 기존의 동기(Sync) 방식 코드(`connection.py`, `main.py`)에서 **비동기 방식(`connection_async.py`, `main.py`)으로 전환하면서 새롭게 추가·변경된 핵심 개념과 문법**, 그리고 실무에서 반드시 알아야 할 주의사항을 정리한 학습 노트입니다.

---

## 1. 비동기(Async) 이해를 위한 필수 배경 개념 (기초 원리)

비동기 코드와 `lifespan` 설정이 왜 필요한지 근본적으로 이해하기 위해 먼저 알아야 할 4가지 핵심 원리입니다.

### ① I/O 바운드(I/O-Bound) vs CPU 바운드(CPU-Bound)
* **I/O 바운드 작업**: 데이터베이스 쿼리 실행, 외부 API 호출, 파일 읽기/쓰기처럼 **데이터를 주고받으며 기다리는 시간이 대부분인 작업**입니다. (웹 서버 작업의 90% 이상이 여기에 해당)
* **CPU 바운드 작업**: 복잡한 수학 계산, 영상 인코딩, AI 모델 추론처럼 **CPU가 쉬지 않고 연산해야 하는 작업**입니다.
* **핵심**: 파이썬의 비동기(`async`/`await`)는 **I/O 바운드 작업에서 기다리는 시간을 아끼기 위해** 사용합니다.

### ② 동기(Synchronous) vs 비동기(Asynchronous) & 블로킹(Blocking)
* **동기(Sync) + 블로킹**: 식당 종업원 1명이 손님 A의 주문을 받고, 주방에서 요리가 나올 때까지 카운터 앞에서 아무것도 안 하고 멍하니 기다린 뒤에야 손님 B의 주문을 받는 방식입니다.
* **비동기(Async) + 논블로킹**: 종업원이 손님 A의 주문을 주방에 넘긴 뒤(`await`), 요리가 나오는 동안 놀지 않고 바로 손님 B, C의 주문을 받으러 가는 방식입니다.

### ③ 이벤트 루프(Event Loop)와 워커 스레드풀(Thread Pool)
FastAPI 비동기 서버는 크게 두 가지 일꾼이 협력하여 돌아갑니다.
* **이벤트 루프 (메인 스레드 1명)**: `async def`로 작성된 비동기 함수들을 전담하는 총괄 매니저입니다. 혼자서 수천 개의 요청을 빠르게 번갈아 처리하므로, **이벤트 루프 안에서 `time.sleep()` 같은 블로킹 코드가 실행되면 가게 전체가 마비**됩니다.
* **워커 스레드풀 (`anyio` 스레드풀)**: 일반 `def`로 작성된 동기 함수나 `BackgroundTasks`를 대신 처리해 주는 보조 아르바이트생들입니다. 이벤트 루프가 막히지 않도록 무겁거나 동기적인 작업은 이 스레드풀로 넘겨서 처리합니다.

### ④ 코루틴(Coroutine)과 제너레이터(`yield`)의 공통점
* 일반 함수는 한 번 실행되면 `return`을 만날 때까지 끝까지 달립니다.
* 반면, `yield`를 쓰는 제너레이터(`get_async_session`)나 `async def`로 만든 코루틴 함수는 **실행 도중 특정 지점에서 일시정지(Pause)했다가, 나중에 다시 그 위치부터 재개(Resume)**할 수 있는 특별한 함수입니다.

---

## 2. 코드에 적용된 필수 개념 및 용어 정리

위 배경 원리를 바탕으로 실제 `connection_async.py`와 `main.py`에 적용된 핵심 개념입니다.

1. **비동기(`async` / `await`)의 진짜 목적: 처리량(Throughput) 증가**
   * 비동기는 단일 API 요청 1개의 응답 속도를 빠르게 만드는 기술이 아닙니다.
   * DB 통신(I/O)을 기다리는 동안 이벤트 루프가 놀지 않고 **다른 사용자의 요청을 동시에 처리하여 서버 전체의 동시 처리량(Throughput)을 높이는 것**이 핵심 목적입니다.

2. **`await` ("대기한다 / 일시정지했다가 다시 돌아온다")**
   * 외부와 통신하는 **실제 I/O 작업**이 일어나는 줄에 붙입니다.
   * I/O가 끝날 때까지 현재 코루틴 실행을 일시정지하고 이벤트 루프에 제어권을 양보했다가, 결과가 돌아오면 멈췄던 지점부터 이어서 실행합니다.

3. **`await`를 붙이는 기준: I/O 작업 vs 파이썬 메모리 작업**
   * **`await` 필요 (DB 통신 I/O 발생)**: `await session.execute(stmt)`, `await session.commit()`, `await session.delete(post)`
   * **`await` 불필요 (메모리 내 단순 작업)**:
     * `stmt = select(Post)`: 쿼리 설계도(변수)만 만든 상태
     * `session.add(new_post)`: 파이썬 메모리 장바구니에 담기만 한 상태
     * `result.scalars().all()`: 이미 DB에서 가져온 데이터를 메모리에서 가공만 하는 작업
   * **백그라운드 작업(`background_tasks.add_task`)에 `await`를 안 붙이는 이유**: `await`는 앞선 결과 순서에 따라 다음 줄을 이어서 실행할 때 쓰지만, 백그라운드 작업은 응답 반환과 별개로 뒤에서 독립적으로 도는 작업이기 때문입니다.

4. **비동기 DB 드라이버 (`sqlite+aiosqlite`) & 비동기 컨텍스트 매니저 (`async with`)**
   * 기존 `sqlite:///`는 동기 전용이므로, 비동기 환경에서는 `aiosqlite` 라이브러리를 결합한 **`sqlite+aiosqlite:///./app.db`** 주소를 사용합니다. (설치 필요: `pip install aiosqlite`)
   * 비동기 세션(`AsyncSession`)을 열고 닫을 때도 비동기 I/O가 필요하므로 일반 `with` 대신 `async with`를 사용합니다.

5. **서버 수명주기 (`Lifespan`) & 스레드풀 리미터 (`anyio`)**
   * **`@asynccontextmanager` + `lifespan(_)`**: FastAPI 서버가 시작될 때(`yield` 위)와 종료될 때(`yield` 아래) 실행할 초기화·정리 작업을 관리합니다. (함수 안에서 `app` 매개변수를 쓰지 않을 때 관례적으로 `_`를 표기)
   * **`anyio` 스레드풀 리미터 (`total_tokens`)**: `def send_email(...)` 같은 일반 동기 함수나 백그라운드 작업이 실행되는 워커 스레드풀의 최대 동시 허용 개수(기본 40개 → 200개로 확장)를 조절합니다.

---

## 3. 기존 동기 방식 vs 변경된 비동기 방식 한눈에 비교

| 구분 | 기존 동기 방식 (`connection.py`, `main.py`) | 변경된 비동기 방식 (`connection_async.py`, `main.py`) |
| :--- | :--- | :--- |
| **DB 연결 주소** | `sqlite:///./app.db` | `sqlite+aiosqlite:///./app.db` |
| **엔진 / 세션 공장** | `create_engine` / `sessionmaker` | `create_async_engine` / `async_sessionmaker` |
| **세션 공급 함수** | `def get_session():` + `with` | `async def get_async_session():` + `async with` |
| **API 핸들러 선언** | `def get_posts_handler(...)` | `async def get_posts_handler(...)` |
| **DB 쿼리 실행/저장** | `session.execute(stmt)` / `session.commit()` | `await session.execute(stmt)` / `await session.commit()` |
| **데이터 삭제 처리** | `session.delete(post)` | `await session.delete(post)` |
| **서버 생명주기** | 미사용 | `lifespan`으로 시작 시 스레드풀 한도(200) 설정 |

---

## 4. 추가된 코드 구조 정리

### ① `connection_async.py`: 비동기 전용 연결 및 세션 공급
```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

# 1. 비동기 SQLite 드라이버(+aiosqlite) 지정
DATABASE_URL = "sqlite+aiosqlite:///./app.db"

# 2. 비동기 엔진 및 비동기 세션 공장 생성
async_engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionFactory = async_sessionmaker(
    bind=async_engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)

# 3. 비동기 컨텍스트 매니저(async with)로 연결 누수(Connection Leak) 방지
async def get_async_session():
    async with AsyncSessionFactory() as session:
        yield session
```

### ② `main.py`: `Lifespan` 스레드풀 설정 및 CRUD별 `await` 적용 포인트
```python
import anyio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Path, Query, Body, HTTPException, Depends, BackgroundTasks

# 1. 서버 시작/종료 수명주기(Lifespan) 설정
@asynccontextmanager
async def lifespan(_):
    limiter = anyio.to_thread.current_default_thread_limiter()
    limiter.total_tokens = 200  # 동기/백그라운드 작업용 스레드풀 개수 설정
    yield

app = FastAPI(title="Moonjy Blog", lifespan=lifespan)

# 2. 생성(Create)에서의 await 구분
@app.post("/posts", status_code=201)
async def create_new_post_handler(
    body: CreatePostRequest,
    background_tasks: BackgroundTasks,
    session=Depends(get_async_session),
):
    new_post = Post(title=body.title, content=body.content)
    session.add(new_post)      # 메모리 작업 -> await 불필요
    await session.commit()     # DB 전송 I/O -> await 필수

    background_tasks.add_task(send_email, ["alex@e.com", "bob@e.com", "chris@e.com"])
    return new_post

# 3. 삭제(Delete)에서 await session.delete(post)가 필요한 이유
#    - 비동기 delete()는 DB에 삭제 예정 마킹 후 연관 객체(Cascade 등) 확인을 위해 DB I/O가 발생할 수 있음
@app.delete("/posts/{post_id}", status_code=204)
async def delete_post_handler(post_id: int = Path(ge=1), session=Depends(get_async_session)):
    stmt = select(Post).where(Post.id == post_id)
    result = await session.execute(stmt)
    post = result.scalar()

    if post is None:
        raise HTTPException(status_code=404, detail="존재하지 않는 게시물입니다")

    await session.delete(post)  # 연관 객체 처리 I/O 가능성 -> await 필수
    await session.commit()      # 최종 DELETE 쿼리 반영 -> await 필수
```

---

## 5. 심화 학습: 비동기 전환 시 실무에서 반드시 알아야 할 4가지 주의사항

비동기 코드는 한 번 꼬이면 디버깅이 까다롭기 때문에, 아래 4가지 원칙을 미리 알아두면 큰 도움이 됩니다.

### ① `async def` 안에서 `time.sleep()` 같은 블로킹(Blocking) 함수 금지!
* **원리**: `async def` 함수는 단일 이벤트 루프(메인 스레드) 위에서 돌아갑니다. 만약 `async def` 핸들러 안에 `time.sleep(3)`이나 동기 DB 쿼리(`requests.get` 등)를 직접 쓰면 **3초 동안 서버 전체가 얼어붙어(Blocking) 다른 사람의 요청을 전혀 받지 못합니다.**
* **해결책**:
  * 비동기 함수 안에서 대기해야 할 때는 반드시 `await asyncio.sleep(3)`을 사용합니다.
  * 지금 작성하신 `send_email`처럼 `def`(일반 동기 함수)로 만든 뒤 `BackgroundTasks`에 넘기면, FastAPI가 알아서 메인 이벤트 루프가 아닌 별도의 워커 스레드풀(`anyio` 스레드풀)에서 실행해 주므로 서버가 멈추지 않습니다. (이 때문에 `lifespan`에서 스레드풀 개수를 200개로 늘린 것입니다!)

### ② 비동기 환경에서 DB 테이블 자동 생성하기 (`run_sync`)
* 기존 동기 방식에서는 `Base.metadata.create_all(bind=engine)` 한 줄로 테이블을 만들었지만, `async_engine`은 비동기 객체이므로 바로 `create_all`을 호출하면 에러가 납니다.
* 비동기에서는 `lifespan` 시작 부분에서 `conn.run_sync()`를 사용해 동기 함수를 비동기 커넥션 위에서 안전하게 실행해야 합니다.
```python
from model import Base
from connection_async import async_engine

@asynccontextmanager
async def lifespan(_):
    # 1. 스레드풀 설정
    limiter = anyio.to_thread.current_default_thread_limiter()
    limiter.total_tokens = 200

    # 2. 서버 시작 시 비동기 엔진으로 테이블 자동 생성 (필요 시 활용)
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield
```

### ③ `expire_on_commit=False`를 끄면 발생하는 `MissingGreenlet` 에러
* `AsyncSessionFactory` 설정에서 `expire_on_commit=False`는 선택이 아니라 **사실상 필수**입니다.
* 만약 이 옵션이 `True`(기본값)라면, `await session.commit()` 직후 객체(`new_post`)의 속성이 비워지고, `return new_post` 시점에 Pydantic이 `new_post.id`나 `new_post.created_at`을 읽으려 할 때 DB에 몰래 다시 조회(Lazy Loading)를 시도하다가 **`sqlalchemy.exc.MissingGreenlet`** 에러를 뿜으며 서버가 죽습니다.
* 비동기 SQLAlchemy에서는 "암묵적인 추가 DB 조회(Lazy Loading)가 절대 허용되지 않는다"는 점을 꼭 기억하세요!

### ④ 비동기 전환 체크리스트 (실수 방지용)
코드 실행 전 아래 4가지를 확인하면 대부분의 비동기 문법 에러를 예방할 수 있습니다.
* [ ] **패키지 설치 확인**: `pip install aiosqlite`가 가상환경(`.venv`)에 설치되어 있는가?
* [ ] **컨텍스트 매니저**: `AsyncSessionFactory()` 앞에 `with`가 아니라 `async with`를 썼는가?
* [ ] **`await` 키워드**: `session.execute()`, `session.commit()`, `session.delete()` 앞에 `async`가 아닌 `await`를 정확히 붙였는가?
* [ ] **핸들러 선언**: 내부에서 `await`를 쓰는 라우터 함수는 모두 `async def`로 선언되어 있는가?