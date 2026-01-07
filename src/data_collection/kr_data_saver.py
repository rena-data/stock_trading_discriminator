"""
한국 주식 데이터 수집 및 DB 저장 스크립트

pykrx로 수집한 데이터를 SQLite/PostgreSQL DB에 저장합니다.
- 주가 데이터 (kr_stocks)
- 투자자별 매매 데이터 (kr_trading_value)
- 종목 기본 정보 (stock_info)

사용법:
    # 최근 1년 데이터 수집
    python src/data_collection/kr_data_saver.py --days 365

    # 특정 기간 데이터 수집
    python src/data_collection/kr_data_saver.py --start 20230101 --end 20231231

    # PostgreSQL 사용
    python src/data_collection/kr_data_saver.py --days 365 --db postgresql
"""

import argparse
import sys
import os
from datetime import datetime, timedelta
from sqlalchemy.exc import IntegrityError

# 상위 디렉토리 import
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.data_collection.kr_collector import KRStockCollector
from src.database.db_setup import get_session
from src.database.models import KRStock, KRTradingValue, StockInfo
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def save_stock_data(df, session, db_type='sqlite'):
    """
    주가 데이터를 DB에 저장

    Args:
        df: 주가 데이터프레임 (from kr_collector)
        session: SQLAlchemy Session
        db_type: 데이터베이스 타입
    """
    if df.empty:
        logger.warning("저장할 주가 데이터가 없습니다")
        return 0

    saved_count = 0
    skipped_count = 0

    for _, row in df.iterrows():
        try:
            stock = KRStock(
                ticker=row['ticker'],
                ticker_name=row['ticker_name'],
                date=row['date'],
                open=int(row['open']),
                high=int(row['high']),
                low=int(row['low']),
                close=int(row['close']),
                volume=int(row['volume'])
            )
            session.add(stock)
            session.commit()
            saved_count += 1

        except IntegrityError:
            # 중복 데이터는 스킵
            session.rollback()
            skipped_count += 1
            continue
        except Exception as e:
            logger.error(f"데이터 저장 실패: {str(e)}")
            session.rollback()
            continue

    logger.info(f"주가 데이터 저장 완료: {saved_count}개 저장, {skipped_count}개 중복 스킵")
    return saved_count


def save_trading_value_data(df, session):
    """
    투자자별 매매 데이터를 DB에 저장

    Args:
        df: 투자자별 매매 데이터프레임
        session: SQLAlchemy Session
    """
    if df.empty:
        logger.warning("저장할 투자자별 데이터가 없습니다")
        return 0

    saved_count = 0
    skipped_count = 0

    for _, row in df.iterrows():
        try:
            trading = KRTradingValue(
                ticker=row['ticker'],
                ticker_name=row['ticker_name'],
                date=row['date'],
                foreign=int(row['foreign']),
                institution=int(row['institution']),
                individual=int(row['individual']),
                corporation=int(row['corporation'])
            )
            session.add(trading)
            session.commit()
            saved_count += 1

        except IntegrityError:
            session.rollback()
            skipped_count += 1
            continue
        except Exception as e:
            logger.error(f"투자자별 데이터 저장 실패: {str(e)}")
            session.rollback()
            continue

    logger.info(f"투자자별 데이터 저장 완료: {saved_count}개 저장, {skipped_count}개 중복 스킵")
    return saved_count


