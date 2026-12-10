# 테이블에 연결시킬 클래스 정의
# -> SQL 직접 작성하지 않고, 전부 클래스로 처리
from datetime import datetime

from sqlalchemy import String, Text, Integer, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# SQLAlchemy의 DeclarativeBase를 상속받아, ORM 테이블 정의에 사용할 최상위 부모 클래스를 정의
# SQL 테이블 생성 -> DeclarativeBase 클래스 정의 -> SQLAlchemy가 알아서 SQL로 변환
class Base(DeclarativeBase):
    pass

# 게시물 데이터를 관리하는 클래스/테이블
class Post(Base):
    __tablename__ = "posts"  # 테이블 이름 지정

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 기본키(PK), 자동 증가
    title: Mapped[str] = mapped_column(String(100), nullable=False)  # 제목, 최대 100자, 비어 있을 수 없음
    content: Mapped[str] = mapped_column(Text, nullable=False)  # 내용, 비어 있을 수 없음
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())  # 생성 시각, 비어 있을 수 없음