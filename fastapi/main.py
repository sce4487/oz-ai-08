# ==============================================================================
# [main.py] FastAPI 웹 서버 및 게시판 CRUD API 엔드포인트 정의 파일
# 역할: 클라이언트의 HTTP 요청(GET, POST, PATCH, DELETE)을 받아 DB를 조작하고 JSON으로 응답합니다.
# ==============================================================================

import anyio                                # 비동기 I/O 유틸리티 (스레드풀 리미터 설정 등에 사용)
from contextlib import asynccontextmanager  # 서버 시작/종료 시점(Lifespan) 관리용 컨텍스트 매니저

import time                                 # 이메일 전송 시 지연 시간(sleep) 테스트용 표준 모듈
from datetime import datetime                 # 생성 시각(created_at) 날짜/시간 자료형 정의용

# FastAPI 핵심 기능 임포트
# - FastAPI        : 웹 애플리케이션 본체
# - Path           : URL 경로에 포함된 변수 검증 (예: /posts/{post_id})
# - Query          : URL 물음표(?) 뒤 검색어 파라미터 검증 (예: /posts/search?q=파이썬)
# - Body           : HTTP 요청 본문(JSON) 데이터 처리
# - HTTPException  : 에러 발생 시 상태 코드(404 등)와 에러 메시지를 반환하는 예외 객체
# - Depends        : 의존성 주입(DI) 도구 (get_async_session 등을 자동으로 실행해 결과 전달)
# - BackgroundTasks: API 응답을 먼저 보낸 뒤 백그라운드에서 후속 작업(이메일 발송 등)을 처리하는 도구
from fastapi import FastAPI, Path, Query, Body, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field         # 입출력 데이터 형식(타입) 검증 및 JSON 직렬화 라이브러리
from sqlalchemy import select, or_          # SQLAlchemy 쿼리 작성(SELECT) 및 OR 조건 결합 도구

from connection import get_session          # [동기] SessionFactory를 직접 쓰지 않고 안전하게 세션을 열고 닫는 공급 함수
from connection_async import get_async_session  # [비동기] 비동기 DB 세션 공급 함수
from model import Post                      # model.py에서 정의한 Post 테이블 모델 클래스

# [학습 메모]
# - routing(라우팅): 길 찾기 -> 클라이언트의 요청(URL + HTTP 메서드)을 어떤 파이썬 함수에서 처리할지 연결하는 것
#
# - API 기본 처리 흐름:
#   1. session 생성 (Depends(get_async_session)으로 자동 처리)
#   2. query 작성   (select(...) 등)
#   3. query 실행   (await session.execute(stmt))
#   4. session 종료 (async with 문 덕분에 응답 완료 시 자동 종료)
#   5. 응답 처리    (데이터 검증 및 예외 처리)
#   6. 결과 반환    (return)


# ==============================================================================
# 1. 응답 데이터 규격 (Response Schema) & 서버 수명주기 (Lifespan)
# ==============================================================================
# 클라이언트에 게시물 데이터를 돌려줄 때 어떤 필드와 타입으로 보낼지 정의하는 설계도
class PostResponse(BaseModel):
    id: int                # 게시물 고유 번호
    title: str             # 게시물 제목
    content: str           # 게시물 본문 내용
    created_at: datetime   # 작성 일시 (자동으로 ISO 날짜 문자열로 변환됨)


@asynccontextmanager
async def lifespan(_):  # FastAPI가 app 객체를 넘겨주지만, 함수 내부에서 쓰지 않을 때 "_" 사용 (lifespan 규칙)
    # [yield 위] 서버가 시작하자마자 해야 될 작업
    limiter = anyio.to_thread.current_default_thread_limiter()
    limiter.total_tokens = 200  # limiter 스레드풀 개수 관리
    yield
    # [yield 아래] 서버가 종료되기 직전에 해야 될 작업


# FastAPI 앱 인스턴스 생성 (Swagger UI 문서 상단에 표시될 제목 설정)
app = FastAPI(title="Moonjy Blog", lifespan=lifespan)


