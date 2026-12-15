# FastAPI 의존성 주입·백그라운드 작업 및 API 설계

이 문서는 `main.py`와 `connection.py`에서 다룬 **FastAPI 웹 프레임워크 고유 기능 및 REST API 설계 핵심 개념**을 정리한 학습 노트입니다.

---

## 1. 의존성 주입 (Dependency Injection, DI)과 `yield`

### ① 의존성 주입(`Depends`)이란?
* **개념**: 함수가 실행되는 데 필요한 객체(예: DB `session`)를 함수 내부에서 직접 생성하지 않고, **외부(`get_session`)에서 만들어 주입받는 설계 방식(분업화)**입니다.
* **장점**:
  1. **역할 분리**: 세션 생성/종료는 `get_session()`이 전담하고, API 핸들러는 핵심 비즈니스 로직(쿼리 실행)에만 집중할 수 있습니다.
  2. **중복 제거 및 안전성**: 모든 API마다 `try...finally: session.close()`를 반복 작성하지 않아도 되어 실수로 인한 연결 누수를 방지합니다.

### ② `yield` ("양보하다")의 동작 원리
파이썬의 `yield` 키워드를 사용하면 함수가 **제너레이터(Generator)**가 되어 실행 흐름을 중간에 멈추고 값을 빌려줄 수 있습니다.

```python
def get_session():
    with SessionFactory() as session:  # 1. [요청 진입] 새 DB 세션 열기 (__enter__)
        yield session                  # 2. [실행 양보] 열린 세션을 API 핸들러에게 전달 후 대기
                                       # 3. [응답 완료 후 복귀] API 처리가 끝나면 블록을 빠져나가며 자동 종료 (__exit__)
```

---

## 2. 백그라운드 작업 (`BackgroundTasks`)

### ① 개념 및 목적
* 클라이언트가 API를 요청했을 때 **시간이 오래 걸리는 부가 작업(예: 이메일 발송, 알림 전송, 로그 기록)을 응답 반환 뒤로 미루어 처리**하는 기능입니다.
* 사용자는 이메일 발송(9초)이 끝날 때까지 화면이 멈춘 채 기다리지 않고, 게시물 생성 완료 응답(`201 Created`)을 즉시 받을 수 있습니다.

### ② 코드 적용 흐름
```python
@app.post("/posts", status_code=201)
def create_new_post_handler(
    body: CreatePostRequest,
    background_tasks: BackgroundTasks,  # FastAPI가 백그라운드 작업 큐를 자동 주입
    session=Depends(get_session),
):
    new_post = Post(title=body.title, content=body.content)
    session.add(new_post)
    session.commit()

    # 응답(return)을 보낸 직후 실행할 함수와 인자를 예약 등록
    background_tasks.add_task(send_email, ["alex@e.com", "bob@e.com", "chris@e.com"])
    return new_post
```

---

## 3. 라우팅(Routing) 순서와 경로 충돌 방지

FastAPI는 위에서 아래로 코드를 읽으며 요청 URL과 일치하는 첫 번째 라우터를 실행합니다.

* **주의할 점**: 고정 경로(`/posts/search`)는 동적 경로 매개변수(`/posts/{post_id}`)보다 **반드시 위쪽에 작성**해야 합니다.
* **이유**: `/posts/{post_id}`가 위에 있으면, 클라이언트가 `/posts/search`를 호출했을 때 `"search"`라는 문자열을 `post_id: int`에 억지로 넣으려다 `422 Validation Error`가 발생합니다.

```python
# 1. 고정 경로가 먼저 와야 함 (O)
@app.get("/posts/search")
def search_post_handler(q: str = Query(min_length=2)): ...

# 2. 변수 경로가 나중에 와야 함 (O)
@app.get("/posts/{post_id}")
def get_post_handler(post_id: int = Path(ge=1)): ...
```

---

## 4. Pydantic 데이터 검증 및 `PATCH` 부분 수정 설계

### ① 목적별 스키마 분리
* **응답용 (`PostResponse`)**: DB 모델에서 민감한 정보를 제외하고 지정된 필드만 추려 JSON으로 직렬화합니다.
* **생성용 (`CreatePostRequest`)**: 필수 입력값과 `Field(examples=[...])`를 통해 API 문서 예시를 제공합니다.
* **수정용 (`UpdatePostRequest`)**: `PATCH`는 리소스의 **일부 필드만 선택적으로 수정**하므로 모든 필드에 기본값 `None`을 부여합니다.

```python
class UpdatePostRequest(BaseModel):
    title: str | None = None    # 제목을 안 보내면 None으로 처리 (기존 제목 유지)
    content: str | None = None  # 본문을 안 보내면 None으로 처리 (기존 본문 유지)
```

### ② 파이썬 매개변수 순서 규칙과 `Body()`
파이썬 문법상 **기본값이 없는 매개변수**는 **기본값이 있는 매개변수** 뒤에 올 수 없습니다.
* `post_id: int = Path(ge=1)`에는 기본값(`Path(...)`)이 있으므로, 뒤에 오는 `body`에도 `Body()`를 명시해 문법 오류를 방지합니다.

```python
def update_post_handler(
    post_id: int = Path(ge=1),
    body: UpdatePostRequest = Body(),  # 기본값을 명시하여 매개변수 순서 유지
    session=Depends(get_session),
): ...
```

---

## 5. HTTP 상태 코드 (Status Code) 설계 요약

| HTTP 메서드 | 작업 내용 | 상태 코드 | 의미 |
| :--- | :--- | :--- | :--- |
| `GET` | 조회 / 검색 | `200 OK` | 요청 성공 및 데이터 반환 (기본값) |
| `POST` | 새 게시물 생성 | `201 Created` | 새로운 리소스 생성 성공 |
| `PATCH` | 게시물 일부 수정 | `200 OK` | 수정 성공 및 변경된 데이터 반환 |
| `DELETE` | 게시물 삭제 | `204 No Content` | 삭제 성공, 돌려줄 응답 본문(Body) 없음 |
| 공통 | 잘못된 ID 조회/수정/삭제 | `404 Not Found` | 해당 ID의 리소스가 DB에 존재하지 않음 |