# 국내외 주식 데이터 수집 전략

## 🌍 글로벌 주식 데이터 수집 로드맵

본 프로젝트는 **국내 주식 (코스피/코스닥) + 해외 주식 (미국, 중국, 일본 등)**을 모두 포함합니다.

---

## 📊 국내 주식 데이터 수집

### 1. pykrx (최우선 권장)

**장점**:
- ✅ 한국거래소 공식 데이터
- ✅ 무료 무제한
- ✅ 가장 정확한 데이터
- ✅ 설치 및 사용 간단

**설치**:
```bash
pip install pykrx
```

**사용 예시**:
```python
from pykrx import stock
from datetime import datetime, timedelta

# 삼성전자 최근 1년 데이터
ticker = "005930"
end_date = datetime.now().strftime("%Y%m%d")
start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

df = stock.get_market_ohlcv(start_date, end_date, ticker)
print(df.head())

# 전체 상장 종목 리스트
tickers = stock.get_market_ticker_list()
print(f"총 {len(tickers)}개 종목")

# 시가총액 상위 10개
market_cap = stock.get_market_cap(end_date, market="ALL")
top10 = market_cap.nlargest(10, '시가총액')
print(top10)
```

**수집 가능 데이터**:
- OHLCV (시가, 고가, 저가, 종가, 거래량)
- 시가총액
- PER, PBR, 배당수익률
- 외국인/기관 보유 비율
- 공매도 잔고

---

### 2. FinanceDataReader (보조)

**장점**:
- ✅ 국내외 모두 지원
- ✅ 인덱스 데이터 (코스피, 나스닥 지수)
- ✅ 환율 데이터

**설치**:
```bash
pip install finance-datareader
```

**사용 예시**:
```python
import FinanceDataReader as fdr

# 삼성전자
df = fdr.DataReader('005930', '2023-01-01', '2024-01-01')

# 코스피 지수
kospi = fdr.DataReader('KS11', '2023-01-01', '2024-01-01')

# 미국 달러 환율
usd = fdr.DataReader('USD/KRW', '2023-01-01', '2024-01-01')
```

---

### 3. 네이버 금융 크롤링 (부가 정보)

**수집 대상**:
- 뉴스 기사
- 토론방 댓글 (감성 분석용)
- 공시 정보

**크롤링 코드 (BeautifulSoup)**:
```python
import requests
from bs4 import BeautifulSoup

def get_naver_news(ticker):
    url = f"https://finance.naver.com/item/news_news.naver?code={ticker}"
    response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
    soup = BeautifulSoup(response.text, 'html.parser')

    news_list = []
    for item in soup.select('.title'):
        title = item.get_text().strip()
        link = "https://finance.naver.com" + item.find('a')['href']
        news_list.append({'title': title, 'link': link})

    return news_list

# 사용
news = get_naver_news('005930')
print(news[:5])
```

**주의사항**:
- ⚠️ robots.txt 확인 필수
- ⚠️ 1초 이상 간격으로 요청
- ⚠️ User-Agent 헤더 설정

---

## 🌎 해외 주식 데이터 수집

### 1. yfinance (Yahoo Finance) ⭐ 최우선

**장점**:
- ✅ 전 세계 주식 지원 (미국, 유럽, 아시아)
- ✅ 무료 무제한
- ✅ 사용 간편

**설치**:
```bash
pip install yfinance
```

**사용 예시**:
```python
import yfinance as yf

# 애플 (AAPL)
apple = yf.Ticker("AAPL")

# 역사 데이터
df = apple.history(period="1y")
print(df.head())

# 기업 정보
print(apple.info)

# 재무제표
print(apple.financials)

# 배당 정보
print(apple.dividends)

# 여러 종목 한 번에
tickers = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'NVDA']
data = yf.download(tickers, start='2023-01-01', end='2024-01-01')
print(data['Close'])
```

**지원 시장**:
- 🇺🇸 미국: NASDAQ, NYSE (AAPL, GOOGL, TSLA 등)
- 🇨🇳 중국: 홍콩 (0700.HK), A주 (600519.SS)
- 🇯🇵 일본: 도쿄 (7203.T - 토요타)
- 🇪🇺 유럽: 런던 (BP.L), 독일 (BMW.DE)
- 🇰🇷 한국: 삼성전자 (005930.KS), SK하이닉스 (000660.KS)

---

### 2. Alpha Vantage (실시간 + 고급 데이터)

**장점**:
- ✅ 실시간 데이터
- ✅ 기술적 지표 자동 계산
- ✅ 뉴스 감성 분석
- ❌ 무료는 500 calls/day 제한

**API 키 발급**:
- https://www.alphavantage.co/support/#api-key
- 무료 등록 후 API Key 받기

