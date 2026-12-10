import anyio
from contextlib import asynccontextmanager

import time
from datetime import datetime

from fastapi import FastAPI, Path, Query, Body, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy import select, or_

from connection import get_session
from model import Post

# app = FastAPI()

# # routing: 길 찾기 (웹: 요청이 들어왔을대, 그 요청을 어떤 함수에서 처리할지 결정하는 것 )
# # GET / 요청 -> root_handler() 호출

# API 기본 설계
# 1. session 생성
# 2. query 작성
# 3. query 실행
# 4. session 종료 -> 자주 까먹음, 누락되도 별 문제 없도록하는 파이썬 문법 사용
# 5. 응답 처리
# 6. 결과 반환

# 게시물 응답 데이터 형식
class PostResponse(BaseModel):
    id: int
    title: str
    content: str
    created_at: datetime

app = FastAPI(title="Moonjy Blog")

@app.get("/posts", 
        summary = "전체 게시물 조회 API",
        response_model=list[PostResponse]
        )
def get_posts_handler(
    # 의존성 주입 (Dependency Injection, DI)
    session = Depends(get_session)      #장점: get_session에게 세션만드는 전문성을 주고 
):
    # with SessionFactory() as session:
    stmt = select(Post)         # 진짜 중요한 코드에 집중할수있도록 해줌 (적은양의 코드로 효율적인 코딩)
    result = session.execute(stmt)
    posts = result.scalars().all()
    return posts


@app.get(
    "/posts/search",
    summary="게시물 검색 API",
    response_model=list[PostResponse]
)
def search_post_handler(
    q: str = Query(min_length=2),
    session = Depends(get_session)
):
    stmt = select(Post).where(
        or_ (   # or_ 안에 조건 중 하나라도 만족하면 True
            Post.title.contains(q), # contains(q): 포함 확인
            Post.content.contains(q),
            )
    )
    result = session.execute(stmt)
    posts = result.scalars().all()
    return posts

# GET /posts/1
# 경로 매개변수 (path parameter: {})
@app.get("/posts/{post_id}",
        summary="상세 게시물 조회 API",
        response_model=PostResponse,
)
def get_post_handler(
    post_id: int = Path(ge=1), #1이상
    session = Depends(get_session)
    ):
    stmt = select(Post).where(Post.id == post_id)   
    result = session.execute(stmt)
    post: Post | None = result.scalar()
    # session.close() # with문이 자동으로 닫아주므로 주석 처리

    if post is None:
        raise HTTPException(
                status_code=404,
                detail="존재하지 않는 게시물입니다"
            )
    return post

# 요청 본문 (request body)
# 게시물 생성 데이터 형식
class CreatePostRequest(BaseModel):
    title: str = Field(examples=["Python"])
    content: str = Field(examples=["Python 배우기"])

def send_email(email_list):
    for email in email_list:
        time.sleep(3)
        print(f"{email}에게 새로운 이메일이 전송되었습니다.")

@app.post(
    "/posts",
    summary="새로운 게시물 생성 API",
    response_model=PostResponse, #누락된 값은 찾아주고, 불필요한 값은 제거
    status_code=201,    #성공상태 반영(200), 더 정확한 상태로는 생성 성공! 상태를 의미하는 201
)
def create_new_post_handler(
    body: CreatePostRequest,
    background_tasks: BackgroundTasks,
    session = Depends(get_session),
):
    new_post = Post(title=body.title, content=body.content)
    session.add(new_post)
    session.commit()

    background_tasks.add_task(
        send_email, ["alex@e.com", "bob@e.com", "chris@e.com"]
    )
    return new_post

# patch이기 때문에 일부 수정만 함. basemodel이기 때문에 일부수정 내용을 받게되면 수정을 하지 않는 부분은 missinginfo처리 될 수 있으므로
# title: str이 아닌 str | None = None으로 하여 옵셔널값으로 설정해줄 수 있음 (none 허용 설정)
# optiona -> 값을 안보내도 ok -> 기본값을 none으로 채워넣기

class UpdatePostRequest(BaseModel):
    title: str | None = None
    content: str | None = None

@app.patch(
    "/posts/{post_id}",
    summary="게시물 수정 API",
    response_model=PostResponse
)
def update_post_handler(
    # body: UpdatePostRequest         # 매개변수 기본값이 없다면 기본값을 넣어준 매개변수 앞에 위치해야함
    post_id: int = Path(ge=-1),
    body: UpdatePostRequest = Body(),   #위치 순서를 변경하고싶지 않다면, body에게도 기본값을 설정해준것. 
    session = Depends(get_session)
):
    stmt = select(Post).where(Post.id == post_id)
    result = session.execute(stmt)
    post = result.scalar()
    if post is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 게시물입니다"
        )

    if body.title is not None:
        post.title = body.title
    if body.content is not None:
        post.content = body.content

    # session.add(post) --> 수정할때는 .add를 안 해도 됨 이유: 이미 session이 post를 알고 있음 디비에서 가져옴
    session.commit()
    return post

@app.delete(
    "/posts/{post_id}",
    summary="게시물 삭제 API",
    status_code=204,            #상태: 성공 (200번대). 상세상태: 삭제성공 (204): 결과: 응답 데이터 없음
)
def delete_post_handler(
    post_id: int = Path(ge=1),
    session = Depends(get_session)
):
    stmt = select(Post).where(Post.id == post_id)
    result = session.execute(stmt)
    post = result.scalar()
    if post is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 게시물입니다"
        )
    session.delete(post)    #세션에다 포스트를 삭제하고
    session.commit()        #해당 삭제 내역을 디비에 반영한다