# 유저 플로우 및 환경 셋팅 가이드

## 📊 5. 유저 플로우 다이어그램

### 5.1 전체 유저 플로우 (End-to-End)

```
┌─────────────────────────────────────────────────────────────┐
│                    User Journey Flow                         │
└─────────────────────────────────────────────────────────────┘

👤 사용자 시작
    │
    ▼
┌──────────────────┐
│  웹사이트 방문    │
│ (stockai.io)     │
└────────┬─────────┘
         │
         ▼
    ┌────────┐
    │ 랜딩페이지 │
    └────┬───┘
         │
         ├─────────────┬──────────────┐
         ▼             ▼              ▼
    [대시보드]     [백테스팅]      [About]
         │             │              │
         │             │              └─→ 프로젝트 소개
         │             │
         │             └─→ 과거 성과 확인
         │                     │
         │                     ▼
         │                [전략 이해]
         │                     │
         │                     └─→ 다시 대시보드
         │
         ▼
┌────────────────────────────────────┐
│      메인 대시보드                  │
│  ┌──────────────────────────────┐  │
│  │ 📊 Top 10 Stocks             │  │
│  │ - 삼성전자 🟢 BUY (85%)       │  │
│  │ - SK하이닉스 🔴 SELL (72%)    │  │
│  │ - ...                        │  │
│  └──────────────────────────────┘  │
└────────┬───────────────────────────┘
         │
         ▼
    [종목 선택]
         │
         ▼
┌────────────────────────────────────┐
│      상세 종목 페이지               │
│  ┌──────────────────────────────┐  │
│  │ 📈 가격 차트                  │  │
│  │ 📊 기술적 지표                │  │
│  │ 🎯 예측 신호 상세             │  │
│  │   - 신뢰도: 85%              │  │
│  │   - 근거: RSI 과매도, MA 골든크로스│
│  │ 💬 커뮤니티 의견 (선택사항)    │  │
│  └──────────────────────────────┘  │
└────────┬───────────────────────────┘
         │
         ├──────────────┬─────────────┐
         ▼              ▼             ▼
    [알림 설정]    [즐겨찾기 추가]  [공유]
         │              │             │
         │              │             └─→ SNS 공유
         │              │
         │              └─→ 마이페이지 저장
         │
         ▼
┌────────────────────────────────────┐
│      알림 설정 페이지               │
│  ┌──────────────────────────────┐  │
│  │ 이메일: user@example.com     │  │
│  │ 알림 조건:                   │  │
│  │ ☑ 매수 신호 발생 시           │  │
│  │ ☑ 매도 신호 발생 시           │  │
│  │ ☐ 신뢰도 90% 이상만           │  │
│  └──────────────────────────────┘  │
└────────┬───────────────────────────┘
         │
         ▼
    [설정 저장]
         │
         ▼
    [GA4 이벤트 기록] ──→ [분석 대시보드]
         │                       │
         │                       ▼
         │                  [유저 행동 분석]
         │                       │
         │                       ▼
         │                  [모델 개선 인사이트]
         │
         ▼
┌────────────────────────────────────┐
│    이메일 알림 수신                 │
│  "삼성전자 매수 신호 발생!"         │
│  신뢰도: 85% | 2024-01-06 16:00    │
└────────┬───────────────────────────┘
         │
         ▼
    [다시 방문] ──→ 대시보드
         │
         └─→ 반복
```

---

### 5.2 세부 유저 플로우 (기능별)

#### 5.2.1 신규 유저 온보딩 플로우

```
👤 첫 방문 유저
    │
    ▼
[랜딩페이지]
    │
    ├─ 헤드라인: "데이터가 알려주는 매매 타이밍"
    ├─ CTA: "무료로 시작하기"
    └─ 백테스팅 성과: +15.3% 수익률
    │
    ▼
[온보딩 튜토리얼] (선택사항)
    │
    ├─ Step 1: "이 서비스는 AI가 주식 매매 신호를 알려줍니다"
    ├─ Step 2: "🟢 BUY = 매수 추천, 🔴 SELL = 매도 추천"
    ├─ Step 3: "신뢰도가 높을수록 정확할 가능성 높음"
    └─ Step 4: "⚠️ 투자 책임은 본인에게 있습니다"
    │
    ▼
[대시보드 진입]
    │
    ▼
[GA4 이벤트: first_visit]
```

