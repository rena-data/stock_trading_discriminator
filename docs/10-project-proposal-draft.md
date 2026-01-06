# Stock Trading Discriminator - 프로젝트 기획서 (초안)

**작성일**: 2026년 1월 6일
**작성자**: Data Team
**프로젝트명**: Stock Trading Discriminator - 국내외 주식 AI 매매 신호 예측 시스템

---

## 1) 배경 및 문제 인식 (Why)

### 1-1. 기존 증권 정보 서비스의 한계

#### 정보 과잉 문제
- 네이버 금융, 증권사 리포트, YouTube 등 정보는 넘쳐남
- 하지만 **"어떤 정보가 중요한지"** 판단하기 어려움
- 초보 투자자는 100개 지표를 봐도 매매 결정 못 함

#### 개인 투자자가 해석하기 어려움
- 전문 용어 난무 (PER, PBR, RSI, MACD...)
- 리포트는 "참고용"일 뿐, 구체적 Buy/Sell 타이밍 없음
- **결국 감으로 매매 → 손실**

#### 단순 지표 나열이 아닌 의사결정 보조의 필요성
- "RSI 30 이하입니다" → "그래서 사야 하나요?"
- **필요한 것**: "삼성전자 매수 추천, 신뢰도 85%, 목표가 80,000원"

#### 정기적으로 갱신되는 데이터 + 예측의 부재
- 대부분 서비스는 **과거 데이터**만 제공
- 예측은 증권사 리포트(월 1-2회) 수준
- **매일 갱신되는 AI 예측 서비스가 거의 없음**

### 1-2. 개인 관점에서 문제를 인식하게 된 계기

> **"2024년 서학개미 손실 경험"**
>
> 미국 주식 투자 중 테슬라, 애플 등을 매수했으나:
> - 매수/매도 타이밍을 놓쳐 손실 -15%
> - "전문가 리포트"를 따라했지만 이미 늦은 정보
> - **"내가 직접 데이터를 보고 판단할 수 있는 도구가 필요하다"** 절감

> **2025년 한국 AI 반도체 테마 급등**
>
> SK하이닉스 HBM 수혜로 +50% 급등했지만:
> - 뉴스 보고 들어간 시점은 이미 고점
> - **"데이터 기반으로 조기 포착했다면"** 아쉬움

→ **"개인 투자자도 데이터 기반 의사결정을 할 수 있는 시스템이 필요하다"**

---

## 2) 목표 설정 (What)

### 2-1. 정량 목표

| 지표 | 목표 | 측정 방법 |
|------|------|----------|
| **시계열 예측 정확도** | **90% 이상** | 테스트 데이터셋 정확도 (Buy/Sell/Hold 분류) |
| **백테스팅 수익률** | +15% 이상 | 2023-2025 과거 데이터 시뮬레이션 |
| **Sharpe Ratio** | 2.0 이상 | 리스크 대비 수익률 |
| **MDD (최대낙폭)** | -10% 이하 | 최악의 손실 시나리오 |
| **Top 10 종목 제공** | 매일 갱신 | 미국 5개 + 한국 5개 |
| **DAU (일 사용자)** | 50명 이상 | 배포 후 3개월 내 달성 |

### 2-2. 정성 목표

#### 데이터 → 분석 → 예측 → 시각화까지 일관된 흐름 구현
```
[데이터 수집] → [PostgreSQL 저장] → [ML 모델 예측]
     ↓                                      ↓
[1시간 주기 자동화]              [Buy/Sell 신호 생성]
                                           ↓
                                  [대시보드 시각화]
                                           ↓
                                    [사용자 의사결정]
```

#### 비전문가도 이해 가능한 UI/UX
- "매수 추천 85%"처럼 **직관적 표현**
- 전문 용어 최소화, 툴팁으로 설명 제공

#### 실제 매매에 활용 가능한 신뢰성
- 백테스팅 검증 완료
- 리스크 관리 (손절가, 목표가 명시)

### 2-3. 기술적 목표

#### Python 기반 End-to-End 구현
- 데이터 수집부터 배포까지 **단일 언어(Python)** 사용
- 학습 곡선 최소화

#### 크롤링부터 배포까지 단독 수행
- **1인 개발 프로젝트**로 전 과정 경험
- 외주 없이 모든 단계 직접 구현

---

## 3) 기획 내용 및 방법 (How)

### 3-1. 검증된 트레이딩 전략 (2025-2026)

#### Tier 1: 즉시 구현 전략

**📊 미국 시장**

