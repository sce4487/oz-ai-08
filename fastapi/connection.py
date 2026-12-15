# ==============================================================================
# [connection.py] FastAPI <-> SQLAlchemy <-> 데이터베이스(SQLite) 연결 설정 파일
# 역할: DB와 연결할 통로(Engine)를 만들고, 작업 공간(Session)을 안전하게 생성/반납합니다.
# ==============================================================================

from sqlalchemy import create_engine      # 실제 DB와 물리적인 연결을 맺어주는 엔진 생성 함수
from sqlalchemy.orm import sessionmaker   # DB 작업 공간(Session)을 찍어내는 공장(Factory) 생성 도구

# 1. 데이터베이스 주소(URL) 설정
# - "sqlite:///./app.db" : 현재 프로젝트 폴더(./)에 'app.db'라는 SQLite 파일 DB를 사용하겠다는 뜻
DATABASE_URL = "sqlite:///./app.db"

# 2. 엔진(Engine) 생성: DB와 직접 소통하는 핵심 통로 객체
engine = create_engine(
    DATABASE_URL,
    echo=True,    # 실행되는 실제 SQL 쿼리문(SELECT, INSERT 등)을 터미널 로그에 출력 (학습/디버깅용)
    future=True,  # SQLAlchemy 2.0 최신 문법 스타일을 사용하도록 설정
)

# 3. 세션 팩토리(SessionFactory) 생성: 필요할 때마다 새로운 DB 작업 공간(Session)을 찍어내는 공장
SessionFactory = sessionmaker(
    bind=engine,             # 이 공장에서 만든 세션들이 위에서 만든 engine(app.db)을 바라보도록 연결
    autoflush=False,         # 쿼리 실행 전 변경사항을 DB에 자동 임시 반영(flush)하지 않음 (직접 제어)
    autocommit=False,        # 데이터를 추가/수정/삭제할 때 자동 저장하지 않음 -> 반드시 session.commit() 호출 필요
    expire_on_commit=False,  # commit() 이후에도 파이썬 객체(post 등)의 속성값을 만료시키지 않고 유지 (API 응답 반환 시 필수!)
)

# 4. DB 세션 **의존성** 주입(Dependency Injection)용 함수
# - FastAPI 라우터에서 `session = Depends(get_session)` 형태로 호출됩니다.
# - 컨텍스트 매니저(with) + 제너레이터(yield)를 조합해 세션을 열고 닫는 과정을 자동화합니다.
def get_session():
    with SessionFactory() as session:  # [진입 __enter__] 요청이 들어오면 새 DB 세션을 엽니다.
        yield session                  # [전달] 열린 세션을 API 핸들러 함수에 빌려줍니다. (여기서 잠시 대기)
                                       # [종료 __exit__] API 응답이 끝나거나 중간에 에러가 나도 블록을 빠져나오며 자동으로 session.close() 실행!
# yield 양보하다

# 의존성 주입(Dependency Injection, DI) 패턴: 함수의 실행에 필요한 객체를 외부에서 주입받는 설계 방식 / 분업화
# 의존성 관리 실패 -> 세션을 열고 닫는 과정이 꼬여서 DB 연결 누수(Connection Leak)가 발생할 수 있음
# 연결 누수(Connection Leak): DB 연결을 열어둔 채로 닫지 않아 다른 요청이 DB에 연결할 수 없는 상태가 되는 문제