---

#### 5.2.2 매매 신호 확인 플로우

```
👤 기존 유저
    │
    ▼
[대시보드 진입]
    │
    ▼
[Top 10 종목 리스트 확인]
    │
    ├─ 필터링: 매수 신호만 보기 / 매도 신호만 보기
    ├─ 정렬: 신뢰도순 / 등락률순
    └─ 검색: 특정 종목 검색
    │
    ▼
[관심 종목 클릭] (예: 삼성전자)
    │
    ▼
[GA4 이벤트: view_stock_detail, {ticker: '005930'}]
    │
    ▼
[상세 페이지]
    │
    ├─ 차트 확인 (과거 60일 + 예측)
    ├─ 기술적 지표 확인
    │   ├─ RSI: 28 (과매도)
    │   ├─ MACD: 골든크로스
    │   └─ MA: 5일선 > 20일선
    │
    ├─ 예측 근거 확인
    │   "RSI 과매도 구간 진입 + 이동평균선 골든크로스로
    │    상승 가능성 높음 (신뢰도 85%)"
    │
    └─ 과거 예측 정확도 확인
        "최근 30일 정확도: 68%"
    │
    ▼
[의사결정]
    │
    ├─ 매수 결정 → [즐겨찾기 추가] → [GA4: add_to_watchlist]
    ├─ 알림 설정 → [이메일 입력] → [GA4: set_alert]
    └─ 추가 분석 → [백테스팅 페이지 이동]
```

---

#### 5.2.3 백테스팅 결과 확인 플로우

```
👤 유저
    │
    ▼
[백테스팅 페이지 진입]
    │
    ▼
[기간 선택]
    ├─ 최근 1개월
    ├─ 최근 3개월
    ├─ 최근 6개월
    └─ 커스텀 기간
    │
    ▼
[성과 지표 확인]
    │
    ├─ 📈 누적 수익률: +15.3%
    ├─ 📊 승률: 64.2%
    ├─ 💰 평균 수익: +2.1%
    ├─ 📉 최대 낙폭(MDD): -8.2%
    ├─ 📐 샤프 비율: 1.45
    └─ 🔢 거래 횟수: 47회
    │
    ▼
[거래 내역 확인]
    │
    ├─ 날짜 | 종목 | 신호 | 가격 | 결과
    ├─ 2024-01-05 | 삼성전자 | BUY | 72,000 | +3.2% ✅
    ├─ 2024-01-04 | SK하이닉스 | SELL | 145,000 | +1.8% ✅
    └─ ...
    │
    ▼
[신뢰도 향상]
    │
    └─ [GA4: view_backtest_result]
```

---

### 5.3 시스템 관점 데이터 플로우