| 전략명 | 대상 종목 | 2025년 수익률 | 구현 난이도 |
|--------|----------|--------------|-----------|
| **Magnificent 7 모멘텀** | AAPL, MSFT, GOOGL, AMZN, NVDA, META | +27.4% | ⭐⭐⭐ 중간 |
| **AI 기반 알고리즘** | 전체 | +12-18% | ⭐⭐⭐⭐⭐ 높음 |

**📊 한국 시장**

| 전략명 | 대상 종목 | 2025년 수익률 | 구현 난이도 |
|--------|----------|--------------|-----------|
| **AI/반도체 골든크로스** | 삼성전자, SK하이닉스, 한미반도체, 이오테크닉스 | +20-22% | ⭐⭐⭐ 중간 |
| **외국인 수급 추종** | 코스피200 | +18% | ⭐⭐ 쉬움 |

#### Tier 2: 고급 전략 (Week 5-8)

| 전략명 | 시장 | 특징 | 구현 시기 |
|--------|------|------|----------|
| **0DTE 옵션** | 미국 | 월 5-15%, 고위험 | Week 5-6 |
| **엔저 수혜주** | 일본 | 연 12-15% | Week 7-8 |

**출처**: docs/09-verified-strategies-2025-2026.md (Claude 웹 검색 기반)

---

### 3-2. 데이터 수집 방식

#### 크롤링 대상 선정 기준

**미국 주식**
- **대상**: Magnificent 7 (테슬라 제외 고려)
  - AAPL (Apple)
  - MSFT (Microsoft)
  - GOOGL (Google)
  - AMZN (Amazon)
  - NVDA (NVIDIA)
  - META (Meta)
  - ~~TSLA (Tesla)~~ - 2025년 1분기 -27% 폭락으로 제외 검토

- **선정 이유**:
  - 시가총액 상위 종목 (유동성 높음)
  - 뉴스 많아 예측 모델 학습 데이터 풍부
  - 개인 투자자 관심도 높음

**한국 주식**
- **대상**: HBM/AI 반도체 테마 7종목
  - 005930 (삼성전자)
  - 000660 (SK하이닉스)
  - 042700 (한미반도체)
  - 039030 (이오테크닉스)
  - 000990 (DB하이텍)
  - 011070 (LG이노텍)
  - 403870 (HPSP)

- **선정 이유**:
  - 2025년 AI 반도체 테마 수혜 (+41.2%)
  - 외국인/기관 투자자 관심 집중
  - 개인 투자자 비중 38% (높은 수요)

#### 1시간 주기 수집 이유

- **일봉 데이터**: 매일 1회 수집 (장 마감 후)
- **투자자별 매매 데이터**: 매일 1회 (KRX 공시 기준)
- **뉴스 데이터**: 1시간 주기 (긴급 공시 대응)

**왜 실시간이 아닌가?**
- 개인 투자자는 **일봉 기준 의사결정**이 대부분
- 실시간 API 비용 높음 (Alpha Vantage Premium $49/월)
- 초보자에게 단기 트레이딩은 리스크 높음

#### 데이터 수집 도구

| 시장 | 도구 | 제공 데이터 | 비용 |
|------|------|-----------|------|
| 미국 | **yfinance** | OHLCV, 배당, 분할 | 무료 |
| 한국 | **pykrx** | OHLCV, 투자자별 매매 | 무료 (KRX 공식) |
| 벤치마크 | yfinance | SPY, QQQ | 무료 |

---

### 3-3. 데이터 아키텍처 및 기술 스택

#### PostgreSQL 스키마 설계 방향

**8개 테이블 설계**

```sql
-- 1. 미국 주식 가격
CREATE TABLE us_stocks (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10),
    date DATE,
    open FLOAT,
    high FLOAT,
    low FLOAT,
    close FLOAT,
    volume BIGINT,
    adj_close FLOAT,  -- 배당/액면분할 조정
    UNIQUE(ticker, date)
);

-- 2. 한국 주식 가격
CREATE TABLE kr_stocks (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10),
    ticker_name VARCHAR(50),  -- 한글 종목명
    date DATE,
    open INTEGER,  -- 원화는 정수
    high INTEGER,
    low INTEGER,
    close INTEGER,
    volume BIGINT,
    UNIQUE(ticker, date)
);

-- 3. 한국 투자자별 매매 (외국인 추종 전략용)
CREATE TABLE kr_trading_value (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10),
    date DATE,
    foreign BIGINT,      -- 외국인 순매수
    institution BIGINT,  -- 기관 순매수
    individual BIGINT,   -- 개인 순매수
    UNIQUE(ticker, date)
);

-- 4. ML 예측 신호
CREATE TABLE trading_signals (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10),
    date DATE,
    signal VARCHAR(10),  -- BUY, SELL, HOLD
    confidence FLOAT,    -- 신뢰도 0-1
    model_name VARCHAR(50),  -- LSTM, Transformer
    predicted_price FLOAT,
    target_price FLOAT,  -- 목표가
    stop_loss FLOAT      -- 손절가
);

-- 5. 백테스팅 결과
CREATE TABLE backtest_results (
    id SERIAL PRIMARY KEY,
    strategy_name VARCHAR(50),
    start_date DATE,
    end_date DATE,
    total_return FLOAT,   -- 총 수익률
    sharpe_ratio FLOAT,
    max_drawdown FLOAT
);

-- 6-8. stock_info, market_indices, vix_data
-- (상세 스키마는 src/database/models.py 참조)
```

