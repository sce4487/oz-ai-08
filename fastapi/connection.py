# FasAPI -> SQLAlchemy -> Database connection
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 데이터베이스 연결을 위한 세션 팩토리 생성
DATABASE_URL = "sqlite:///./app.db"

# 엔진: 데이터베이스를 조작하기 위한 연결, 관리하는 객체
engine = create_engine(DATABASE_URL, echo=True, future=True)

# 세션 팩토리
SessionFactory = sessionmaker(
    bind=engine,
    autoflush=False,    
    autocommit=False,
    expire_on_commit=False,
)
# FastAPI의 Depends(get_session)에서 호출되는 의존성 주입용 함수
# API 요청이 들어올 때마다 SessionFactory()로 새 세션을 열어 yield로 전달하고, 요청 처리가 끝나면(finally) session.close()로 안전하게 연결을 닫음
# DB 세션 관리(생성/삭제) 함수
def get_session():
    with SessionFactory() as session:
        yield session