```
┌─────────────────────────────────────────────────────────────┐
│                    System Data Flow                          │
└─────────────────────────────────────────────────────────────┘

[데이터 수집 Layer]
    │
    ├─ pykrx API ──→ [주가 데이터]
    ├─ 네이버 금융 ─→ [뉴스 데이터] (선택사항)
    └─ 거래소 공시 ─→ [공시 데이터] (선택사항)
    │
    ▼
[Airflow DAG Scheduler]
    │
    ├─ Task 1: 데이터 수집 (매일 16:00)
    ├─ Task 2: 데이터 검증
    ├─ Task 3: 전처리
    └─ Task 4: DB 저장
    │
    ▼
[PostgreSQL Database]
    │
    ├─ Table: stock_price (OHLCV)
    ├─ Table: predictions (매매 신호)
    ├─ Table: backtest_results (백테스팅)
    └─ Table: user_watchlist (즐겨찾기)
    │
    ▼
[ML Pipeline]
    │
    ├─ 데이터 로딩 (과거 60일)
    ├─ 피처 엔지니어링
    ├─ 모델 예측 (LSTM)
    └─ 신뢰도 계산
    │
    ▼
[Prediction Results]
    │
    ├─ BUY / SELL / HOLD
    ├─ 신뢰도 (0~100%)
    └─ 예측 근거
    │
    ▼
[Cache Layer - Redis]
    │
    ├─ Key: "top10_stocks" (TTL: 1시간)
    ├─ Key: "stock_{ticker}_detail" (TTL: 1시간)
    └─ Key: "backtest_result" (TTL: 24시간)
    │
    ▼
[API Server - FastAPI]
    │
    ├─ GET /api/stocks/top10
    ├─ GET /api/stocks/{ticker}
    ├─ GET /api/backtest
    └─ POST /api/alerts
    │
    ▼
[Frontend - Streamlit]
    │
    ├─ 대시보드 렌더링
    ├─ 차트 시각화
    └─ 유저 인터랙션
    │
    ▼
[User Actions]
    │
    ├─ 페이지 조회
    ├─ 종목 클릭
    ├─ 알림 설정
    └─ 공유하기
    │
    ▼
[GA4 Tracking]
    │
    ├─ Event: page_view
    ├─ Event: view_stock_detail
    ├─ Event: set_alert
    └─ Event: share
    │
    ▼
[Google Analytics Dashboard]
    │
    ├─ 일일 활성 사용자 (DAU)
    ├─ 페이지별 체류 시간
    ├─ 전환율 (알림 설정 비율)
    └─ 이탈률
    │
    ▼
[유저 행동 분석]
    │
    ├─ 가장 많이 조회된 종목
    ├─ 평균 체류 시간
    ├─ 신호별 클릭률 (BUY vs SELL)
    └─ 신뢰도별 반응 차이
    │
    ▼
[인사이트 도출]
    │
    ├─ "신뢰도 80% 이상일 때 클릭률 2배 증가"
    ├─ "매수 신호가 매도 신호보다 3배 많이 클릭됨"
    └─ "모바일 사용자 비율 65%"
    │
    ▼
[모델 개선]
    │
    ├─ 신뢰도 임계값 조정
    ├─ 피처 재선정
    └─ 재학습
```

---

### 5.4 GA4 이벤트 설계

#### 핵심 추적 이벤트

```javascript
// 1. 페이지 조회
gtag('event', 'page_view', {
  page_title: 'Dashboard',
  page_location: window.location.href
});

// 2. 종목 상세 조회
gtag('event', 'view_stock_detail', {
  ticker: '005930',
  stock_name: '삼성전자',
  signal: 'BUY',
  confidence: 85
});

// 3. 알림 설정
gtag('event', 'set_alert', {
  ticker: '005930',
  alert_type: 'buy_signal',
  email: 'user@example.com'
});

// 4. 즐겨찾기 추가
gtag('event', 'add_to_watchlist', {
  ticker: '005930',
  stock_name: '삼성전자'
});

// 5. 공유하기
gtag('event', 'share', {
  method: 'twitter',
  content_type: 'stock_signal',
  item_id: '005930'
});

// 6. 백테스팅 조회
gtag('event', 'view_backtest', {
  period: '3_months',
  return_rate: 15.3
});

// 7. 신호 클릭 (CTA)
gtag('event', 'click_signal', {
  signal_type: 'BUY',
  confidence: 85,
  ticker: '005930'
});
```

---

## 🛠 6. 환경 셋팅 로드맵

### 6.1 환경 셋팅 전체 순서

```
Step 1: 로컬 개발 환경 구축
   ↓
Step 2: 데이터 수집 환경 구축
   ↓
Step 3: 데이터베이스 설치 및 설정
   ↓
Step 4: ML 개발 환경 구축
   ↓
Step 5: 웹 애플리케이션 환경 구축
   ↓
Step 6: 배포 환경 구축
```

---

### 6.2 Step 1: 로컬 개발 환경 구축 ✅ (이미 완료)

