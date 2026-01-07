"""
한국 주식 데이터 수집기 (Korean Stock Data Collector)

pykrx를 사용하여 한국 주식 시장 데이터를 수집합니다.
- 주가 데이터 (OHLCV)
- 외국인/기관/개인 매매 데이터
- 종목 기본 정보
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import List, Optional
import logging

try:
    from pykrx import stock
    PYKRX_AVAILABLE = True
except ImportError:
    PYKRX_AVAILABLE = False
    logging.warning("pykrx가 설치되지 않았습니다. 'pip install pykrx'로 설치하세요.")

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class KRStockCollector:
    """한국 주식 데이터 수집 클래스"""

    # HBM 관련 주요 종목 (Magnificent 7 대응)
    HBM_TICKERS = {
        '005930': '삼성전자',
        '000660': 'SK하이닉스',
        '042700': '한미반도체',
        '039030': '이오테크닉스',
        '000990': 'DB하이텍',
        '011070': 'LG이노텍',
        '403870': 'HPSP',
    }

    def __init__(self):
        """초기화"""
        if not PYKRX_AVAILABLE:
            raise ImportError("pykrx 패키지가 필요합니다. 'pip install pykrx'로 설치하세요.")

        self.tickers = list(self.HBM_TICKERS.keys())
        logger.info(f"KRStockCollector 초기화 완료 - 대상 종목: {len(self.tickers)}개")

    def collect_historical_data(
        self,
        tickers: Optional[List[str]] = None,
        start_date: str = "20200101",
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        과거 주가 데이터 수집

        Args:
            tickers: 종목 코드 리스트 (None이면 HBM 종목 사용)
            start_date: 시작일 (YYYYMMDD)
            end_date: 종료일 (None이면 오늘)

        Returns:
            DataFrame with columns: [ticker, date, open, high, low, close, volume]
        """
        if tickers is None:
            tickers = self.tickers

        if end_date is None:
            end_date = datetime.now().strftime("%Y%m%d")

        # 날짜 포맷 통일 (YYYYMMDD)
        start_date = start_date.replace("-", "")
        end_date = end_date.replace("-", "")

        logger.info(f"데이터 수집 시작: {start_date} ~ {end_date}, 종목 수: {len(tickers)}")

        all_data = []

        for ticker in tickers:
            try:
                ticker_name = self.HBM_TICKERS.get(ticker, ticker)
                logger.info(f"수집 중: {ticker} ({ticker_name})")

                # pykrx로 데이터 수집
                df = stock.get_market_ohlcv_by_date(
                    fromdate=start_date,
                    todate=end_date,
                    ticker=ticker
                )

                if df.empty:
                    logger.warning(f"{ticker}: 데이터 없음")
                    continue

                # pykrx API 컬럼: ['시가', '고가', '저가', '종가', '거래량', '등락률']
                # 등락률 컬럼 제거하고 필요한 컬럼만 선택
                df = df[['시가', '고가', '저가', '종가', '거래량']].copy()

                # 컬럼명 영문 소문자로 변경
                df.columns = ['open', 'high', 'low', 'close', 'volume']

                # ticker와 date 컬럼 추가
                df['ticker'] = ticker
                df['ticker_name'] = ticker_name
                df['date'] = df.index
                df = df.reset_index(drop=True)

                # 컬럼 순서 재정렬
                df = df[['ticker', 'ticker_name', 'date', 'open', 'high', 'low', 'close', 'volume']]

                all_data.append(df)
                logger.info(f"{ticker} ({ticker_name}): {len(df)}개 데이터 수집 완료")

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

    def collect_trading_value_by_investor(
        self,
        ticker: str,
        start_date: str = "20200101",
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        투자자별 매매 데이터 수집 (외국인/기관/개인)

        Args:
            ticker: 종목 코드
            start_date: 시작일 (YYYYMMDD)
            end_date: 종료일

        Returns:
            DataFrame with 외국인/기관/개인 순매수 금액
        """
        if end_date is None:
            end_date = datetime.now().strftime("%Y%m%d")

        # 날짜 포맷 통일
        start_date = start_date.replace("-", "")
        end_date = end_date.replace("-", "")

        try:
            ticker_name = self.HBM_TICKERS.get(ticker, ticker)
            logger.info(f"투자자별 매매 데이터 수집: {ticker} ({ticker_name})")

            # pykrx로 투자자별 순매수 데이터 수집
            df = stock.get_market_trading_value_by_date(
                fromdate=start_date,
                todate=end_date,
                ticker=ticker
            )

            if df.empty:
                logger.warning(f"{ticker}: 투자자별 데이터 없음")
                return pd.DataFrame()

            # 필요한 컬럼만 선택 및 이름 변경
            df = df[[
                '기관합계', '기타법인', '개인', '외국인합계'
            ]].copy()

            df.columns = ['institution', 'corporation', 'individual', 'foreign']

            # ticker와 date 추가
            df['ticker'] = ticker
            df['ticker_name'] = ticker_name
            df['date'] = df.index
            df = df.reset_index(drop=True)

            # 컬럼 순서 재정렬
            df = df[['ticker', 'ticker_name', 'date', 'foreign', 'institution', 'individual', 'corporation']]

            logger.info(f"{ticker}: {len(df)}개 투자자별 데이터 수집 완료")
            return df

        except Exception as e:
            logger.error(f"{ticker} 투자자별 데이터 수집 실패: {str(e)}")
            return pd.DataFrame()

    def collect_all_trading_values(
        self,
        tickers: Optional[List[str]] = None,
        start_date: str = "20200101",
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        여러 종목의 투자자별 매매 데이터 일괄 수집

        Args:
            tickers: 종목 리스트
            start_date: 시작일
            end_date: 종료일

        Returns:
            DataFrame with all trading values
        """
        if tickers is None:
            tickers = self.tickers

        all_data = []

        for ticker in tickers:
            df = self.collect_trading_value_by_investor(
                ticker=ticker,
                start_date=start_date,
                end_date=end_date
            )
            if not df.empty:
                all_data.append(df)

        if not all_data:
            return pd.DataFrame()

        result = pd.concat(all_data, ignore_index=True)
        logger.info(f"총 {len(result)}개 투자자별 레코드 수집 완료")
        return result

    def get_kospi200_tickers(self) -> pd.DataFrame:
        """
        KOSPI 200 종목 리스트 조회

        Returns:
            DataFrame with ticker, name
        """
        try:
            today = datetime.now().strftime("%Y%m%d")
            tickers = stock.get_index_portfolio_deposit_file("1028", today)  # KOSPI 200 코드

            # 종목명 조회
            ticker_names = []
            for ticker in tickers:
                try:
                    name = stock.get_market_ticker_name(ticker)
                    ticker_names.append({'ticker': ticker, 'name': name})
                except:
                    ticker_names.append({'ticker': ticker, 'name': 'N/A'})

            df = pd.DataFrame(ticker_names)
            logger.info(f"KOSPI 200 종목: {len(df)}개")
            return df

        except Exception as e:
            logger.error(f"KOSPI 200 조회 실패: {str(e)}")
            return pd.DataFrame()

    def get_stock_info(self, ticker: str) -> dict:
        """
        종목 기본 정보 조회

        Args:
            ticker: 종목 코드

        Returns:
            종목 정보 딕셔너리
        """
        try:
            # 종목명
            name = stock.get_market_ticker_name(ticker)

            # 최신 시가총액 (어제 기준)
            yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")
            cap_df = stock.get_market_cap_by_ticker(yesterday)

            if ticker in cap_df.index:
                market_cap = cap_df.loc[ticker, '시가총액']
                listed_shares = cap_df.loc[ticker, '상장주식수']
            else:
                market_cap = 0
                listed_shares = 0

            return {
                'ticker': ticker,
                'name': name,
                'market_cap': market_cap,
                'listed_shares': listed_shares,
                'currency': 'KRW',
            }

        except Exception as e:
            logger.error(f"{ticker} 정보 조회 실패: {str(e)}")
            return {}


def main():
    """테스트용 메인 함수"""
    if not PYKRX_AVAILABLE:
        print("pykrx가 설치되지 않았습니다. 'pip install pykrx'로 설치하세요.")
        return

    collector = KRStockCollector()

    # 1. HBM 종목 과거 데이터 수집 (최근 1년)
    print("\n=== HBM 종목 데이터 수집 ===")
    start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")
    df_hbm = collector.collect_historical_data(start_date=start_date)
    print(f"\n수집 결과:\n{df_hbm.head(10)}")
    print(f"\n통계:\n{df_hbm.groupby('ticker_name')['date'].count()}")

    # 2. 삼성전자 투자자별 매매 데이터
    print("\n=== 삼성전자 투자자별 매매 데이터 ===")
    df_trading = collector.collect_trading_value_by_investor(
        ticker='005930',
        start_date=start_date
    )
    print(f"\n최근 데이터:\n{df_trading.tail(10)}")

    # 3. 외국인 3일 연속 순매수 종목 찾기
    print("\n=== 외국인 3일 연속 순매수 종목 ===")
    df_all_trading = collector.collect_all_trading_values(start_date=start_date)

    # 최근 3일 데이터만 추출
    latest_dates = sorted(df_all_trading['date'].unique())[-3:]
    df_recent = df_all_trading[df_all_trading['date'].isin(latest_dates)]

    # 외국인 순매수 > 0인 경우 카운트
    foreign_buy = df_recent[df_recent['foreign'] > 0].groupby('ticker_name').size()
    consecutive_3days = foreign_buy[foreign_buy == 3]

    print(f"\n3일 연속 외국인 순매수 종목:\n{consecutive_3days}")

    # 4. KOSPI 200 종목 조회
    print("\n=== KOSPI 200 종목 조회 ===")
    df_kospi200 = collector.get_kospi200_tickers()
    print(f"\n종목 수: {len(df_kospi200)}")
    print(f"\n샘플:\n{df_kospi200.head(10)}")

    # 5. 삼성전자 종목 정보
    print("\n=== 삼성전자 종목 정보 ===")
    info = collector.get_stock_info('005930')
    for key, value in info.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
