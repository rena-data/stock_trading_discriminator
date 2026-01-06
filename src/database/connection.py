"""
데이터베이스 연결 관리

PostgreSQL 연결 및 세션 관리를 담당합니다.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from dotenv import load_dotenv
import logging

from .models import Base, create_all_tables

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 환경 변수 로드
load_dotenv()


class DatabaseConnection:
    """데이터베이스 연결 클래스"""

    def __init__(self):
        """초기화 및 연결 정보 로드"""
        self.host = os.getenv('DB_HOST', 'localhost')
        self.port = os.getenv('DB_PORT', '5432')
        self.database = os.getenv('DB_NAME', 'stock_trading')
        self.user = os.getenv('DB_USER', 'postgres')
        self.password = os.getenv('DB_PASSWORD', '')

        self.engine = None
        self.session_factory = None
        self.Session = None

    def get_connection_string(self):
        """PostgreSQL 연결 문자열 생성"""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

    def connect(self, echo=False):
        """
        데이터베이스 연결

        Args:
            echo: SQL 쿼리 로그 출력 여부

        Returns:
            SQLAlchemy Engine
        """
        try:
            connection_string = self.get_connection_string()
            self.engine = create_engine(
                connection_string,
                echo=echo,
                pool_size=10,  # 연결 풀 크기
                max_overflow=20,  # 최대 추가 연결
                pool_pre_ping=True,  # 연결 상태 확인
                pool_recycle=3600,  # 1시간마다 연결 재사용
            )

            # 세션 팩토리 생성
            self.session_factory = sessionmaker(bind=self.engine)
            self.Session = scoped_session(self.session_factory)

            logger.info(f"✅ 데이터베이스 연결 성공: {self.host}:{self.port}/{self.database}")
            return self.engine

        except Exception as e:
            logger.error(f"❌ 데이터베이스 연결 실패: {str(e)}")
            raise

    def create_tables(self):
        """모든 테이블 생성"""
        if self.engine is None:
            raise RuntimeError("먼저 connect()를 호출하세요")

        try:
            create_all_tables(self.engine)
            logger.info("✅ 테이블 생성 완료")
        except Exception as e:
            logger.error(f"❌ 테이블 생성 실패: {str(e)}")
            raise

    def get_session(self):
        """
        새로운 세션 반환

        사용 예시:
            with db.get_session() as session:
                results = session.query(USStock).all()
        """
        if self.Session is None:
            raise RuntimeError("먼저 connect()를 호출하세요")

        return self.Session()

    def close(self):
        """연결 종료"""
        if self.Session:
            self.Session.remove()
        if self.engine:
            self.engine.dispose()
            logger.info("✅ 데이터베이스 연결 종료")

    def test_connection(self):
        """연결 테스트"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute("SELECT 1")
                logger.info("✅ 연결 테스트 성공")
                return True
        except Exception as e:
            logger.error(f"❌ 연결 테스트 실패: {str(e)}")
            return False


# === 전역 데이터베이스 인스턴스 ===
db = DatabaseConnection()


# === 데이터 삽입/조회 유틸리티 함수 ===

def bulk_insert_us_stocks(session, data_list):
    """
    미국 주식 데이터 대량 삽입

    Args:
        session: SQLAlchemy Session
        data_list: dict 리스트 [{'ticker': 'AAPL', 'date': '2025-01-01', ...}, ...]

    Returns:
        삽입된 레코드 수
    """
    from .models import USStock

    try:
        # dict를 ORM 객체로 변환
        objects = [USStock(**data) for data in data_list]

        # 대량 삽입
        session.bulk_save_objects(objects)
        session.commit()

        logger.info(f"✅ {len(objects)}개 미국 주식 데이터 삽입 완료")
        return len(objects)

    except Exception as e:
        session.rollback()
        logger.error(f"❌ 데이터 삽입 실패: {str(e)}")
        raise


def bulk_insert_kr_stocks(session, data_list):
    """
    한국 주식 데이터 대량 삽입

    Args:
        session: SQLAlchemy Session
        data_list: dict 리스트

    Returns:
        삽입된 레코드 수
    """
    from .models import KRStock

    try:
        objects = [KRStock(**data) for data in data_list]
        session.bulk_save_objects(objects)
        session.commit()

        logger.info(f"✅ {len(objects)}개 한국 주식 데이터 삽입 완료")
        return len(objects)

    except Exception as e:
        session.rollback()
        logger.error(f"❌ 데이터 삽입 실패: {str(e)}")
        raise


def bulk_insert_kr_trading_values(session, data_list):
    """
    한국 투자자별 매매 데이터 대량 삽입

    Args:
        session: SQLAlchemy Session
        data_list: dict 리스트

    Returns:
        삽입된 레코드 수
    """
    from .models import KRTradingValue

    try:
        objects = [KRTradingValue(**data) for data in data_list]
        session.bulk_save_objects(objects)
        session.commit()

        logger.info(f"✅ {len(objects)}개 투자자별 매매 데이터 삽입 완료")
        return len(objects)

    except Exception as e:
        session.rollback()
        logger.error(f"❌ 데이터 삽입 실패: {str(e)}")
        raise


def get_latest_date(session, model, ticker=None):
    """
    특정 종목의 최신 데이터 날짜 조회

    Args:
        session: SQLAlchemy Session
        model: USStock, KRStock 등
        ticker: 종목 코드 (None이면 전체)

    Returns:
        최신 날짜 또는 None
    """
    from sqlalchemy import func

    try:
        query = session.query(func.max(model.date))

        if ticker:
            query = query.filter(model.ticker == ticker)

        latest_date = query.scalar()
        return latest_date

    except Exception as e:
        logger.error(f"❌ 최신 날짜 조회 실패: {str(e)}")
        return None


def main():
    """테스트용 메인 함수"""
    print("=== 데이터베이스 연결 테스트 ===\n")

    # 1. 연결
    db.connect(echo=True)

    # 2. 연결 테스트
    db.test_connection()

    # 3. 테이블 생성
    db.create_tables()

    # 4. 테스트 데이터 삽입
    print("\n=== 테스트 데이터 삽입 ===")

    session = db.get_session()

    # 미국 주식 샘플 데이터
    us_sample = [
        {
            'ticker': 'AAPL',
            'date': '2025-01-06',
            'open': 180.0,
            'high': 185.0,
            'low': 179.0,
            'close': 184.0,
            'volume': 50000000,
            'adj_close': 184.0,
        }
    ]

    try:
        bulk_insert_us_stocks(session, us_sample)
    except Exception as e:
        print(f"중복 데이터 또는 오류: {e}")

    # 5. 데이터 조회
    from .models import USStock
    print("\n=== 데이터 조회 ===")
    results = session.query(USStock).limit(5).all()
    for row in results:
        print(row)

    # 6. 연결 종료
    session.close()
    db.close()

    print("\n✅ 모든 테스트 완료!")


if __name__ == "__main__":
    main()