**설치**:
```bash
pip install alpha-vantage
```

**사용 예시**:
```python
from alpha_vantage.timeseries import TimeSeries
from alpha_vantage.techindicators import TechIndicators

API_KEY = 'your_api_key'

# 시계열 데이터
ts = TimeSeries(key=API_KEY, output_format='pandas')
data, meta_data = ts.get_daily(symbol='AAPL', outputsize='full')
print(data.head())

# 기술적 지표 (RSI)
ti = TechIndicators(key=API_KEY, output_format='pandas')
rsi, meta = ti.get_rsi(symbol='AAPL', interval='daily')
print(rsi.head())

# 뉴스 감성
from alpha_vantage.fundamentaldata import FundamentalData
fd = FundamentalData(key=API_KEY)
news, _ = fd.get_company_overview('AAPL')
print(news)
```

---

### 3. Finnhub (뉴스 + 소셜 미디어)

**장점**:
- ✅ 실시간 뉴스
- ✅ 소셜 미디어 감성 분석
- ✅ Insider Trading 데이터
- ❌ 무료는 60 calls/min 제한

**API 키 발급**:
- https://finnhub.io/register

**설치**:
```bash
pip install finnhub-python
```

**사용 예시**:
```python
import finnhub

# Setup client
finnhub_client = finnhub.Client(api_key="your_api_key")

# 주가 데이터
print(finnhub_client.quote('AAPL'))

# 뉴스
news = finnhub_client.company_news('AAPL', _from="2024-01-01", to="2024-01-10")
for article in news[:5]:
    print(f"{article['headline']} - Sentiment: {article['sentiment']}")

# 소셜 미디어 감성
sentiment = finnhub_client.news_sentiment('AAPL')
print(f"Bullish: {sentiment['sentiment']['bullishPercent']}%")
```

---

### 4. IEX Cloud (미국 주식 전문)

**장점**:
- ✅ 미국 주식 실시간
- ✅ 깔끔한 API
- ❌ 유료 (월 $9~)

**사용 예시**:
```python
import requests

TOKEN = 'your_token'
symbol = 'AAPL'
url = f'https://cloud.iexapis.com/stable/stock/{symbol}/quote?token={TOKEN}'

response = requests.get(url)
data = response.json()
print(f"Price: {data['latestPrice']}")
```

---

### 5. Quandl (경제 지표 + 역사 데이터)

**장점**:
- ✅ 거시경제 데이터
- ✅ 환율, 원자재 가격
- ✅ 오래된 역사 데이터

**설치**:
```bash
pip install quandl
```

**사용 예시**:
```python
import quandl

quandl.ApiConfig.api_key = 'your_api_key'

# 미국 GDP
gdp = quandl.get('FRED/GDP')
print(gdp.tail())

# 원유 가격
oil = quandl.get('OPEC/ORB')
print(oil.tail())

# 금 시세
gold = quandl.get('LBMA/GOLD')
print(gold.tail())
```

---

## 🗂️ 통합 데이터 수집 파이프라인

### 아키텍처

```
┌─────────────────────────────────────────────┐
│           Data Collection Layer              │
└─────────────────────────────────────────────┘
              │
    ┌─────────┼─────────┬─────────┐
    │         │         │         │
    ▼         ▼         ▼         ▼
┌────────┐ ┌────────┐ ┌─────────┐ ┌─────────┐
│ 국내    │ │ 미국   │ │ 중국    │ │ 일본    │
│ pykrx  │ │yfinance│ │yfinance │ │yfinance │
└────────┘ └────────┘ └─────────┘ └─────────┘
    │         │         │         │
    └─────────┼─────────┴─────────┘
              │
              ▼
     ┌────────────────┐
     │ Normalization  │  # 데이터 표준화
     └────────────────┘
              │
              ▼
     ┌────────────────┐
     │  PostgreSQL    │
     │   Database     │
     └────────────────┘
              │
              ▼
     ┌────────────────┐
     │  ML Pipeline   │
     └────────────────┘
```

---

### 통합 수집 코드