#### 이미 완료된 작업:
- ✅ Python 가상환경 생성 (`venv/`)
- ✅ `.gitignore` 설정
- ✅ `requirements.txt` 생성
- ✅ 프로젝트 문서화 (`.claude/`)

#### 추가 설치 필요한 도구:

```bash
# 1. Git 설정 (이미 완료)
git config --global user.name "Your Name"
git config --global user.email "your@email.com"

# 2. PostgreSQL 설치 (다음 단계)
brew install postgresql@15  # macOS
# sudo apt install postgresql-15  # Ubuntu
# choco install postgresql  # Windows

# 3. Redis 설치 (나중에 필요 시)
brew install redis  # macOS

# 4. Docker 설치 (배포용, 선택사항)
# https://www.docker.com/products/docker-desktop
```

---

### 6.3 Step 2: 데이터 수집 환경 구축

#### 2.1 필수 라이브러리 설치

```bash
# 가상환경 활성화
source venv/bin/activate

# 기본 라이브러리 설치
pip install -r requirements.txt

# 추가 데이터 수집 라이브러리
pip install pykrx FinanceDataReader requests-html
pip install beautifulsoup4 selenium  # 크롤링용 (선택사항)

# requirements.txt에 추가
pip freeze > requirements.txt
```

#### 2.2 pykrx 테스트

```python
# test_data_collection.py 파일 생성
from pykrx import stock
from datetime import datetime, timedelta

# 테스트: 삼성전자 최근 1개월 데이터
end_date = datetime.now().strftime("%Y%m%d")
start_date = (datetime.now() - timedelta(days=30)).strftime("%Y%m%d")

df = stock.get_market_ohlcv(start_date, end_date, "005930")
print(df.head())
print(f"데이터 수집 성공: {len(df)}행")
```

```bash
# 실행
python test_data_collection.py
```

**기대 출력**:
```
            시가    고가    저가    종가      거래량
날짜
2024-12-06  72000  73000  71500  72500  15234567
2024-12-07  72500  73500  72000  73000  16345678
...
데이터 수집 성공: 21행
```

#### 2.3 디렉토리 구조 생성

```bash
# 프로젝트 디렉토리 구조 생성
mkdir -p data/{raw,processed}
mkdir -p src/{data,features,models,utils}
mkdir -p notebooks
mkdir -p tests
mkdir -p models
mkdir -p logs

# __init__.py 파일 생성 (Python 패키지로 인식)
touch src/__init__.py
touch src/data/__init__.py
touch src/features/__init__.py
touch src/models/__init__.py
touch src/utils/__init__.py

# .gitkeep 파일 생성 (빈 디렉토리 Git 추적)
touch data/raw/.gitkeep
touch data/processed/.gitkeep
touch models/.gitkeep
touch logs/.gitkeep
```

**생성된 구조**:
```
stock_trading_discriminator/
├── data/
│   ├── raw/              # 원본 데이터
│   └── processed/        # 전처리된 데이터
├── src/
│   ├── __init__.py
│   ├── data/             # 데이터 수집/로딩
│   │   ├── __init__.py
│   │   ├── collector.py  # 데이터 수집
│   │   └── loader.py     # 데이터 로딩
│   ├── features/         # 피처 엔지니어링
│   │   ├── __init__.py
│   │   └── engineer.py
│   ├── models/           # ML 모델
│   │   ├── __init__.py
│   │   ├── lstm.py
│   │   └── evaluator.py
│   └── utils/            # 유틸리티
│       ├── __init__.py
│       └── helpers.py
├── notebooks/            # Jupyter 노트북
├── tests/                # 테스트 코드
├── models/               # 학습된 모델 저장
├── logs/                 # 로그 파일
└── venv/                 # 가상환경
```

---

### 6.4 Step 3: PostgreSQL 데이터베이스 설치 및 설정

#### 3.1 PostgreSQL 설치 (macOS)

```bash
# 1. Homebrew로 설치
brew install postgresql@15

# 2. 서비스 시작
brew services start postgresql@15

# 3. 설치 확인
psql --version
# 출력 예: psql (PostgreSQL) 15.x
```