# ==============================================================================
# 2. 전체 게시물 조회 API (Read - All)
# ==============================================================================
@app.get(
    "/posts",
    summary="전체 게시물 조회 API",
    response_model=list[PostResponse],  # 응답 결과가 PostResponse 객체 여러 개가 담긴 리스트임을 명시
)
async def get_posts_handler(
    # 의존성 주입(DI): 요청이 들어오면 FastAPI가 get_async_session()을 먼저 실행해 열린 session을 넣어줌
    session=Depends(get_async_session),
):
    # 1) SELECT * FROM posts 쿼리문 작성
    #    - 변수 할당만 한 상태여서 아직 I/O 개념이 없음 -> await (X)
    stmt = select(Post)

    # 2) DB에 쿼리 실행
    #    - 실제 DB I/O가 발생하여 데이터를 조회한 뒤 결과를 result에 담음 -> await (O)
    result = await session.execute(stmt)

    # 3) 결과 데이터 가공 (가로: .scalars()로 Post 객체 알맹이 추출 / 세로: .all()로 전체 리스트 수집)
    #    - result가 이미 가져온 데이터를 메모리에서 가공만 하므로 I/O 발생 안 함 -> await (X)
    posts = result.scalars().all()

    # 4) 조회된 Post 객체 리스트 반환 (Pydantic이 자동으로 JSON 변환)
    return posts


# ==============================================================================
# 3. 게시물 검색 API (Read - Search)
# [주의] 경로 충돌 방지를 위해 반드시 `/posts/{post_id}` 라우터보다 위에 작성해야 합니다!
#        (아래에 있으면 "search"라는 글자를 post_id 숫자로 인식하려다 에러가 발생함)
# ==============================================================================
@app.get(
    "/posts/search",
    summary="게시물 검색 API",
    response_model=list[PostResponse],
)
async def search_post_handler(
    q: str = Query(min_length=2),  # 쿼리 파라미터 `?q=검색어` 받기 (최소 2글자 이상 입력 강제)
    session=Depends(get_async_session),
):
    # 제목(title)에 q가 포함되어 있거나(OR) 본문(content)에 q가 포함된 게시물 조회
    stmt = select(Post).where(
        or_(
            Post.title.contains(q),    # SQL의 `title LIKE '%q%'` 와 동일
            Post.content.contains(q),  # SQL의 `content LIKE '%q%'` 와 동일
        )
    )
    result = await session.execute(stmt)
    posts = result.scalars().all()
    return posts


# ==============================================================================
# 4. 상세 게시물 조회 API (Read - One)
# ==============================================================================
@app.get(
    "/posts/{post_id}",
    summary="상세 게시물 조회 API",
    response_model=PostResponse,  # 단건 조회이므로 리스트가 아닌 PostResponse 단일 객체 반환
)
async def get_post_handler(
    post_id: int = Path(ge=1),    # URL 경로의 {post_id}를 정수로 받으며, 1 이상(ge: Greater than or Equal)만 허용
    session=Depends(get_async_session),
):
    stmt = select(Post).where(Post.id == post_id)  # WHERE id = post_id 조건으로 특정 글 1개 조회
    result = await session.execute(stmt)
    post: Post | None = result.scalar()            # 첫 번째 행의 첫 번째 알맹이(Post 객체) 1개만 꺼냄 (없으면 None)

    # 조회된 게시물이 DB에 없는 경우 404 Not Found 에러 응답 반환
    if post is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 게시물입니다",
        )
    return post


# ==============================================================================
# 5. 새로운 게시물 생성 API (Create)
# ==============================================================================
# 클라이언트가 게시물을 생성할 때 보내야 하는 요청 본문(Request Body) 규격
class CreatePostRequest(BaseModel):
    title: str = Field(examples=["Python"])               # Swagger 문서에 표시될 입력 예시
    content: str = Field(examples=["Python 배우기"])


# 게시물 작성 후 백그라운드에서 실행할 이메일 알림 함수 (예시용)
def send_email(email_list: list[str]):
    for email in email_list:
        time.sleep(3)  # 이메일 발송에 3초가 걸린다고 가정
        print(f"{email}에게 새로운 이메일이 전송되었습니다.")