**설계 원칙**:
- ✅ **정규화**: 중복 데이터 최소화
- ✅ **인덱스**: ticker, date 복합 인덱스로 조회 속도 향상
- ✅ **제약조건**: UNIQUE로 중복 삽입 방지

#### 기술 스택

**백엔드**
```yaml
언어: Python 3.8+
데이터베이스: PostgreSQL 15
ORM: SQLAlchemy 2.0
API: FastAPI (배포용)
스케줄링: Apache Airflow (데이터 수집 자동화)
```

**데이터 수집**
```yaml
미국: yfinance
한국: pykrx (KRX 공식)
뉴스: BeautifulSoup4 (Naver 금융 크롤링)
```

**ML/DL**
```yaml
딥러닝: PyTorch 2.1, TensorFlow 2.15
시계열: LSTM, Transformer (Hugging Face)
전통 ML: XGBoost, LightGBM, CatBoost
앙상블: Voting Classifier
```

**프론트엔드**
```yaml
대시보드: Streamlit (프로토타입), React (최종)
차트: Plotly, Recharts
```

**인프라**
```yaml
배포: Docker, AWS EC2
CI/CD: GitHub Actions
모니터링: Google Analytics 4 (GA4)
```

---

### 3-4. 분석/ML

#### 시계열 모델 선택 기준

| 모델 | 장점 | 단점 | 적용 전략 |
|------|------|------|----------|
| **LSTM** | 장기 의존성 학습, 시계열 특화 | 학습 느림 | 가격 예측 |
| **Transformer** | 병렬 처리, 최신 SOTA | 데이터 많이 필요 | 뉴스 감성 분석 + 가격 |
| **XGBoost** | 빠름, 해석 가능 | 시계열 약함 | 기술적 지표 기반 분류 |
| **Prophet** | 계절성 자동 탐지 | 단순함 | 장기 트렌드 |

**선택**: **LSTM + Transformer 앙상블** (90% 정확도 목표)

#### Buy/Sell 판단 로직 개요

```python
# 예시: 골든크로스 + LSTM 예측 조합

def generate_signal(stock_data, lstm_model):
    # 1. 기술적 지표 계산
    ma_50 = stock_data['close'].rolling(50).mean()
    ma_200 = stock_data['close'].rolling(200).mean()

    # 2. LSTM 예측
    predicted_price = lstm_model.predict(stock_data)

    # 3. 신호 생성
    if ma_50[-1] > ma_200[-1] and predicted_price > current_price * 1.05:
        signal = 'BUY'
        confidence = 0.85
    elif ma_50[-1] < ma_200[-1] and predicted_price < current_price * 0.95:
        signal = 'SELL'
        confidence = 0.78
    else:
        signal = 'HOLD'
        confidence = 0.60

    return {
        'signal': signal,
        'confidence': confidence,
        'predicted_price': predicted_price,
        'target_price': predicted_price * 1.10,  # +10%
        'stop_loss': current_price * 0.97        # -3%
    }
```

**판단 기준**:
- Buy: 골든크로스 + 예측 가격 상승 + RSI < 70
- Sell: 데드크로스 + 예측 가격 하락 + RSI > 30
- Hold: 그 외

---

### 3-5. 서비스 구성

#### FastAPI 백엔드

```python
# 엔드포인트 구조
GET  /api/stocks/top10/buy     # Top 10 매수 추천
GET  /api/stocks/top10/sell    # Top 10 매도 추천
GET  /api/stocks/{ticker}      # 종목 상세 정보
POST /api/alerts/subscribe     # 알림 구독
GET  /api/backtest/{strategy}  # 백테스팅 결과
```

#### 대시보드 구조