#### 3.2 데이터베이스 생성

```bash
# 1. PostgreSQL 접속
psql postgres

# 2. 데이터베이스 생성
CREATE DATABASE stock_trading_db;

# 3. 유저 생성 (선택사항, 보안 강화)
CREATE USER stock_user WITH PASSWORD 'your_secure_password';

# 4. 권한 부여
GRANT ALL PRIVILEGES ON DATABASE stock_trading_db TO stock_user;

# 5. 종료
\q
```

#### 3.3 테이블 생성

```sql
-- schema.sql 파일 생성
-- 1. 주가 데이터 테이블
CREATE TABLE IF NOT EXISTS stock_price (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    open DECIMAL(10,2),
    high DECIMAL(10,2),
    low DECIMAL(10,2),
    close DECIMAL(10,2),
    volume BIGINT,
    created_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT unique_ticker_date UNIQUE(ticker, date)
);

-- 인덱스 생성 (쿼리 성능 향상)
CREATE INDEX idx_ticker_date ON stock_price(ticker, date DESC);
CREATE INDEX idx_date ON stock_price(date DESC);

-- 2. 예측 결과 테이블
CREATE TABLE IF NOT EXISTS predictions (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10) NOT NULL,
    prediction_date DATE NOT NULL,
    prediction VARCHAR(10) NOT NULL,  -- 'BUY', 'SELL', 'HOLD'
    confidence DECIMAL(5,4),           -- 0~1
    model_version VARCHAR(20),
    created_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT unique_ticker_pred_date UNIQUE(ticker, prediction_date)
);

CREATE INDEX idx_pred_ticker_date ON predictions(ticker, prediction_date DESC);

-- 3. 백테스팅 결과 테이블
CREATE TABLE IF NOT EXISTS backtest_results (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_return DECIMAL(10,4),
    sharpe_ratio DECIMAL(10,4),
    max_drawdown DECIMAL(10,4),
    win_rate DECIMAL(5,4),
    total_trades INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 4. 사용자 즐겨찾기 테이블 (Phase 2)
CREATE TABLE IF NOT EXISTS user_watchlist (
    id SERIAL PRIMARY KEY,
    user_email VARCHAR(255) NOT NULL,
    ticker VARCHAR(10) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT unique_user_ticker UNIQUE(user_email, ticker)
);
```

```bash
# 스키마 적용
psql -d stock_trading_db -f schema.sql
```

#### 3.4 Python 연결 테스트

```python
# test_db_connection.py
import psycopg2
from psycopg2 import sql

# 연결 설정
conn = psycopg2.connect(
    host="localhost",
    database="stock_trading_db",
    user="stock_user",
    password="your_secure_password"
)

# 테스트 쿼리
cursor = conn.cursor()
cursor.execute("SELECT version();")
version = cursor.fetchone()
print(f"PostgreSQL 버전: {version[0]}")

# 테이블 확인
cursor.execute("""
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema='public';
""")
tables = cursor.fetchall()
print(f"생성된 테이블: {[t[0] for t in tables]}")

cursor.close()
conn.close()
print("✅ DB 연결 성공!")
```

#### 3.5 환경 변수 설정

```bash
# .env 파일 생성 (프로젝트 루트)
cat > .env << 'EOF'
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=stock_trading_db
DB_USER=stock_user
DB_PASSWORD=your_secure_password

# API Keys (나중에 추가)
# NAVER_CLIENT_ID=your_id
# NAVER_CLIENT_SECRET=your_secret
EOF

# .env 파일은 .gitignore에 이미 포함됨 (확인)
grep ".env" .gitignore
```

```python
# src/utils/db.py 생성
import os
from dotenv import load_dotenv
import psycopg2

load_dotenv()

def get_db_connection():
    """PostgreSQL 연결 반환"""
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )

# 사용 예시
# from src.utils.db import get_db_connection
# conn = get_db_connection()
```

---

### 6.5 Step 4: ML 개발 환경 구축

#### 4.1 Jupyter Notebook 설정