@app.post(
    "/posts",
    summary="새로운 게시물 생성 API",
    response_model=PostResponse,  # 응답 시 지정된 필드만 추려서 반환 (불필요한 필드 제거 및 형식 검증)
    status_code=201,              # 201 Created: 새 리소스 생성이 성공했음을 나타내는 표준 HTTP 상태 코드
)
async def create_new_post_handler(
    body: CreatePostRequest,            # 클라이언트가 보낸 JSON 본문을 CreatePostRequest 객체로 검증해 받음
    background_tasks: BackgroundTasks,  # 응답 반환 후 뒤에서 가벼운 작업(이메일 발송 등)을 처리할 작업 큐 주입
    session=Depends(get_async_session),
):
    # 1) 파이썬 Post 모델 객체 생성
    new_post = Post(title=body.title, content=body.content)

    # 2) 세션에 새 객체 등록 (INSERT 대기 상태)
    #    - 메모리 상의 작업이므로 I/O 없음 -> await 불필요
    session.add(new_post)

    # 3) 실제 DB에 영구 저장 (INSERT 실행 및 id, created_at 채워짐)
    #    - 메모리에서 추가된 내용을 DB로 전송하고, 저장된 것을 확인해야 반환하므로 -> await 필요
    await session.commit()

    # 4) 이메일 전송(총 9초 소요)을 사용자가 기다리지 않도록 백그라운드 작업으로 예약
    #    - 백그라운드 작업에는 비동기(await) 적용 안 함
    background_tasks.add_task(
        send_email, ["alex@e.com", "bob@e.com", "chris@e.com"]
    )

    # 5) 이메일 발송 완료를 기다리지 않고 생성된 게시물 정보를 즉시 응답
    return new_post

# [비동기 & await 핵심 정리]
# - await : 대기한다, 일시정지한다, 정지했다가 다시 돌아온다.
# - await는 처리 결과 순서에 따라 다음 절차를 진행하는 것이므로 background 작업에는 적용하지 않는다.
# - 비동기 : 단일 요청의 API 응답 시간이 단축되는 것이 아니라, 전체 처리량(Throughput)이 늘어나는 것!


# ==============================================================================
# 6. 게시물 일부 수정 API (Update - PATCH)
# ==============================================================================
# PATCH는 리소스의 '일부'만 수정할 때 사용합니다.
# 제목만 수정하거나 본문만 수정할 수 있도록 기본값을 None으로 설정해 선택적(Optional) 필드로 만듭니다.
class UpdatePostRequest(BaseModel):
    title: str | None = None    # 문자열 또는 None 허용 (안 보내면 기본값 None)
    content: str | None = None  # 문자열 또는 None 허용 (안 보내면 기본값 None)


@app.patch(
    "/posts/{post_id}",
    summary="게시물 수정 API",
    response_model=PostResponse,
)
async def update_post_handler(
    post_id: int = Path(ge=1),          # 수정할 게시물 ID (1 이상의 양수만 허용)
    body: UpdatePostRequest = Body(),   # 기본값이 없는 매개변수가 기본값 있는 매개변수(post_id) 뒤에 오므로 Body() 명시
    session=Depends(get_async_session),
):
    # 1) 수정하려는 게시물이 실제로 존재하는지 먼저 조회 (DB I/O -> await 필요)
    stmt = select(Post).where(Post.id == post_id)
    result = await session.execute(stmt)
    post = result.scalar()

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 게시물입니다",
        )

    # 2) 클라이언트가 보낸 값(None이 아닌 필드)만 골라서 기존 객체 속성 덮어쓰기
    if body.title is not None:
        post.title = body.title
    if body.content is not None:
        post.content = body.content

    # [참고] DB에서 조회한 post 객체는 이미 session이 변경 사항을 추적(Dirty Checking)하고 있으므로
    # session.add(post)를 다시 호출할 필요 없이 바로 commit()만 하면 UPDATE 쿼리가 실행됩니다.
    await session.commit()  # 변경 사항 DB 반영 -> await 필요
    return post


# ==============================================================================
# 7. 게시물 삭제 API (Delete)
# ==============================================================================
@app.delete(
    "/posts/{post_id}",
    summary="게시물 삭제 API",
    status_code=204,  # 204 No Content: 요청은 성공했으나 돌려줄 응답 본문(Body) 데이터가 없음을 의미
)
async def delete_post_handler(
    post_id: int = Path(ge=1),
    session=Depends(get_async_session),
):
    # 1) 삭제할 게시물이 DB에 존재하는지 먼저 조회 (DB I/O -> await 필요)
    stmt = select(Post).where(Post.id == post_id)
    result = await session.execute(stmt)
    post = result.scalar()

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 게시물입니다",
        )

    # 2) 세션에서 해당 객체 삭제 표시 후 DB에 최종 반영 (DELETE 쿼리 실행)
    #    - 비동기 delete()는 DB에 삭제 예정 마킹 후 연관 객체 삭제 처리(Cascade 등)를 위해 I/O가 필요함
    #    - 연관된 데이터가 많을 수 있어 생성(add)보다 처리하기 복잡하므로 await 필수!
    await session.delete(post)
    await session.commit()