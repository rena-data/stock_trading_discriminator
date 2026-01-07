"""
데이터베이스 초기화 스크립트

개발 환경: SQLite (파일 기반, 간단)
운영 환경: PostgreSQL (고성능, 확장성)

사용법:
    # SQLite (개발)
    python src/database/db_setup.py --db sqlite

    # PostgreSQL (운영)
    python src/database/db_setup.py --db postgresql
"""

import argparse
import sys
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 상위 디렉토리 import
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.database.models import Base, create_all_tables


def create_sqlite_engine(db_path: str = "data/stock_trading.db"):
    """
    SQLite 엔진 생성 (개발용)

    Args:
        db_path: 데이터베이스 파일 경로

    Returns:
        SQLAlchemy Engine
    """
    # data 디렉토리 생성
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    db_url = f"sqlite:///{db_path}"
    print(f"📦 SQLite 데이터베이스 생성: {db_path}")

    engine = create_engine(db_url, echo=False)
    return engine


def create_postgresql_engine(
    host: str = "localhost",
    port: int = 5432,
    user: str = "postgres",
    password: str = "postgres",
    database: str = "stock_trading_db"
):
    """
    PostgreSQL 엔진 생성 (운영용)

    Args:
        host: 데이터베이스 호스트
        port: 포트 번호
        user: 사용자명
        password: 비밀번호
        database: 데이터베이스명

    Returns:
        SQLAlchemy Engine
    """
    db_url = f"postgresql://{user}:{password}@{host}:{port}/{database}"
    print(f"🐘 PostgreSQL 연결: {host}:{port}/{database}")

    try:
        engine = create_engine(db_url, echo=False)
        # 연결 테스트
        with engine.connect() as conn:
            print("✅ PostgreSQL 연결 성공")
        return engine
    except Exception as e:
        print(f"❌ PostgreSQL 연결 실패: {str(e)}")
        print("\n💡 해결 방법:")
        print("1. PostgreSQL 서비스 시작: brew services start postgresql@14")
        print("2. 데이터베이스 생성: createdb stock_trading_db")
        print("3. 사용자/비밀번호 확인")
        sys.exit(1)


def get_engine(db_type: str = "sqlite"):
    """
    데이터베이스 타입에 따라 엔진 반환

    Args:
        db_type: 'sqlite' 또는 'postgresql'

    Returns:
        SQLAlchemy Engine
    """
    if db_type == "sqlite":
        return create_sqlite_engine()
    elif db_type == "postgresql":
        return create_postgresql_engine()
    else:
        raise ValueError(f"지원하지 않는 DB 타입: {db_type}")


def initialize_database(db_type: str = "sqlite", drop_existing: bool = False):
    """
    데이터베이스 초기화

    Args:
        db_type: 데이터베이스 타입
        drop_existing: 기존 테이블 삭제 여부
    """
    print(f"\n{'='*60}")
    print(f"  🚀 데이터베이스 초기화 시작 (타입: {db_type.upper()})")
    print(f"{'='*60}\n")

    # 엔진 생성
    engine = get_engine(db_type)

    # 기존 테이블 삭제 (옵션)
    if drop_existing:
        print("⚠️  기존 테이블 삭제 중...")
        Base.metadata.drop_all(engine)
        print("✅ 기존 테이블 삭제 완료\n")

    # 새 테이블 생성
    print("📋 테이블 생성 중...")
    create_all_tables(engine)

    # 테이블 목록 확인
    print("\n📊 생성된 테이블 목록:")
    for table_name in Base.metadata.tables.keys():
        print(f"  ✓ {table_name}")

    print(f"\n{'='*60}")
    print(f"  ✅ 데이터베이스 초기화 완료!")
    print(f"{'='*60}\n")

    return engine


def get_session(db_type: str = "sqlite"):
    """
    데이터베이스 세션 생성

    Args:
        db_type: 데이터베이스 타입

    Returns:
        SQLAlchemy Session
    """
    engine = get_engine(db_type)
    Session = sessionmaker(bind=engine)
    return Session()


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description="데이터베이스 초기화 스크립트")
    parser.add_argument(
        "--db",
        type=str,
        default="sqlite",
        choices=["sqlite", "postgresql"],
        help="데이터베이스 타입 (기본: sqlite)"
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="기존 테이블 삭제 후 재생성"
    )

    args = parser.parse_args()

    # 데이터베이스 초기화
    initialize_database(db_type=args.db, drop_existing=args.drop)

    # 사용 예시 출력
    print("\n💡 사용 예시:")
    print("```python")
    print("from src.database.db_setup import get_session")
    print("from src.database.models import KRStock")
    print()
    print(f"# 세션 생성 ({args.db})")
    print(f"session = get_session(db_type='{args.db}')")
    print()
    print("# 데이터 조회")
    print("stocks = session.query(KRStock).filter_by(ticker='005930').all()")
    print("for stock in stocks:")
    print("    print(stock)")
    print()
    print("# 세션 종료")
    print("session.close()")
    print("```\n")


if __name__ == "__main__":
    main()