```bash
# Jupyter 이미 설치됨 (requirements.txt에 포함)
# 커널 등록
python -m ipykernel install --user --name=stock_trading_env --display-name="Stock Trading (Python 3.11)"

# Jupyter 실행
jupyter notebook
```

#### 4.2 첫 번째 노트북 생성

```bash
# notebooks/01_data_collection.ipynb 생성
```

```python
# Notebook 내용
import pandas as pd
from pykrx import stock
from datetime import datetime, timedelta

# 데이터 수집
ticker = "005930"  # 삼성전자
end_date = datetime.now().strftime("%Y%m%d")
start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

df = stock.get_market_ohlcv(start_date, end_date, ticker)
print(f"데이터 형태: {df.shape}")
print(df.head())

# 기본 통계
print(df.describe())

# 시각화
import matplotlib.pyplot as plt
plt.figure(figsize=(12, 6))
plt.plot(df.index, df['종가'])
plt.title("삼성전자 종가 추이 (최근 1년)")
plt.xlabel("날짜")
plt.ylabel("종가 (원)")
plt.grid()
plt.show()

# CSV 저장
df.to_csv("../data/raw/005930_raw.csv")
print("✅ 데이터 저장 완료")
```

#### 4.3 TensorFlow/Keras 환경 확인

```python
# test_ml_environment.py
import tensorflow as tf
import numpy as np

print(f"TensorFlow 버전: {tf.__version__}")
print(f"GPU 사용 가능: {tf.test.is_gpu_available()}")  # M1/M2 Mac은 Metal 사용

# 간단한 LSTM 테스트
model = tf.keras.Sequential([
    tf.keras.layers.LSTM(50, return_sequences=True, input_shape=(60, 10)),
    tf.keras.layers.LSTM(50),
    tf.keras.layers.Dense(3, activation='softmax')
])

model.compile(optimizer='adam', loss='categorical_crossentropy')
print(model.summary())
print("✅ LSTM 모델 생성 성공")
```

---

### 6.6 Step 5: 웹 애플리케이션 환경 구축

#### 5.1 Streamlit 테스트

```python
# app.py 파일 생성 (프로젝트 루트)
import streamlit as st
import pandas as pd
import numpy as np

st.title("📊 Stock Trading Discriminator")
st.write("주식 매매 신호 예측 시스템")

# 샘플 데이터
data = pd.DataFrame({
    '종목명': ['삼성전자', 'SK하이닉스', 'NAVER', 'LG에너지솔루션', '카카오'],
    '현재가': [72000, 145000, 180000, 450000, 50000],
    '등락률': [2.1, -1.3, 3.5, 1.2, -0.8],
    '예측신호': ['🟢 BUY', '🔴 SELL', '🟢 BUY', '⚪ HOLD', '🟢 BUY'],
    '신뢰도': [85, 72, 90, 55, 68]
})

st.dataframe(data, use_container_width=True)

# 차트
st.line_chart(np.random.randn(30, 1))

st.success("✅ Streamlit 환경 정상 작동")
```

```bash
# 실행
streamlit run app.py
```

**브라우저에서 `http://localhost:8501` 접속**

---

### 6.7 Step 6: Airflow 설치 및 설정 (스케줄링)

#### 6.1 Airflow 설치

```bash
# Airflow 설치 (Python 3.11 호환 버전)
pip install apache-airflow==2.8.0 \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.8.0/constraints-3.11.txt"

# 초기화
airflow db init

# 관리자 계정 생성
airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@example.com \
    --password admin123

# Airflow 디렉토리 구조
mkdir -p ~/airflow/dags
mkdir -p ~/airflow/logs
mkdir -p ~/airflow/plugins
```

#### 6.2 첫 번째 DAG 생성