```python
# src/data/global_collector.py

import pykrx.stock as kr_stock
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv

load_dotenv()

class GlobalStockCollector:
    def __init__(self):
        self.db_url = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}"
        self.engine = create_engine(self.db_url)

    def collect_korean_stocks(self, tickers, start_date, end_date):
        """한국 주식 데이터 수집"""
        data_list = []

        for ticker in tickers:
            try:
                df = kr_stock.get_market_ohlcv(start_date, end_date, ticker)
                df['ticker'] = ticker
                df['market'] = 'KR'
                df.reset_index(inplace=True)
                df.rename(columns={
                    '날짜': 'date',
                    '시가': 'open',
                    '고가': 'high',
                    '저가': 'low',
                    '종가': 'close',
                    '거래량': 'volume'
                }, inplace=True)
                data_list.append(df)
                print(f"✅ {ticker} (KR) 수집 완료")
            except Exception as e:
                print(f"❌ {ticker} (KR) 오류: {e}")

        if data_list:
            combined = pd.concat(data_list, ignore_index=True)
            return combined
        return pd.DataFrame()

    def collect_us_stocks(self, tickers, start_date, end_date):
        """미국 주식 데이터 수집"""
        data_list = []

        for ticker in tickers:
            try:
                stock = yf.Ticker(ticker)
                df = stock.history(start=start_date, end=end_date)
                df['ticker'] = ticker
                df['market'] = 'US'
                df.reset_index(inplace=True)
                df.rename(columns={
                    'Date': 'date',
                    'Open': 'open',
                    'High': 'high',
                    'Low': 'low',
                    'Close': 'close',
                    'Volume': 'volume'
                }, inplace=True)
                df = df[['date', 'ticker', 'market', 'open', 'high', 'low', 'close', 'volume']]
                data_list.append(df)
                print(f"✅ {ticker} (US) 수집 완료")
            except Exception as e:
                print(f"❌ {ticker} (US) 오류: {e}")

        if data_list:
            combined = pd.concat(data_list, ignore_index=True)
            return combined
        return pd.DataFrame()

    def save_to_database(self, df):
        """데이터베이스 저장"""
        if df.empty:
            print("⚠️ 저장할 데이터 없음")
            return

        df.to_sql('stock_price_global', self.engine, if_exists='append', index=False)
        print(f"✅ {len(df)}행 데이터 저장 완료")

# 사용 예시
if __name__ == "__main__":
    collector = GlobalStockCollector()

    # 한국 상위 10개 종목
    kr_tickers = ['005930', '000660', '035720', '051910', '035420']

    # 미국 빅테크
    us_tickers = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'NVDA']

    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

    # 데이터 수집
    kr_data = collector.collect_korean_stocks(kr_tickers, start_date, end_date)
    us_data = collector.collect_us_stocks(us_tickers, start_date.replace('', '-'), end_date.replace('', '-'))

    # 결합 및 저장
    all_data = pd.concat([kr_data, us_data], ignore_index=True)
    collector.save_to_database(all_data)
```

---

## 📅 데이터 수집 스케줄

### Airflow DAG 예시

```python
# dags/global_stock_collection_dag.py

from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
from src.data.global_collector import GlobalStockCollector

default_args = {
    'owner': 'data_team',
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'global_stock_collection',
    default_args=default_args,
    description='국내외 주식 데이터 수집',
    schedule_interval='0 17 * * 1-5',  # 평일 오후 5시 (미국 장 마감 후)
    start_date=datetime(2024, 1, 1),
    catchup=False
)

def collect_data(**context):
    collector = GlobalStockCollector()

    kr_tickers = ['005930', '000660', '035720', '051910', '035420']
    us_tickers = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'NVDA']

    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")

    kr_data = collector.collect_korean_stocks(kr_tickers, start_date, end_date)
    us_data = collector.collect_us_stocks(us_tickers, start_date, end_date)

    all_data = pd.concat([kr_data, us_data], ignore_index=True)
    collector.save_to_database(all_data)

collect_task = PythonOperator(
    task_id='collect_global_stocks',
    python_callable=collect_data,
    dag=dag
)
```

---

## 🔄 데이터 표준화 (Normalization)

### 문제점
- 한국 주식: 원화 (₩), 높은 가격대 (삼성전자 ~70,000원)
- 미국 주식: 달러 ($), 낮은 가격대 (애플 ~$180)
- → 직접 비교 불가능!

### 해결책: Min-Max Scaling

```python
from sklearn.preprocessing import MinMaxScaler

scaler = MinMaxScaler()

# 종목별로 0~1 사이로 정규화
for ticker in df['ticker'].unique():
    ticker_data = df[df['ticker'] == ticker]['close']
    df.loc[df['ticker'] == ticker, 'close_normalized'] = scaler.fit_transform(ticker_data.values.reshape(-1, 1))
```

---

## 📊 데이터 품질 체크리스트

```
□ 결측치 없는가? (결측 비율 < 5%)
□ 이상치 제거했는가? (IQR 방법)
□ 중복 데이터 없는가?
□ 시간대 일치하는가? (UTC 기준)
□ 거래량 0인 날 제거했는가?
□ 상장폐지 종목 필터링했는가?
□ 정규화 적용했는가?
```

---

**마지막 업데이트**: 2026-01-06
