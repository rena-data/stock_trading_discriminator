"""
미국 주식 데이터 수집기 (US Stock Data Collector)

Magnificent 7 및 주요 미국 종목 데이터를 yfinance를 통해 수집합니다.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Optional
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class USStockCollector:
    """미국 주식 데이터 수집 클래스"""

    # Magnificent 7 종목
    MAG7_TICKERS = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA']

    # S&P 500 ETF (벤치마크용)
    BENCHMARK = 'SPY'

    def __init__(self):
        """초기화"""
        self.tickers = self.MAG7_TICKERS.copy()
        logger.info(f"USStockCollector 초기화 완료 - 대상 종목: {len(self.tickers)}개")

    def collect_historical_data(
        self,
        tickers: Optional[List[str]] = None,
        start_date: str = "2020-01-01",
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        과거 데이터 수집

        Args:
            tickers: 종목 리스트 (None이면 Mag7 사용)
            start_date: 시작일 (YYYY-MM-DD)
            end_date: 종료일 (None이면 오늘)

        Returns:
            DataFrame with columns: [ticker, date, open, high, low, close, volume, adj_close]
        """
        if tickers is None:
            tickers = self.tickers

        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")

        logger.info(f"데이터 수집 시작: {start_date} ~ {end_date}, 종목 수: {len(tickers)}")

        all_data = []

        for ticker in tickers:
            try:
                logger.info(f"수집 중: {ticker}")

                # yfinance로 데이터 다운로드
                stock = yf.Ticker(ticker)
                df = stock.history(start=start_date, end=end_date)

                if df.empty:
                    logger.warning(f"{ticker}: 데이터 없음")
                    continue

                # 컬럼명 소문자로 변경
                df.columns = df.columns.str.lower()

                # 필요한 컬럼만 선택
                df = df[['open', 'high', 'low', 'close', 'volume']]

                # Adj Close 추가 (배당/액면분할 조정)
                df['adj_close'] = stock.history(start=start_date, end=end_date)['Close']

                # ticker와 date 컬럼 추가
                df['ticker'] = ticker
                df['date'] = df.index
                df = df.reset_index(drop=True)

                # 컬럼 순서 재정렬
                df = df[['ticker', 'date', 'open', 'high', 'low', 'close', 'volume', 'adj_close']]

                all_data.append(df)
                logger.info(f"{ticker}: {len(df)}개 데이터 수집 완료")

            except Exception as e:
                logger.error(f"{ticker} 수집 실패: {str(e)}")
                continue

        if not all_data:
            logger.error("수집된 데이터가 없습니다")
            return pd.DataFrame()

        # 모든 데이터 병합
        result = pd.concat(all_data, ignore_index=True)
        logger.info(f"총 {len(result)}개 레코드 수집 완료")

        return result

    def collect_latest_data(self, tickers: Optional[List[str]] = None) -> pd.DataFrame:
        """
        최신 데이터 수집 (오늘 데이터)

        Args:
            tickers: 종목 리스트 (None이면 Mag7 사용)

        Returns:
            DataFrame with latest data
        """
        if tickers is None:
            tickers = self.tickers

        # 오늘부터 지난 5일간 데이터 수집 (장 휴일 대비)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=5)

        df = self.collect_historical_data(
            tickers=tickers,
            start_date=start_date.strftime("%Y-%m-%d"),
            end_date=end_date.strftime("%Y-%m-%d")
        )

        # 가장 최근 날짜만 필터링
        if not df.empty:
            latest_date = df['date'].max()
            df = df[df['date'] == latest_date]
            logger.info(f"최신 데이터: {latest_date}, {len(df)}개 종목")

        return df

    def collect_benchmark_data(
        self,
        start_date: str = "2020-01-01",
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        벤치마크(S&P 500) 데이터 수집

        Args:
            start_date: 시작일
            end_date: 종료일

        Returns:
            DataFrame with S&P 500 data
        """
        logger.info(f"벤치마크(SPY) 데이터 수집 중...")
        return self.collect_historical_data(
            tickers=[self.BENCHMARK],
            start_date=start_date,
            end_date=end_date
        )

    def get_stock_info(self, ticker: str) -> dict:
        """
        종목 기본 정보 조회

        Args:
            ticker: 종목 티커

        Returns:
            종목 정보 딕셔너리
        """
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            return {
                'ticker': ticker,
                'name': info.get('longName', 'N/A'),
                'sector': info.get('sector', 'N/A'),
                'industry': info.get('industry', 'N/A'),
                'market_cap': info.get('marketCap', 0),
                'currency': info.get('currency', 'USD'),
            }
        except Exception as e:
            logger.error(f"{ticker} 정보 조회 실패: {str(e)}")
            return {}


def main():
    """테스트용 메인 함수"""
    collector = USStockCollector()

    # 1. Magnificent 7 과거 데이터 수집 (최근 1년)
    print("\n=== Magnificent 7 데이터 수집 ===")
    start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
    df_mag7 = collector.collect_historical_data(start_date=start_date)
    print(f"\n수집 결과:\n{df_mag7.head(10)}")
    print(f"\n통계:\n{df_mag7.groupby('ticker')['date'].count()}")

    # 2. 최신 데이터 수집
    print("\n=== 최신 데이터 수집 ===")
    df_latest = collector.collect_latest_data()
    print(f"\n최신 데이터:\n{df_latest}")

    # 3. 벤치마크 데이터 수집
    print("\n=== 벤치마크(SPY) 데이터 수집 ===")
    df_spy = collector.collect_benchmark_data(start_date=start_date)
    print(f"\nSPY 데이터:\n{df_spy.head()}")

    # 4. 종목 정보 조회
    print("\n=== AAPL 종목 정보 ===")
    info = collector.get_stock_info('AAPL')
    for key, value in info.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