```python
# ~/airflow/dags/stock_data_collection_dag.py
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
from pykrx import stock
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

# 기본 설정
default_args = {
    'owner': 'data_team',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'stock_data_collection',
    default_args=default_args,
    description='주식 데이터 수집 DAG',
    schedule_interval='0 16 * * 1-5',  # 평일 16:00 (장 마감 후)
    catchup=False
)

def collect_stock_data(**context):
    """주식 데이터 수집 함수"""
    # Top 10 종목 (예시)
    tickers = ['005930', '000660', '035720', '051910', '035420']

    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")

    conn = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )
    cursor = conn.cursor()

    for ticker in tickers:
        try:
            df = stock.get_market_ohlcv(start_date, end_date, ticker)

            for date, row in df.iterrows():
                cursor.execute("""
                    INSERT INTO stock_price (ticker, date, open, high, low, close, volume)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (ticker, date) DO NOTHING;
                """, (ticker, date, row['시가'], row['고가'], row['저가'], row['종가'], row['거래량']))

            print(f"✅ {ticker} 데이터 저장 완료")
        except Exception as e:
            print(f"❌ {ticker} 오류: {e}")

    conn.commit()
    cursor.close()
    conn.close()

# Task 정의
collect_task = PythonOperator(
    task_id='collect_stock_data',
    python_callable=collect_stock_data,
    dag=dag,
)
```

#### 6.3 Airflow 실행

```bash
# Scheduler 실행 (백그라운드)
airflow scheduler &

# Webserver 실행
airflow webserver --port 8080
```

**브라우저에서 `http://localhost:8080` 접속**
- 아이디: `admin` / 비밀번호: `admin123`
- DAG 목록에서 `stock_data_collection` 활성화

---

### 6.8 환경 셋팅 체크리스트

```
환경 셋팅 완료 체크리스트:

□ Python 가상환경 생성 및 활성화
□ requirements.txt 패키지 설치
□ pykrx 데이터 수집 테스트 성공
□ PostgreSQL 설치 및 데이터베이스 생성
□ 테이블 스키마 생성
□ Python-PostgreSQL 연결 확인
□ .env 파일 생성 및 환경 변수 설정
□ Jupyter Notebook 실행 확인
□ TensorFlow/LSTM 모델 테스트
□ Streamlit 대시보드 실행 확인
□ Airflow 설치 및 DAG 생성
□ 프로젝트 디렉토리 구조 완성

선택사항:
□ Redis 설치 (캐싱용)
□ Docker 설치 (배포용)
□ Git 커밋 (초기 셋팅 완료)
```

---

## 🚀 다음 단계 (개발 시작)

환경 셋팅이 완료되면 다음 순서로 진행:

### Week 1-2: 데이터 수집 및 EDA
1. ✅ Airflow DAG로 자동 데이터 수집
2. ✅ PostgreSQL에 데이터 적재
3. ✅ Jupyter Notebook으로 EDA 수행
4. ✅ 데이터 품질 확인

### Week 3-4: 피처 엔지니어링 및 전처리
1. ✅ 기술적 지표 계산 (RSI, MACD, MA 등)
2. ✅ 시퀀스 데이터 생성 (Window Size 60일)
3. ✅ Train/Validation/Test 분할

### Week 5-6: LSTM 모델 개발
1. ✅ LSTM 아키텍처 설계
2. ✅ 모델 학습 및 검증
3. ✅ 하이퍼파라미터 튜닝

### Week 7-8: 백테스팅 및 평가
1. ✅ 백테스팅 시스템 구축
2. ✅ 성능 지표 계산 (수익률, 샤프비율 등)
3. ✅ 결과 분석 및 개선

### Week 9: 대시보드 개발
1. ✅ Streamlit 대시보드 완성
2. ✅ GA4 태그 설치
3. ✅ API 서버 구축 (FastAPI, 선택사항)

### Week 10: 배포
1. ✅ AWS EC2 인스턴스 생성
2. ✅ Docker 컨테이너화
3. ✅ 도메인 연결 및 SSL 설정

### Week 11-12: 피드백 및 개선
1. ✅ 유저 피드백 수집
2. ✅ GA4 데이터 분석
3. ✅ 모델 개선 및 최종 평가

---

이 가이드를 따라하면 **증권 데이터 크롤링 → PostgreSQL 저장** 환경이 완벽하게 구축됩니다!