```
┌─────────────────────────────────────────┐
│  📊 Stock Trading Discriminator         │
│  ──────────────────────────────────────│
│  🟢 Top 10 매수 추천                     │
│  ┌────────────────────────────────────┐│
│  │ 1. 삼성전자 (005930) - 85% BUY     ││
│  │    현재가: 75,000원                 ││
│  │    목표가: 80,000원 (+6.7%)        ││
│  │    근거: 골든크로스, 외국인 3일 순매수││
│  │                                    ││
│  │ 2. NVIDIA (NVDA) - 92% BUY         ││
│  │    현재가: $850                     ││
│  │    목표가: $920 (+8.2%)            ││
│  └────────────────────────────────────┘│
│                                         │
│  🔴 Top 10 매도 추천                     │
│  ...                                    │
└─────────────────────────────────────────┘
```

---

### 3-6. 사용자 데이터 (GA4)

#### GA4 설치 목적

1. **사용자 행동 분석**
   - 어떤 종목에 관심 많은지
   - Top 10 중 실제 클릭률 높은 종목

2. **서비스 개선**
   - 이탈률 높은 페이지 개선
   - A/B 테스팅

3. **모델 개선 인사이트**
   - 사용자가 신뢰하는 신호 패턴
   - 실제 수익으로 이어진 추천 분석

#### 수집 지표 정의

| 이벤트명 | 발생 시점 | 수집 데이터 |
|---------|----------|------------|
| `page_view` | 페이지 접속 | URL, 체류시간 |
| `stock_click` | 종목 클릭 | ticker, signal, confidence |
| `alert_subscribe` | 알림 설정 | ticker, 조건 |
| `backtest_view` | 백테스팅 조회 | strategy_name |

---

## 4) 개발 일정 및 마일스톤

### Week 1-4: 데이터 파이프라인 구축 (Phase 1)

| Week | 주요 작업 | 산출물 | 상태 |
|------|---------|--------|------|
| **Week 1** | 데이터 수집 파이프라인 | ✅ us_collector.py, kr_collector.py, PostgreSQL 스키마 | **완료** |
| **Week 2** | 전략 구현 (골든크로스, 외국인 추종) | strategies/ 폴더 코드 | 진행 예정 |
| **Week 3** | 백테스팅 시스템 | backtest_results 테이블 데이터 | 진행 예정 |
| **Week 4** | 대시보드 프로토타입 | Streamlit 앱 | 진행 예정 |

### Week 5-8: ML 모델 개발 (Phase 2)

| Week | 주요 작업 | 목표 | 상태 |
|------|---------|------|------|
| **Week 5** | LSTM 모델 개발 | 정확도 75% | 대기 |
| **Week 6** | Transformer 모델 | 정확도 80% | 대기 |
| **Week 7** | 앙상블 (LSTM + XGBoost) | 정확도 85% | 대기 |
| **Week 8** | 최종 튜닝 | **정확도 90%** | 대기 |

### Week 9-12: 배포 및 평가 (Phase 3)

| Week | 주요 작업 | 목표 | 상태 |
|------|---------|------|------|
| **Week 9** | FastAPI 백엔드 개발 | API 10개 엔드포인트 | 대기 |
| **Week 10** | React 대시보드 | 반응형 UI | 대기 |
| **Week 11** | AWS 배포, GA4 연동 | DAU 10명 | 대기 |
| **Week 12** | 피드백 수집 및 개선 | DAU 50명 | 대기 |

---

## 5) 기대 효과 (So What)

### 5-1. 개인 투자자 관점

#### 빠른 의사결정 보조
- 기존: 30분 동안 뉴스/리포트 → 여전히 불확실
- **개선**: 5분 만에 Top 10 확인 → 매수/매도 결정

#### 손실 리스크 감소
- 손절가 자동 제시로 큰 손실 방지
- 백테스팅 검증된 전략으로 신뢰도 향상

### 5-2. 기술적 관점

#### 실무형 데이터 파이프라인 검증
- **End-to-End 경험**: 수집 → 저장 → 분석 → 배포
- 포트폴리오로 활용 가능

#### 시계열 딥러닝 실전 적용
- 논문 속 이론 → 실제 주식 시장 적용
- LSTM, Transformer 구현 역량 입증

### 5-3. 개인 역량 측면

#### 데이터 분석 + 백엔드 + 기획 + 운영 경험 축적
- **데이터 분석**: PostgreSQL, 통계 분석
- **백엔드**: FastAPI, Airflow
- **기획**: 유저플로우, KPI 설정
- **운영**: GA4 분석, A/B 테스트

