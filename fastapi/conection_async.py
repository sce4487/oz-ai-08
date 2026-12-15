# ==============================================================================
# [connection_async.py] SQLAlchemy 비동기 전용 DB 연결 설정 파일
# ==============================================================================
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

# 1. 데이터베이스 주소(URL) 설정
# - sqlite+aiosqlite : SQLite를 비동기 드라이버(aiosqlite)로 사용하겠다는 뜻
# - ///./app.db      : 현재 프로젝트 폴더(./)에 파일 형식으로 저장
DATABASE_URL = "sqlite+aiosqlite:///./app.db"

# 2. 비동기 전용 엔진(Engine) 생성: DB와 직접 소통하는 핵심 통로 객체
async_engine = create_async_engine(
    DATABASE_URL,
    echo=True,  # 실행되는 실제 SQL 쿼리문을 터미널에 출력 (디버깅/학습용)
)

# 3. 비동기 전용 세션 팩토리 생성: 필요할 때마다 새로운 DB 작업 공간(Session)을 찍어내는 공장
AsyncSessionFactory = async_sessionmaker(
    bind=async_engine,       # 위에서 만든 비동기 엔진(async_engine)과 연결 (기존 engine 오타 수정)
    autoflush=False,         # 쿼리 실행 전 변경사항 자동 임시 반영 끄기 (직접 제어)
    autocommit=False,        # 자동 저장 끄기 -> 반드시 await session.commit() 호출 필요
    expire_on_commit=False,  # commit() 이후에도 객체 속성값을 유지 (API 응답 반환 시 필수!)
)

# 4. DB 세션 의존성 주입(DI)용 비동기 제너레이터 함수
# - yield: '양보하다' -> 열린 세션을 API 핸들러에 빌려주고, 응답이 끝나면 자동으로 닫아줌
# - 세션을 제대로 닫지 않으면 DB 연결 누수(Connection Leak)가 발생하므로 async with로 안전하게 관리
async def get_async_session():
    async with AsyncSessionFactory() as session:  # 비동기 컨텍스트 매니저(async with) 사용 필수
        yield session