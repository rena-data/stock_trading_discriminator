"""
데이터 수집 파이프라인

미국 & 한국 주식 데이터를 수집하여 PostgreSQL에 저장합니다.
"""

import pandas as pd
from datetime import datetime, timedelta
import logging
import sys
import os

# 상위 디렉토리 임포트를 위한 경로 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_collection.us_collector import USStockCollector
from data_collection.kr_collector import KRStockCollector
from database.connection import db, bulk_insert_us_stocks, bulk_insert_kr_stocks, bulk_insert_kr_trading_values
from database.models import StockInfo

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataPipeline:
    """데이터 수집 및 저장 파이프라인"""

    def __init__(self):
        """초기화"""
        self.us_collector = USStockCollector()
        try:
            self.kr_collector = KRStockCollector()
            self.kr_available = True
        except ImportError:
            logger.warning("pykrx 미설치 - 한국 데이터 수집 불가")
            self.kr_available = False

        # 데이터베이스 연결
        db.connect()

    def collect_and_store_us_stocks(
        self,
        start_date: str = None,
        end_date: str = None,
        tickers: list = None
    ):
        """
        미국 주식 데이터 수집 및 저장

        Args:
            start_date: 시작일 (YYYY-MM-DD)
            end_date: 종료일
            tickers: 종목 리스트

        Returns:
            삽입된 레코드 수
        """
        logger.info("=== 미국 주식 데이터 수집 시작 ===")

        # 기본값: 최근 1년
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")

        # 1. 데이터 수집
        df = self.us_collector.collect_historical_data(
            tickers=tickers,
            start_date=start_date,
            end_date=end_date
        )

        if df.empty:
            logger.warning("수집된 데이터가 없습니다")
            return 0

        # 2. DataFrame을 dict 리스트로 변환
        data_list = df.to_dict('records')

        # 3. 데이터베이스 저장
        session = db.get_session()
        try:
            count = bulk_insert_us_stocks(session, data_list)
            logger.info(f"✅ {count}개 미국 주식 데이터 저장 완료")
            return count
        except Exception as e:
            logger.error(f"❌ 저장 실패: {str(e)}")
            return 0
        finally:
            session.close()

    def collect_and_store_kr_stocks(
        self,
        start_date: str = None,
        end_date: str = None,
        tickers: list = None
    ):
        """
        한국 주식 데이터 수집 및 저장

        Args:
            start_date: 시작일 (YYYYMMDD 또는 YYYY-MM-DD)
            end_date: 종료일
            tickers: 종목 리스트

        Returns:
            삽입된 레코드 수
        """
        if not self.kr_available:
            logger.error("pykrx가 설치되지 않았습니다")
            return 0

        logger.info("=== 한국 주식 데이터 수집 시작 ===")

        # 기본값: 최근 1년
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

        # 1. 데이터 수집
        df = self.kr_collector.collect_historical_data(
            tickers=tickers,
            start_date=start_date,
            end_date=end_date
        )

        if df.empty:
            logger.warning("수집된 데이터가 없습니다")
            return 0

        # 2. DataFrame을 dict 리스트로 변환
        data_list = df.to_dict('records')

        # 3. 데이터베이스 저장
        session = db.get_session()
        try:
            count = bulk_insert_kr_stocks(session, data_list)
            logger.info(f"✅ {count}개 한국 주식 데이터 저장 완료")
            return count
        except Exception as e:
            logger.error(f"❌ 저장 실패: {str(e)}")
            return 0
        finally:
            session.close()

    def collect_and_store_kr_trading_values(
        self,
        start_date: str = None,
        end_date: str = None,
        tickers: list = None
    ):
        """
        한국 투자자별 매매 데이터 수집 및 저장

        Args:
            start_date: 시작일
            end_date: 종료일
            tickers: 종목 리스트

        Returns:
            삽입된 레코드 수
        """
        if not self.kr_available:
            logger.error("pykrx가 설치되지 않았습니다")
            return 0

        logger.info("=== 한국 투자자별 매매 데이터 수집 시작 ===")

        # 기본값: 최근 1년
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

        # 1. 데이터 수집
        df = self.kr_collector.collect_all_trading_values(
            tickers=tickers,
            start_date=start_date,
            end_date=end_date
        )

        if df.empty:
            logger.warning("수집된 데이터가 없습니다")
            return 0

        # 2. DataFrame을 dict 리스트로 변환
        data_list = df.to_dict('records')

        # 3. 데이터베이스 저장
        session = db.get_session()
        try:
            count = bulk_insert_kr_trading_values(session, data_list)
            logger.info(f"✅ {count}개 투자자별 매매 데이터 저장 완료")
            return count
        except Exception as e:
            logger.error(f"❌ 저장 실패: {str(e)}")
            return 0
        finally:
            session.close()

    def save_stock_info(self, ticker: str, market: str):
        """
        종목 기본 정보 저장

        Args:
            ticker: 종목 코드
            market: US 또는 KR
        """
        session = db.get_session()

        try:
            # 종목 정보 조회
            if market == 'US':
                info = self.us_collector.get_stock_info(ticker)
            elif market == 'KR':
                info = self.kr_collector.get_stock_info(ticker)
            else:
                logger.error(f"지원하지 않는 시장: {market}")
                return

            if not info:
                return

            # 데이터베이스 저장
            stock_info = StockInfo(
                ticker=info.get('ticker'),
                name=info.get('name'),
                market=market,
                sector=info.get('sector'),
                industry=info.get('industry'),
                market_cap=info.get('market_cap'),
                currency=info.get('currency'),
                listed_shares=info.get('listed_shares'),
                is_active=True
            )

            session.add(stock_info)
            session.commit()
            logger.info(f"✅ {ticker} 정보 저장 완료")

        except Exception as e:
            session.rollback()
            logger.error(f"❌ {ticker} 정보 저장 실패: {str(e)}")
        finally:
            session.close()

    def run_daily_update(self):
        """
        일일 업데이트 (매일 실행용)

        최근 5일 데이터를 수집하여 저장합니다.
        """
        logger.info("=== 일일 데이터 업데이트 시작 ===")

        # 최근 5일 데이터 수집
        start_date = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")

        # 1. 미국 주식
        self.collect_and_store_us_stocks(start_date=start_date)

        # 2. 한국 주식
        if self.kr_available:
            start_date_kr = start_date.replace("-", "")
            self.collect_and_store_kr_stocks(start_date=start_date_kr)
            self.collect_and_store_kr_trading_values(start_date=start_date_kr)

        logger.info("=== 일일 데이터 업데이트 완료 ===")