#### 1인 개발 프로젝트 완수
- 외주 없이 전 과정 직접 수행
- 문제 해결 능력 향상

### 5-4. 향후 확장 가능성

#### 모델 고도화
- LSTM → GPT 기반 예측
- 뉴스 감성 분석 추가
- 실시간 알림 (카카오톡, 텔레그램)

#### 종목 확대
- 미국 7개 → S&P 500 전체
- 한국 7개 → 코스피200 전체
- 중국, 일본, 유럽 추가

#### 유료화
- 무료: Top 10 종목만
- 프리미엄($9.99/월): 전체 종목 + 실시간 알림
- 예상 수익: DAU 100명 × 전환율 10% × $9.99 = $100/월

---

## 6) 결론 및 요청사항

### 6-1. 프로젝트 요약

**핵심 가치 제안**:
> "개인 투자자도 데이터 기반 의사결정을 할 수 있는 AI 매매 신호 시스템"

**차별점**:
1. ✅ **검증된 전략** (2025-2026 실제 수익률 기반)
2. ✅ **90% 정확도** (LSTM + Transformer 앙상블)
3. ✅ **매일 갱신** (1시간 주기 데이터 수집)
4. ✅ **직관적 UI** (Top 10, 신뢰도 %, 목표가/손절가)

**현재 진행 상황**:
- **Week 1 Day 2 완료** (프로젝트 구조, 데이터 수집 코드)
- **다음 단계**: PostgreSQL 설치 및 실제 데이터 수집

---

### 6-2. 현재 단계의 한계 명시

#### 기술적 한계
- ⚠️ **옵션 데이터 부재**: 0DTE 전략은 Week 5 이후 구현 (데이터 비용 문제)
- ⚠️ **실시간 데이터 없음**: 일봉 기반 (단기 트레이딩 불가)
- ⚠️ **백테스팅 미완료**: Week 3에 검증 예정

#### 데이터 한계
- ⚠️ **종목 수 제한**: 미국 7개, 한국 7개만 (확장 예정)
- ⚠️ **과거 데이터 1년**: 2024-2025만 (더 긴 기간 필요)

#### 운영 한계
- ⚠️ **사용자 피드백 없음**: 아직 배포 전
- ⚠️ **실전 매매 검증 부재**: 시뮬레이션만 완료

---

### 6-3. 피드백 요청 항목 구체화

#### 1. 데이터 신뢰성
- [ ] yfinance(무료) vs Alpha Vantage(유료): 어느 것이 더 신뢰할 만한가?
- [ ] 1시간 주기 수집이 적절한가? 실시간이 필요한가?
- [ ] 과거 데이터 1년으로 충분한가? 3-5년 필요한가?

#### 2. 예측 방식
- [ ] LSTM + Transformer 앙상블이 적절한가?
- [ ] 90% 정확도 목표가 현실적인가? (일부 문서에서는 60-70% 권장)
- [ ] Buy/Sell/Hold 3분류 vs Buy/Sell 2분류: 어느 것이 유용한가?

#### 3. UX (사용자 경험)
- [ ] Top 10 종목 제공이 적절한가? Top 20은?
- [ ] 신뢰도 %로 표시하는 것이 직관적인가?
- [ ] 목표가/손절가 자동 제시가 필요한가?
- [ ] 이메일 알림 vs 카카오톡 알림: 선호도는?

#### 4. 전체 구조 타당성
- [ ] 12주 개발 일정이 현실적인가?
- [ ] PostgreSQL vs MongoDB: 어느 DB가 더 적합한가?
- [ ] Streamlit(간단) vs React(복잡): 초기 버전은 어느 것이 좋은가?

---

### 6-4. 피드백 제출 방법

- **GitHub Issues**: [링크 작성 예정]
- **이메일**: [작성 예정]
- **설문조사**: Google Forms (배포 후)

---

## 📎 참고 문서

1. **[docs/09-verified-strategies-2025-2026.md](../09-verified-strategies-2025-2026.md)** - 검증된 트레이딩 전략
2. **[docs/05-achieving-90-percent-accuracy.md](../05-achieving-90-percent-accuracy.md)** - 90% 정확도 달성 전략
3. **[docs/03-user-flow-and-setup.md](../03-user-flow-and-setup.md)** - 유저플로우
4. **[SETUP_GUIDE.md](../../SETUP_GUIDE.md)** - 설치 및 실행 가이드
5. **[src/database/models.py](../../src/database/models.py)** - PostgreSQL 스키마

---

**작성 완료**: 2026년 1월 6일
**다음 업데이트**: Week 4 완료 후 (백테스팅 결과 반영)