def save_stock_info(collector, session):
    """
    종목 기본 정보를 DB에 저장

    Args:
        collector: KRStockCollector 인스턴스
        session: SQLAlchemy Session
    """
    saved_count = 0
    skipped_count = 0

    for ticker in collector.tickers:
        try:
            info_dict = collector.get_stock_info(ticker)
            if not info_dict:
                continue

            # 기존 데이터 확인
            existing = session.query(StockInfo).filter_by(ticker=ticker).first()

            if existing:
                # 업데이트
                existing.name = info_dict['name']
                existing.market_cap = info_dict['market_cap']
                existing.listed_shares = info_dict['listed_shares']
                session.commit()
                skipped_count += 1
            else:
                # 새로 저장
                stock_info = StockInfo(
                    ticker=info_dict['ticker'],
                    name=info_dict['name'],
                    market='KR',
                    currency=info_dict['currency'],
                    market_cap=info_dict['market_cap'],
                    listed_shares=info_dict['listed_shares'],
                    is_active=True
                )
                session.add(stock_info)
                session.commit()
                saved_count += 1

        except Exception as e:
            logger.error(f"{ticker} 종목 정보 저장 실패: {str(e)}")
            session.rollback()
            continue

    logger.info(f"종목 정보 저장 완료: {saved_count}개 신규, {skipped_count}개 업데이트")
    return saved_count


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description="한국 주식 데이터 수집 및 저장")
    parser.add_argument(
        "--days",
        type=int,
        help="수집할 기간 (일 단위, 예: 365)"
    )
    parser.add_argument(
        "--start",
        type=str,
        help="시작일 (YYYYMMDD)"
    )
    parser.add_argument(
        "--end",
        type=str,
        help="종료일 (YYYYMMDD)"
    )
    parser.add_argument(
        "--db",
        type=str,
        default="sqlite",
        choices=["sqlite", "postgresql"],
        help="데이터베이스 타입 (기본: sqlite)"
    )
    parser.add_argument(
        "--include-trading",
        action="store_true",
        help="투자자별 매매 데이터도 함께 수집"
    )

    args = parser.parse_args()

    # 날짜 계산
    if args.days:
        start_date = (datetime.now() - timedelta(days=args.days)).strftime("%Y%m%d")
        end_date = datetime.now().strftime("%Y%m%d")
    elif args.start and args.end:
        start_date = args.start
        end_date = args.end
    else:
        # 기본: 최근 1년
        start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")
        end_date = datetime.now().strftime("%Y%m%d")

    logger.info(f"{'='*60}")
    logger.info(f"  한국 주식 데이터 수집 및 저장 시작")
    logger.info(f"  기간: {start_date} ~ {end_date}")
    logger.info(f"  DB: {args.db.upper()}")
    logger.info(f"{'='*60}")

    # 데이터 수집기 초기화
    collector = KRStockCollector()

    # 데이터베이스 세션
    session = get_session(db_type=args.db)

    try:
        # 1. 주가 데이터 수집 및 저장
        logger.info("\n📊 1단계: 주가 데이터 수집 중...")
        df_stocks = collector.collect_historical_data(start_date=start_date, end_date=end_date)
        save_stock_data(df_stocks, session, args.db)

        # 2. 투자자별 매매 데이터 (옵션)
        if args.include_trading:
            logger.info("\n💰 2단계: 투자자별 매매 데이터 수집 중...")
            df_trading = collector.collect_all_trading_values(start_date=start_date, end_date=end_date)
            save_trading_value_data(df_trading, session)

        # 3. 종목 기본 정보
        logger.info("\n📋 3단계: 종목 기본 정보 수집 중...")
        save_stock_info(collector, session)

        logger.info(f"\n{'='*60}")
        logger.info(f"  ✅ 데이터 수집 및 저장 완료!")
        logger.info(f"{'='*60}")

        # 저장된 데이터 확인
        total_records = session.query(KRStock).count()
        logger.info(f"\n📈 총 저장된 주가 레코드 수: {total_records:,}개")

        # 종목별 통계
        logger.info("\n📊 종목별 데이터 개수:")
        from sqlalchemy import func
        stats = session.query(
            KRStock.ticker_name,
            func.count(KRStock.id).label('count')
        ).group_by(KRStock.ticker_name).all()

        for name, count in stats:
            logger.info(f"  {name}: {count:,}개")

    except Exception as e:
        logger.error(f"❌ 오류 발생: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()


if __name__ == "__main__":
    main()