def main():
    """메인 실행 함수"""
    print("=== 데이터 수집 파이프라인 ===\n")

    pipeline = DataPipeline()

    # 1. 데이터베이스 테이블 생성
    print("1. 데이터베이스 테이블 생성...")
    db.create_tables()

    # 2. 미국 주식 데이터 수집 (최근 1년)
    print("\n2. 미국 Magnificent 7 데이터 수집...")
    start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
    us_count = pipeline.collect_and_store_us_stocks(
        start_date=start_date,
        tickers=None  # None이면 Mag7 자동 사용
    )
    print(f"   ✅ {us_count}개 레코드 저장")

    # 3. 한국 주식 데이터 수집 (최근 1년)
    if pipeline.kr_available:
        print("\n3. 한국 HBM 종목 데이터 수집...")
        start_date_kr = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")
        kr_count = pipeline.collect_and_store_kr_stocks(
            start_date=start_date_kr,
            tickers=None  # None이면 HBM 종목 자동 사용
        )
        print(f"   ✅ {kr_count}개 레코드 저장")

        # 4. 한국 투자자별 매매 데이터 수집
        print("\n4. 한국 투자자별 매매 데이터 수집...")
        trading_count = pipeline.collect_and_store_kr_trading_values(
            start_date=start_date_kr,
            tickers=None
        )
        print(f"   ✅ {trading_count}개 레코드 저장")

        # 5. 종목 정보 저장
        print("\n5. 종목 정보 저장...")
        for ticker in pipeline.kr_collector.HBM_TICKERS.keys():
            pipeline.save_stock_info(ticker, 'KR')

    # 6. 미국 종목 정보 저장
    print("\n6. 미국 종목 정보 저장...")
    for ticker in pipeline.us_collector.MAG7_TICKERS:
        pipeline.save_stock_info(ticker, 'US')

    print("\n✅ 모든 데이터 수집 완료!")
    print(f"   - 미국: {us_count}개")
    if pipeline.kr_available:
        print(f"   - 한국: {kr_count}개")
        print(f"   - 투자자별: {trading_count}개")

    # 연결 종료
    db.close()


if __name__ == "__main__":
    main()
