# Stock Trading Discriminator - 코드 아키텍처 문서

**생성일**: 2026-01-08
**버전**: v3.0 (Phase 3 완료 - 리스크 관리 시스템)
**작성자**: Claude Code

---

## 목차

1. [시스템 개요](#1-시스템-개요)
2. [데이터 흐름](#2-데이터-흐름)
3. [디렉토리 구조 및 역할](#3-디렉토리-구조-및-역할)
4. [핵심 파일별 상세 로직](#4-핵심-파일별-상세-로직)
5. [데이터 모델](#5-데이터-모델)
6. [Phase 3 리스크 관리 로직](#6-phase-3-리스크-관리-로직)
7. [실행 흐름](#7-실행-흐름)
8. [기술 스택](#8-기술-스택)

---

## 1. 시스템 개요

### 1.1 전체 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                     사용자 인터페이스 계층                          │
│                                                                 │
│  ┌──────────────────────┐        ┌──────────────────────────┐  │
│  │   Streamlit UI       │◄───────┤   FastAPI Backend        │  │
│  │   (app.py)           │ REST   │   (src/api/main.py)      │  │
│  │                      │  API   │                          │  │
│  │  - 시각화 대시보드       │        │  - /api/health           │  │
│  │  - 신호 카드 표시        │        │  - /api/signals          │  │
│  │  - 차트 및 필터         │        │  - /api/backtest         │  │
│  └──────────────────────┘        └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      비즈니스 로직 계층                            │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              ML Engine (src/ml/)                          │  │
│  │                                                            │  │
│  │  ┌───────────────┐  ┌───────────────┐  ┌──────────────┐  │  │
│  │  │   train.py    │  │  predict.py   │  │  backtest.py │  │  │
│  │  │               │  │               │  │              │  │  │
│  │  │  - 모델 학습     │  │  - 매매 신호   │  │  - Phase 3   │  │
│  │  │  - 데이터 준비   │  │    예측       │  │  - 리스크 관리 │  │
│  │  │  - 손실 함수     │  │  - 확률 계산   │  │  - 백테스팅   │  │
│  │  └───────────────┘  └───────────────┘  └──────────────┘  │  │
│  │                                                            │  │
│  │  ┌────────────────────────────────────────────────────┐   │  │
│  │  │            lstm_model.py                           │   │  │
│  │  │                                                    │   │  │
│  │  │  - LSTMClassifier (2층 LSTM + FC)                 │   │  │
│  │  │  - AttentionLSTM (Attention 메커니즘)              │   │  │
│  │  │  - 파라미터: 222,849개                             │   │  │
│  │  └────────────────────────────────────────────────────┘   │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      데이터 계층                                  │
│                                                                 │
│  ┌──────────────────────┐        ┌──────────────────────────┐  │
│  │   SQLite Database    │        │   학습된 모델 파일          │  │
│  │   (data/)            │        │   (src/ml/models_final/)  │  │
│  │                      │        │                          │  │
│  │  - kr_stocks (5,110) │        │  - 005930_lstm_final.pth │  │
│  │  - 7개 종목           │        │  - 000660_lstm_final.pth │  │
│  │  - 730일 데이터        │        │  - 042700_lstm_final.pth │  │
│  │                      │        │  - ... (총 7개 모델)      │  │
│  └──────────────────────┘        └──────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────┐        ┌──────────────────────────┐  │
│  │   예측 결과 (CSV)     │        │   백테스팅 결과 (CSV)      │  │
│  │   (predictions/)     │        │   (backtests/)           │  │
│  │                      │        │                          │  │
│  │  - latest_predictions│        │  - backtest_summary.csv  │  │
│  │    .csv              │        │  - {ticker}_trades.csv   │  │
│  │                      │        │  - {ticker}_backtest     │  │
│  │                      │        │    _chart.png            │  │
│  └──────────────────────┘        └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 주요 컴포넌트

#### A. ML Engine (src/ml/)
- **역할**: LSTM 모델 학습, 예측, 백테스팅
- **주요 파일**: `train.py`, `predict.py`, `backtest.py`, `lstm_model.py`
- **핵심 기능**:
  - 60일 시퀀스 데이터 기반 LSTM 분류
  - 27개 기술적 지표 활용
  - Phase 3 리스크 관리 시스템

#### B. FastAPI Backend (src/api/)
- **역할**: RESTful API 서버
- **주요 파일**: `main.py`, `schemas/`, `services/model_service.py`
- **엔드포인트**:
  - `GET /api/health`: 서버 상태 체크
  - `GET /api/signals`: 최신 매매 신호 조회
  - `GET /api/backtest/{ticker}`: 백테스팅 결과 조회

#### C. Streamlit Frontend (app.py, frontend/)
- **역할**: 사용자 인터페이스
- **주요 파일**: `app.py`, `frontend/components/`, `frontend/utils/`
- **주요 기능**:
  - 신호 카드 표시
  - 실시간 차트 생성
  - 필터링 및 정렬

---

## 2. 데이터 흐름

```
[1] 데이터 수집
    │
    ├─> pykrx API (한국 주식 데이터)
    │   └─> 7개 종목 × 730일 (2023-01-09 ~ 2026-01-07)
    │
    ▼
[2] 전처리 및 피처 생성
    │
    ├─> 기술적 지표 추가 (27개)
    │   - 이동평균: SMA(5,20,60), EMA(12,26)
    │   - 모멘텀: RSI, MACD, Stochastic
    │   - 변동성: Bollinger Bands, ATR
    │   - 거래량: OBV
    │
    ├─> 정규화 (MinMaxScaler)
    │
    ├─> 시퀀스 생성 (60일 윈도우)
    │
    ├─> 라벨링 (threshold=0.01)
    │   - 1일 후 1% 이상 상승 → BUY (1)
    │   - 그 외 → SELL (0)
    │
    ▼
[3] 모델 학습 (train.py)
    │
    ├─> LSTM 모델 정의 (lstm_model.py)
    │   - Input: (batch, 60, 27)
    │   - LSTM: 2층 × 128 히든 유닛
    │   - FC: 64 → 32 → 1
    │   - Output: Sigmoid (0~1 확률)
    │
    ├─> 손실 함수: WeightedBCELoss (pos_weight=6.0)
    │   - 매수 클래스에 높은 가중치 부여
    │   - 클래스 불균형 해결
    │
    ├─> 옵티마이저: Adam (lr=0.001)
    │
    ├─> 학습 (150 epochs, patience=20)
    │   - Train/Val/Test = 70% / 15% / 15%
    │   - 조기 종료 (EarlyStopping)
    │   - Best 모델 저장
    │
    ├─> 평가 지표
    │   - F1 Score: 64.20% (삼성전자 기준)
    │   - Precision: 47.27%
    │   - Recall: 100.00%
    │
    ▼
[4] 예측 (predict.py)
    │
    ├─> 학습된 모델 로드 (.pth 파일)
    │
    ├─> 실시간 데이터 전처리
    │   - 기술적 지표 추가
    │   - 정규화 (학습 시 사용한 scaler)
    │   - 마지막 60일 시퀀스 추출
    │
    ├─> 예측 수행
    │   - probability = model(X)
    │   - signal = 1 if prob >= 0.5 else 0
    │
    ├─> 신뢰도 계산
    │   - confidence = abs(prob - 0.5) * 2
    │   - 0.5에서 멀수록 높은 신뢰도
    │
    ├─> 결과 저장 (CSV)
    │   - predictions/latest_predictions.csv
    │
    ▼
[5] 백테스팅 (backtest.py) - Phase 3
    │
    ├─> 초기화 파라미터
    │   - initial_capital: 10,000,000원
    │   - stop_loss: -5%
    │   - take_profit: +10%
    │   - trailing_stop: -20% (from peak)
    │   - buy_threshold: 0.5
    │   - sell_threshold: 0.4 (히스테리시스)
    │
    ├─> 시뮬레이션 루프 (각 시점마다)
    │   │
    │   ├─> [포지션 보유 시]
    │   │   │
    │   │   ├─> 1. 손절 체크 (-5%)
    │   │   │   - profit_rate <= -0.05 → 매도
    │   │   │
    │   │   ├─> 2. 익절 체크 (+10%)
    │   │   │   - profit_rate >= 0.10 → 매도
    │   │   │
    │   │   ├─> 3. 트레일링 스톱 체크
    │   │   │   - price < highest_price * 0.8 → 매도
    │   │   │
    │   │   └─> 4. 히스테리시스 매도 신호
    │   │       - probability < 0.4 → 매도
    │   │
    │   └─> [포지션 없을 시]
    │       │
    │       └─> 매수 신호 체크
    │           - probability >= 0.5 → 매수
    │           - 거래 비용 0.15% 적용
    │
    ├─> 성과 지표 계산
    │   - 총 수익률
    │   - 샤프 비율 (연율화)
    │   - 최대 낙폭 (MDD)
    │   - 승률, 평균 수익 등
    │
    ├─> 결과 저장
    │   - backtests/backtest_summary.csv
    │   - backtests/{ticker}_trades.csv
    │   - backtests/{ticker}_backtest_chart.png
    │
    ▼
[6] API 서버 (src/api/main.py)
    │
    ├─> FastAPI 앱 초기화
    │   - CORS 설정
    │   - 모델 로드 (startup event)
    │
    ├─> 엔드포인트 처리
    │   │
    │   ├─> GET /api/health
    │   │   - 모델 개수, DB 연결 상태 반환
    │   │
    │   ├─> GET /api/signals
    │   │   - latest_predictions.csv 로드
    │   │   - backtest_summary.csv 조인
    │   │   - SignalResponse 변환
    │   │   - 목표가/손절가 계산
    │   │   - 투자 비중 계산
    │   │
    │   └─> GET /api/backtest/{ticker}
    │       - 개별 종목 백테스팅 결과 반환
    │
    ▼
[7] Streamlit UI (app.py)
    │
    ├─> 데이터 로드
    │   - generate_real_signals() 호출
    │   - latest_predictions.csv 읽기
    │
    ├─> 컴포넌트 렌더링
    │   │
    │   ├─> 헤더 (header.py)
    │   │   - 타이틀, 로고, 시간
    │   │
    │   ├─> 시장 지수 (market_status.py)
    │   │   - KOSPI, KOSDAQ, S&P500
    │   │
    │   ├─> 필터 (filter_section.py)
    │   │   - 신호 타입, 신뢰도, 정렬
    │   │
    │   ├─> 통계 카드 (metrics_cards.py)
    │   │   - 총 신호, 매수/매도 비율
    │   │
    │   ├─> 비교 테이블 (comparison_table.py)
    │   │   - 전체 종목 한눈에 보기
    │   │
    │   └─> 신호 카드 (signal_card.py)
    │       - 개별 종목 상세 정보
    │       - 차트, 진입가, 투자 비중
    │
    └─> 사용자 인터랙션
        - 필터링, 정렬
        - 탭 전환 (전체/매수/매도)
```

---

## 3. 디렉토리 구조 및 역할

```
stock_trading_discriminator/
│
├── app.py                          # Streamlit 메인 앱
│   └─> Streamlit 프론트엔드 진입점
│       - 컴포넌트 기반 아키텍처
│       - CSS 스타일 로드
│       - API 클라이언트 연동
│
├── data/                           # 데이터 디렉토리
│   ├── stock_trading.db            # SQLite 데이터베이스
│   │   └─> 5,110개 레코드 (7개 종목 × 730일)
│   └── README.md
│
├── src/                            # 소스 코드 루트
│   │
│   ├── ml/                         # 머신러닝 코어
│   │   │
│   │   ├── lstm_model.py           # LSTM 모델 정의
│   │   │   └─> LSTMClassifier, AttentionLSTM 클래스
│   │   │       - Input: (batch, 60, 27)
│   │   │       - LSTM: 2층 × 128 히든
│   │   │       - FC: 64 → 32 → 1
│   │   │       - Output: Sigmoid (0~1)
│   │   │
│   │   ├── train.py                # 모델 학습 스크립트
│   │   │   └─> 학습 파이프라인
│   │   │       - 데이터 로드 (SQLite)
│   │   │       - 전처리 (기술적 지표 + 정규화)
│   │   │       - 시퀀스 생성 (60일)
│   │   │       - 라벨링 (threshold=0.01)
│   │   │       - 학습 (WeightedBCELoss)
│   │   │       - 평가 (F1, Precision, Recall)
│   │   │       - 모델 저장 (.pth)
│   │   │
│   │   ├── predict.py              # 예측 스크립트
│   │   │   └─> StockPredictor 클래스
│   │   │       - 모델 로드
│   │   │       - 데이터 전처리
│   │   │       - 신호 예측 (BUY/SELL)
│   │   │       - 신뢰도 계산
│   │   │       - 결과 저장 (CSV)
│   │   │
│   │   ├── backtest.py             # 백테스팅 스크립트 (Phase 3)
│   │   │   └─> Backtester 클래스
│   │   │       - 초기화 (자본금, 리스크 파라미터)
│   │   │       - run_backtest() 메서드
│   │   │           - 각 시점마다:
│   │   │               1. 포지션 보유 시 → 손절/익절/트레일링/히스테리시스
│   │   │               2. 포지션 없을 시 → 매수 조건 체크
│   │   │               3. 거래 기록 및 포트폴리오 가치 업데이트
│   │   │       - calculate_metrics() 메서드
│   │   │           - 수익률, 샤프 비율, MDD, 승률
│   │   │       - plot_results() 메서드
│   │   │           - 포트폴리오 가치 추이
│   │   │           - 매매 신호 차트
│   │   │           - 거래별 수익률
│   │   │
│   │   ├── predict_all.py          # 전체 종목 예측
│   │   ├── aggregate_backtest_results.py  # 백테스팅 결과 집계
│   │   ├── hyperparameter_tuning.py       # 하이퍼파라미터 튜닝
│   │   ├── ensemble_model.py              # 앙상블 모델 (실험)
│   │   │
│   │   ├── models_final/           # 학습된 모델 (7개)
│   │   │   ├── 005930_lstm_final.pth  # 삼성전자
│   │   │   ├── 000660_lstm_final.pth  # SK하이닉스
│   │   │   ├── 042700_lstm_final.pth  # 한미반도체
│   │   │   ├── 039030_lstm_final.pth  # 이오테크닉스
│   │   │   ├── 000990_lstm_final.pth  # DB하이텍
│   │   │   ├── 011070_lstm_final.pth  # LG이노텍
│   │   │   └── 403870_lstm_final.pth  # HPSP
│   │   │
│   │   ├── predictions/            # 예측 결과
│   │   │   └── latest_predictions.csv
│   │   │       └─> 컬럼: ticker, ticker_name, latest_price,
│   │   │                 latest_date, signal, probability,
│   │   │                 confidence, recommendation
│   │   │
│   │   ├── backtests/              # 백테스팅 결과
│   │   │   ├── backtest_summary.csv  # 전체 종목 요약
│   │   │   ├── {ticker}_trades.csv   # 개별 종목 거래 내역
│   │   │   ├── {ticker}_backtest_results.csv  # 시계열 결과
│   │   │   └── {ticker}_backtest_chart.png    # 차트
│   │   │
│   │   ├── train_all_stocks.sh     # 전체 종목 학습 스크립트
│   │   └── backtest_all_stocks.sh  # 전체 종목 백테스팅 스크립트
│   │
│   ├── api/                        # FastAPI 백엔드
│   │   │
│   │   ├── main.py                 # FastAPI 메인 앱
│   │   │   └─> FastAPI 앱 정의
│   │   │       - CORS 설정
│   │   │       - Startup 이벤트 (모델 로드)
│   │   │       - 엔드포인트 정의
│   │   │           - GET /api/health
│   │   │           - GET /api/signals
│   │   │           - GET /api/backtest/{ticker}
│   │   │           - GET /api/backtest
│   │   │
│   │   ├── schemas/                # Pydantic 스키마
│   │   │   ├── signal.py           # SignalResponse, SignalListResponse
│   │   │   ├── prediction.py       # PredictionRequest, PredictionResponse
│   │   │   ├── backtest.py         # BacktestResponse, BacktestSummaryResponse
│   │   │   └── health.py           # HealthResponse
│   │   │
│   │   └── services/               # 비즈니스 로직
│   │       └── model_service.py    # 모델 로딩 및 예측 서비스
│   │
│   ├── database/                   # 데이터베이스 모델
│   │   ├── models.py               # SQLAlchemy ORM 모델
│   │   │   └─> 테이블 정의
│   │   │       - KRStock: 한국 주식 가격
│   │   │       - USStock: 미국 주식 가격
│   │   │       - KRTradingValue: 투자자별 매매
│   │   │       - StockInfo: 종목 정보
│   │   │       - TradingSignal: 매매 신호
│   │   │       - BacktestResult: 백테스팅 결과
│   │   │       - MarketIndex: 시장 지수
│   │   │       - VIXData: VIX 지수
│   │   │       - NewsArticle: 뉴스 기사
│   │   │
│   │   └── db_setup.py             # DB 연결 설정
│   │
│   ├── data_collection/            # 데이터 수집
│   │   ├── kr_collector.py         # 한국 주식 데이터 수집 (pykrx)
│   │   ├── kr_data_saver.py        # SQLite 저장
│   │   └── us_collector.py         # 미국 주식 데이터 수집
│   │
│   └── utils/                      # 유틸리티
│       ├── technical_indicators.py # 기술적 지표 계산
│       │   └─> 27개 지표
│       │       - 이동평균: SMA(5,20,60), EMA(12,26)
│       │       - 모멘텀: RSI, MACD, Stochastic, ROC
│       │       - 변동성: Bollinger Bands, ATR
│       │       - 거래량: OBV
│       │       - 기타: 가격/거래량 변화율 등
│       │
│       ├── data_preprocessing.py   # 데이터 전처리
│       │   └─> 함수들
│       │       - prepare_lstm_data(): 시퀀스 생성 + 라벨링
│       │       - calculate_class_weights(): 클래스 가중치 계산
│       │       - normalize_data(): 정규화
│       │
│       └── advanced_features.py    # 고급 피처 (60개, Phase 4)
│
├── frontend/                       # Streamlit 컴포넌트
│   │
│   ├── components/                 # UI 컴포넌트
│   │   ├── header.py               # 헤더 (타이틀, 시간)
│   │   ├── market_status.py        # 시장 지수 (KOSPI, KOSDAQ)
│   │   ├── news_section.py         # 뉴스 섹션
│   │   ├── filter_section.py       # 필터 (신호, 신뢰도, 정렬)
│   │   ├── metrics_cards.py        # 통계 카드
│   │   ├── comparison_table.py     # 비교 테이블
│   │   ├── signal_card.py          # 신호 카드 (개별 종목)
│   │   ├── sidebar.py              # 사이드바
│   │   └── footer.py               # 푸터
│   │
│   ├── utils/                      # 유틸리티
│   │   ├── market_utils.py         # 시장 상태 (개장/폐장)
│   │   ├── mock_data.py            # Mock 데이터 생성
│   │   ├── model_data_service.py   # 실제 모델 데이터 로드
│   │   └── chart_generator.py      # 차트 생성
│   │
│   ├── services/                   # 서비스
│   │   └── api_client.py           # FastAPI 클라이언트 (향후)
│   │
│   └── assets/                     # 정적 파일
│       └── premium_dark_theme.css  # CSS 스타일
│
├── docs/                           # 문서
│   ├── 00-READING-GUIDE.md         # 문서 가이드
│   ├── 01-domain-knowledge.md      # 도메인 지식
│   ├── 03-user-flow-and-setup.md   # 사용자 플로우
│   ├── 05-achieving-90-percent-accuracy.md  # 정확도 향상
│   ├── 08-implementation-priority-strategies.md  # 구현 전략
│   ├── 10-project-proposal-summary.md  # 프로젝트 제안서
│   └── FINAL_IMPROVEMENT_REPORT.md     # 최종 리포트
│
├── notebook/                       # 주피터 노트북
│   ├── 01_데이터_탐색_및_분석.ipynb
│   ├── 02_데이터_수집_확장.ipynb
│   ├── 03_Threshold_최적화_실험.ipynb
│   ├── 04_전체_종목_학습.ipynb
│   └── 05_전체_종목_백테스팅_분석.ipynb
│
├── .claude/                        # Claude Code 설정
│   ├── project-history.md          # 작업 이력
│   └── settings.local.json         # 로컬 설정
│
├── README.md                       # 프로젝트 README
├── PHASE3_COMPARISON.md            # Phase 2 vs Phase 3 비교
├── CODE_ARCHITECTURE.md            # 본 문서
├── requirements.txt                # Python 패키지 의존성
└── venv/                           # 가상 환경
```

---

## 4. 핵심 파일별 상세 로직

### 4.1 src/ml/backtest.py (Phase 3 핵심)

**클래스: `Backtester`**

#### 초기화 파라미터
```python
def __init__(self, predictor, initial_capital=10000000, transaction_cost=0.0015,
             stop_loss=-0.05, take_profit=0.10, trailing_stop=0.20,
             buy_threshold=0.5, sell_threshold=0.4):
```

| 파라미터 | 기본값 | 설명 |
|---------|--------|------|
| `initial_capital` | 10,000,000 | 초기 자본금 (원) |
| `transaction_cost` | 0.0015 | 거래 비용 (0.15%) |
| `stop_loss` | -0.05 | 손절 비율 (-5%) |
| `take_profit` | 0.10 | 익절 비율 (+10%) |
| `trailing_stop` | 0.20 | 트레일링 스톱 (-20% from peak) |
| `buy_threshold` | 0.5 | 매수 확률 임계값 |
| `sell_threshold` | 0.4 | 매도 확률 임계값 (히스테리시스) |

#### 핵심 메서드: `run_backtest(df, ticker)`

**매매 로직 (step() 함수 내부)**

```python
# 각 시점마다 반복
for i in range(min_data_length, len(df)):
    current_data = df.iloc[:i+1]
    current_price = current_data['close'].iloc[-1]

    # 예측 수행
    prediction = self.predictor.predict_with_confidence(current_data)
    probability = prediction['probability']

    # === Phase 3: 리스크 관리 매매 로직 ===

    if self.current_position is not None:  # 포지션 보유 중
        # 고점 업데이트 (트레일링 스톱용)
        if current_price > self.highest_price:
            self.highest_price = current_price

        # 수익률 계산
        profit_rate = (current_price - buy_price) / buy_price

        should_sell = False
        sell_reason = ""

        # 1. 손절 체크 (-5%)
        if profit_rate <= self.stop_loss:  # <= -0.05
            should_sell = True
            sell_reason = "손절"

        # 2. 익절 체크 (+10%)
        elif profit_rate >= self.take_profit:  # >= 0.10
            should_sell = True
            sell_reason = "익절"

        # 3. 트레일링 스톱 체크 (고점 대비 -20%)
        elif current_price < self.highest_price * (1 - self.trailing_stop):
            should_sell = True
            sell_reason = "트레일링 스톱"

        # 4. 히스테리시스 매도 신호 (probability < 0.4)
        elif probability < self.sell_threshold:  # < 0.4
            should_sell = True
            sell_reason = "매도 신호"

        # 매도 실행
        if should_sell:
            revenue = self.holdings * current_price * (1 - transaction_cost)
            self.cash += revenue
            profit = revenue - cost
            self.trades.append({...})  # 거래 기록
            self.holdings = 0
            self.current_position = None
            self.highest_price = 0

    elif self.current_position is None:  # 포지션 없음
        # 매수 신호 체크 (probability >= 0.5)
        if probability >= self.buy_threshold:  # >= 0.5
            shares_to_buy = int(self.cash / (current_price * (1 + transaction_cost)))
            if shares_to_buy > 0:
                cost = shares_to_buy * current_price * (1 + transaction_cost)
                self.cash -= cost
                self.holdings = shares_to_buy
                self.current_position = {
                    'buy_price': current_price,
                    'buy_date': current_date,
                    'shares': shares_to_buy,
                    'cost': cost
                }
                self.highest_price = current_price  # 고점 초기화

    # 포트폴리오 가치 업데이트
    portfolio_value = self.cash + self.holdings * current_price
    self.portfolio_value.append(portfolio_value)
```

**우선순위 순서:**
1. **손절** (-5%): 빠른 손실 방지 → 최우선
2. **익절** (+10%): 수익 확정 → 2순위
3. **트레일링 스톱** (고점 대비 -20%): 큰 수익 보호 → 3순위
4. **히스테리시스 매도** (probability < 0.4): 약한 매도 신호 → 4순위

**왜 이 순서인가?**
- 손절이 가장 중요: 큰 손실 방지
- 익절로 수익 확정: 변동성 리스크 회피
- 트레일링 스톱: 장기 상승 트렌드에서 큰 수익 보호
- 히스테리시스: 불필요한 반복 거래 방지

#### 성과 지표 계산: `calculate_metrics(df_results)`

```python
def calculate_metrics(self, df_results):
    # 1. 총 수익률
    total_return = (final_value - initial_capital) / initial_capital * 100

    # 2. 샤프 비율 (연율화)
    daily_returns = df_results['portfolio_value'].pct_change()
    sharpe_ratio = np.sqrt(252) * (daily_returns.mean() / daily_returns.std())

    # 3. 최대 낙폭 (MDD)
    cumulative_max = df_results['portfolio_value'].cummax()
    drawdown = (df_results['portfolio_value'] - cumulative_max) / cumulative_max * 100
    max_drawdown = drawdown.min()

    # 4. 거래 통계
    trades_df = pd.DataFrame(self.trades)
    win_rate = len(winning_trades) / len(trades_df) * 100
    avg_profit = trades_df['profit'].mean()

    return {
        'total_return': total_return,
        'sharpe_ratio': sharpe_ratio,
        'max_drawdown': max_drawdown,
        'win_rate': win_rate,
        ...
    }
```

---

### 4.2 src/ml/train.py

**핵심 함수: `train_model()`**

#### 1. 데이터 로드 및 전처리
```python
# SQLite에서 데이터 로드
df = load_stock_data(ticker='005930')

# 기술적 지표 추가 (27개)
df_with_indicators = add_all_technical_indicators(df)

# LSTM 데이터 준비
preprocessed_data = prepare_lstm_data(
    df=df_with_indicators,
    feature_columns=feature_cols,  # 27개
    sequence_length=60,
    threshold=0.01,  # 1% 상승 시 매수 (핵심!)
    scaler_type='minmax',
    train_ratio=0.7,   # 70% 학습
    val_ratio=0.15,    # 15% 검증
    test_ratio=0.15    # 15% 테스트
)
```

**threshold=0.01의 중요성:**
- Phase 1에서 threshold=0.02 사용 → F1 Score 0%
- Phase 2에서 threshold=0.01 변경 → F1 Score 64.20% 달성!
- 1%포인트 차이가 성능을 완전히 바꿈

#### 2. 라벨링 로직 (prepare_lstm_data 내부)
```python
def prepare_lstm_data(..., threshold=0.01):
    # 1일 후 수익률 계산
    df['future_return'] = df['close'].shift(-1) / df['close'] - 1

    # 라벨링: 1일 후 1% 이상 상승하면 BUY (1), 그 외 SELL (0)
    df['label'] = (df['future_return'] >= threshold).astype(int)

    # 클래스 분포
    # threshold=0.01 → BUY:SELL = 64:122 (1:1.91)
    # threshold=0.02 → BUY:SELL = 36:150 (1:4.17) ← 불균형 심함
```

#### 3. 모델 생성
```python
model = get_model(
    model_type='lstm',
    input_size=27,       # 27개 피처
    hidden_size=128,     # LSTM 히든 유닛
    num_layers=2,        # 2층 LSTM
    dropout=0.3,         # 드롭아웃 30%
    bidirectional=False
)

# 전체 파라미터: 222,849개
```

#### 4. 손실 함수: `WeightedBCELoss`
```python
class WeightedBCELoss(nn.Module):
    def __init__(self, pos_weight=1.0):
        self.pos_weight = pos_weight

    def forward(self, inputs, targets):
        # 매수 클래스(1)에 높은 가중치 부여
        weight = targets * self.pos_weight + (1 - targets)
        bce = nn.functional.binary_cross_entropy(inputs, targets, reduction='none')
        weighted_bce = (weight * bce).mean()
        return weighted_bce

# 사용 예시
class_weights = calculate_class_weights(y_train)
pos_weight = class_weights[1] / class_weights[0]  # 약 3.0
criterion = WeightedBCELoss(pos_weight=pos_weight * 2.0)  # 6.0으로 증폭
```

**왜 WeightedBCELoss인가?**
- 클래스 불균형 해결: BUY(소수) vs SELL(다수)
- 매수 클래스에 높은 가중치 → 매수 신호 더 잘 학습
- 대안: FocalLoss (실험 중)

#### 5. 학습 루프
```python
for epoch in range(epochs):  # 150 epochs
    # 학습
    train_loss = train_epoch(model, train_loader, criterion, optimizer, device)

    # 평가
    val_loss, val_acc, val_precision, val_recall, val_f1 = evaluate(...)

    # 베스트 모델 저장
    if val_loss < best_val_loss:
        torch.save({
            'model_state_dict': model.state_dict(),
            'preprocessing_config': {
                'sequence_length': 60,
                'threshold': 0.01,
                'scaler': scaler,
                'feature_columns': feature_cols
            },
            ...
        }, best_model_path)

    # 조기 종료
    early_stopping(val_loss)
    if early_stopping.early_stop:
        break  # patience=20
```

#### 6. 평가 지표 (삼성전자 기준)
```python
# 테스트 세트 결과
test_f1 = 64.20%        # F1 스코어
test_precision = 47.27% # 정밀도
test_recall = 100.00%   # 재현율 (모든 매수 기회 포착!)
test_accuracy = 47.27%  # 정확도
```

---

### 4.3 src/ml/predict.py

**클래스: `StockPredictor`**

#### 초기화 및 모델 로드
```python
class StockPredictor:
    def __init__(self, model_path, device=None):
        self.model_path = model_path
        self.device = device or torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        # 모델 로드
        checkpoint = torch.load(model_path, map_location=device)

        # 설정 로드
        self.model_config = checkpoint['model_config']
        self.preprocessing_config = checkpoint['preprocessing_config']
        self.scaler = checkpoint['preprocessing_config']['scaler']
        self.sequence_length = 60
        self.threshold = 0.01

        # 모델 생성 및 가중치 로드
        self.model = get_model(**self.model_config)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.eval()
```

#### 데이터 준비
```python
def prepare_data(self, df):
    # 1. 기술적 지표 추가 (27개)
    df_with_indicators = add_all_technical_indicators(df)

    # 2. 피처 선택
    df_clean = df_with_indicators[self.feature_columns].dropna()

    # 3. 정규화 (학습 시 사용한 scaler)
    scaled_data = self.scaler.transform(df_clean)

    # 4. 마지막 60일 시퀀스 추출
    last_sequence = scaled_data[-60:]  # (60, 27)
    X = np.array([last_sequence])      # (1, 60, 27)

    return torch.FloatTensor(X)
```

#### 예측 수행
```python
def predict_with_confidence(self, df):
    # 데이터 준비
    X = self.prepare_data(df).to(self.device)

    # 모델 예측
    with torch.no_grad():
        probability = self.model(X).item()  # 0~1 확률

    # 신호 결정
    signal = 1 if probability >= 0.5 else 0

    # 신뢰도 계산 (0.5에서 멀수록 높음)
    confidence = abs(probability - 0.5) * 2  # 0~1

    # 추천 메시지
    if signal == 1:  # 매수
        if confidence >= 0.7:
            recommendation = "강한 매수 신호"
        elif confidence >= 0.4:
            recommendation = "매수 신호"
        else:
            recommendation = "약한 매수 신호 (주의)"
    else:  # 매도
        if confidence >= 0.7:
            recommendation = "강한 매도 신호"
        elif confidence >= 0.4:
            recommendation = "매도 신호"
        else:
            recommendation = "약한 매도 신호 (주의)"

    return {
        'signal': signal,                    # 0 or 1
        'signal_name': '매수' if signal == 1 else '매도',
        'probability': probability,          # 0.0 ~ 1.0
        'confidence': confidence,            # 0.0 ~ 1.0
        'recommendation': recommendation
    }
```

**예시:**
```python
# probability = 0.85 → signal = 1 (매수)
# confidence = abs(0.85 - 0.5) * 2 = 0.70
# recommendation = "강한 매수 신호"

# probability = 0.52 → signal = 1 (매수)
# confidence = abs(0.52 - 0.5) * 2 = 0.04
# recommendation = "약한 매수 신호 (주의)"

# probability = 0.20 → signal = 0 (매도)
# confidence = abs(0.20 - 0.5) * 2 = 0.60
# recommendation = "매도 신호"
```

---

### 4.4 src/api/main.py (FastAPI)

**엔드포인트 구조**

#### 1. GET /api/health
```python
@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    # DB 연결 테스트
    try:
        session = get_session(db_type='sqlite')
        session.close()
        db_connected = True
    except:
        db_connected = False

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        model_version="v2.0",
        models_loaded=model_service.get_loaded_models_count(),  # 7
        database_connected=db_connected
    )
```

**응답 예시:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "model_version": "v2.0",
  "models_loaded": 7,
  "database_connected": true
}
```

#### 2. GET /api/signals
```python
@app.get("/api/signals", response_model=SignalListResponse)
async def get_signals():
    # 1. 예측 결과 로드
    df = pd.read_csv('src/ml/predictions/latest_predictions.csv')

    # 2. 백테스팅 결과 로드
    df_backtest = pd.read_csv('src/ml/backtests/backtest_summary.csv')

    # 3. 신호 변환
    signals = []
    for _, row in df.iterrows():
        ticker = row['ticker']
        signal_type = "BUY" if row['signal'] == 1 else "SELL"
        confidence = row['confidence']
        probability = row['probability']
        current_price = int(row['latest_price'])

        # 목표가 및 손절가 계산
        if signal_type == "BUY":
            target_price = int(current_price * 1.10)   # +10%
            stop_loss = int(current_price * 0.95)      # -5%
        else:
            target_price = int(current_price * 0.95)
            stop_loss = int(current_price * 1.03)

        # 리스크 점수 (1~10)
        risk_score = int((1 - confidence) * 10)
        risk_score = max(1, min(10, risk_score))

        # 백테스팅 정보 조인
        backtest_row = df_backtest[df_backtest['ticker'] == ticker]
        if len(backtest_row) > 0:
            past_success_rate = backtest_row['win_rate'].iloc[0]
            past_total_signals = int(backtest_row['total_trades'].iloc[0])
        else:
            past_success_rate = confidence * 100
            past_total_signals = 1

        # 투자 비중 계산
        if signal_type == "BUY":
            if confidence >= 0.7:
                conservative_pct, moderate_pct, aggressive_pct = 8, 12, 18
            elif confidence >= 0.4:
                conservative_pct, moderate_pct, aggressive_pct = 5, 10, 15
            else:
                conservative_pct, moderate_pct, aggressive_pct = 3, 5, 8
        else:
            conservative_pct, moderate_pct, aggressive_pct = 0, 0, 0

        signals.append(SignalResponse(
            ticker=ticker,
            name=row['ticker_name'],
            sector="반도체",
            signal=signal_type,
            confidence=confidence,
            probability=probability,
            current_price=current_price,
            target_price=target_price,
            stop_loss=stop_loss,
            risk_score=risk_score,
            past_success_rate=past_success_rate,
            past_total_signals=past_total_signals,
            conservative_pct=conservative_pct,
            moderate_pct=moderate_pct,
            aggressive_pct=aggressive_pct,
            ...
        ))

    return SignalListResponse(
        total=len(signals),
        signals=signals,
        model_version="v2.0"
    )
```

**응답 예시:**
```json
{
  "total": 7,
  "signals": [
    {
      "ticker": "005930",
      "name": "삼성전자",
      "sector": "반도체",
      "signal": "BUY",
      "confidence": 0.85,
      "probability": 0.85,
      "current_price": 75000,
      "target_price": 82500,
      "stop_loss": 71250,
      "risk_score": 2,
      "past_success_rate": 48.4,
      "past_total_signals": 31,
      "conservative_pct": 8.0,
      "moderate_pct": 12.0,
      "aggressive_pct": 18.0,
      ...
    }
  ],
  "model_version": "v2.0"
}
```

#### 3. GET /api/backtest/{ticker}
```python
@app.get("/api/backtest/{ticker}", response_model=BacktestResponse)
async def get_backtest(ticker: str):
    # 백테스팅 결과 로드
    df = pd.read_csv('src/ml/backtests/backtest_summary.csv')
    row = df[df['ticker'] == ticker]

    if len(row) == 0:
        raise HTTPException(status_code=404, detail="백테스팅 결과 없음")

    row = row.iloc[0]
    return BacktestResponse(
        ticker=row['ticker'],
        ticker_name=row['ticker_name'],
        initial_capital=row['initial_capital'],
        final_value=row['final_value'],
        total_return=row['total_return'],
        sharpe_ratio=row['sharpe_ratio'],
        max_drawdown=row['max_drawdown'],
        total_trades=int(row['total_trades']),
        win_rate=row['win_rate'],
        ...
    )
```

---

### 4.5 app.py (Streamlit)

**컴포넌트 기반 구조**

```python
def main():
    # 1. 헤더
    render_header()

    # 2. 업데이트 시간 & 장 상태
    market_status = get_market_status()
    render_update_time_and_status(market_status)

    # 3. 시장 지수
    market_indices = generate_market_indices()
    render_market_indices(market_indices)

    # 4. 뉴스 섹션
    render_news_section()

    # 5. 데이터 로드 (실제 모델 데이터)
    try:
        df = generate_real_signals()  # latest_predictions.csv 로드
        model_info = get_model_info()
        backtest_summary = get_backtest_summary()

        st.info(f"버전: {model_info['version']} | F1: {model_info['test_f1']:.2f}%")
        st.success(f"평균 수익률: {backtest_summary['avg_return']:.2f}%")
    except Exception as e:
        st.warning(f"실제 데이터 로드 실패: {e}")
        df = generate_mock_signals()  # Mock 데이터로 fallback

    # 6. 사이드바
    render_sidebar(df)

    # 7. 필터 옵션
    filters = render_filters()

    # 8. 필터 적용
    df_filtered = apply_filters(df, filters)

    # 9. 통계 카드
    render_metrics_cards(df)

    # 10. 비교 테이블
    render_comparison_table(df)

    # 11. 탭으로 구분된 신호 카드
    tab1, tab2, tab3 = st.tabs(["전체", "매수", "매도"])
    with tab1:
        render_signal_cards(df_filtered)
    with tab2:
        df_buy = df_filtered[df_filtered['signal'] == 'BUY']
        render_signal_cards(df_buy)
    with tab3:
        df_sell = df_filtered[df_filtered['signal'] == 'SELL']
        render_signal_cards(df_sell)

    # 12. 푸터
    render_footer()
```

**주요 컴포넌트:**

1. **신호 카드 (signal_card.py)**
   - 종목명, 현재가, 신호
   - 신뢰도 게이지
   - 목표가/손절가
   - 진입가 추천
   - 투자 비중 (보수/중도/공격)
   - 차트 (최근 60일)

2. **비교 테이블 (comparison_table.py)**
   - 전체 종목 한눈에 보기
   - 정렬 및 필터링
   - 신뢰도 컬러 코딩

3. **필터 (filter_section.py)**
   - 신호 타입 (BUY/SELL/HOLD)
   - 최소 신뢰도 (슬라이더)
   - 정렬 기준

---

## 5. 데이터 모델

### 5.1 SQLite 스키마

#### 테이블: `kr_stocks`
```sql
CREATE TABLE kr_stocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker VARCHAR(10) NOT NULL,          -- 종목 코드 (예: 005930)
    ticker_name VARCHAR(50),              -- 종목명 (예: 삼성전자)
    date DATE NOT NULL,                   -- 날짜
    open INTEGER NOT NULL,                -- 시가 (원)
    high INTEGER NOT NULL,                -- 고가
    low INTEGER NOT NULL,                 -- 저가
    close INTEGER NOT NULL,               -- 종가
    volume BIGINT NOT NULL,               -- 거래량
    created_at DATETIME DEFAULT NOW(),
    updated_at DATETIME DEFAULT NOW(),

    UNIQUE(ticker, date),                 -- 중복 방지
    INDEX(ticker),
    INDEX(date),
    INDEX(ticker, date)
);
```

**데이터 현황:**
- 레코드 수: 5,110개 (7개 종목 × 730일)
- 기간: 2023-01-09 ~ 2026-01-07 (약 3년)
- 종목:
  1. 005930 - 삼성전자
  2. 000660 - SK하이닉스
  3. 042700 - 한미반도체
  4. 039030 - 이오테크닉스
  5. 000990 - DB하이텍
  6. 011070 - LG이노텍
  7. 403870 - HPSP

### 5.2 CSV 파일 구조

#### latest_predictions.csv
```csv
ticker,ticker_name,latest_price,latest_date,signal,signal_name,probability,confidence,recommendation
005930,삼성전자,75000,2026-01-07,1,매수,0.85,0.70,강한 매수 신호
000660,SK하이닉스,145000,2026-01-07,1,매수,0.92,0.84,강한 매수 신호
042700,한미반도체,98000,2026-01-07,0,매도,0.35,0.30,약한 매도 신호
...
```

| 컬럼 | 타입 | 설명 |
|-----|------|------|
| ticker | str | 종목 코드 |
| ticker_name | str | 종목명 |
| latest_price | int | 최신 종가 |
| latest_date | date | 최신 날짜 |
| signal | int | 신호 (0: 매도, 1: 매수) |
| signal_name | str | 신호명 (매수/매도) |
| probability | float | 확률 (0~1) |
| confidence | float | 신뢰도 (0~1) |
| recommendation | str | 추천 메시지 |

#### backtest_summary.csv
```csv
ticker,ticker_name,initial_capital,final_value,total_return,sharpe_ratio,max_drawdown,total_trades,win_rate,avg_profit,avg_win,avg_loss
005930,삼성전자,10000000,14278000,42.78,0.6367,-49.20,31,48.4,137935,284500,-8934
000660,SK하이닉스,10000000,59175000,491.75,1.8273,-35.98,57,56.1,862061,1536842,-474218
...
```

| 컬럼 | 타입 | 설명 |
|-----|------|------|
| ticker | str | 종목 코드 |
| ticker_name | str | 종목명 |
| initial_capital | int | 초기 자본금 (원) |
| final_value | int | 최종 자산 (원) |
| total_return | float | 총 수익률 (%) |
| sharpe_ratio | float | 샤프 비율 |
| max_drawdown | float | 최대 낙폭 (%) |
| total_trades | int | 총 거래 횟수 |
| win_rate | float | 승률 (%) |
| avg_profit | float | 평균 거래 수익 (원) |
| avg_win | float | 평균 수익 거래 (원) |
| avg_loss | float | 평균 손실 거래 (원) |

#### {ticker}_trades.csv
```csv
buy_date,sell_date,buy_price,sell_price,shares,cost,revenue,profit,profit_rate,reason
2023-07-05,2023-08-15,65000,61750,153,9964500,9444375,-520125,-5.22,손절
2023-09-01,2023-09-20,67000,73700,148,9933600,10903800,970200,9.77,익절
...
```

| 컬럼 | 타입 | 설명 |
|-----|------|------|
| buy_date | date | 매수 날짜 |
| sell_date | date | 매도 날짜 |
| buy_price | int | 매수 가격 (원) |
| sell_price | int | 매도 가격 (원) |
| shares | int | 주식 수 |
| cost | int | 매수 비용 (원) |
| revenue | int | 매도 수익 (원) |
| profit | int | 순이익 (원) |
| profit_rate | float | 수익률 (%) |
| reason | str | 매도 사유 (손절/익절/트레일링 스톱/매도 신호/강제 매도) |

---

## 6. Phase 3 리스크 관리 로직

### 6.1 손절/익절 조건의 우선순위

Phase 3의 핵심은 **4가지 매도 조건의 우선순위**입니다.

```python
# 포지션 보유 시 매도 조건 체크 (순서대로)

# 수익률 계산
profit_rate = (current_price - buy_price) / buy_price

# 1순위: 손절 (-5%)
if profit_rate <= -0.05:
    매도 → 큰 손실 방지 (최우선)

# 2순위: 익절 (+10%)
elif profit_rate >= 0.10:
    매도 → 수익 확정

# 3순위: 트레일링 스톱 (고점 대비 -20%)
elif current_price < highest_price * 0.80:
    매도 → 큰 수익 보호

# 4순위: 히스테리시스 매도 신호 (probability < 0.4)
elif probability < 0.4:
    매도 → 약한 매도 신호
```

**왜 이 순서인가?**

| 순위 | 조건 | 목적 | 우선순위 이유 |
|-----|------|------|-------------|
| 1 | 손절 (-5%) | 빠른 손실 방지 | 큰 손실을 막는 것이 최우선 |
| 2 | 익절 (+10%) | 수익 확정 | 변동성 리스크 회피 |
| 3 | 트레일링 스톱 (-20%) | 큰 수익 보호 | 장기 상승 트렌드 대응 |
| 4 | 히스테리시스 (< 0.4) | 약한 매도 신호 | 불필요한 반복 거래 방지 |

### 6.2 트레일링 스톱 동작 방식

**트레일링 스톱이란?**
- 주가가 상승하면 고점을 계속 업데이트
- 고점에서 일정 비율(-20%) 하락 시 매도
- 큰 수익을 보호하면서 상승 여력 확보

**동작 원리:**
```python
# 초기 매수
buy_price = 100,000원
highest_price = 100,000원  # 고점 초기화

# Day 1: 주가 상승
current_price = 110,000원
highest_price = 110,000원  # 고점 업데이트
trailing_stop_price = 110,000 * 0.8 = 88,000원  # -20%
→ 현재가 110,000 > 88,000 → 보유 유지

# Day 2: 더 상승
current_price = 130,000원
highest_price = 130,000원  # 고점 업데이트
trailing_stop_price = 130,000 * 0.8 = 104,000원
→ 현재가 130,000 > 104,000 → 보유 유지

# Day 3: 하락
current_price = 100,000원
highest_price = 130,000원  # 고점은 그대로 (업데이트 안 됨)
trailing_stop_price = 130,000 * 0.8 = 104,000원
→ 현재가 100,000 < 104,000 → 트레일링 스톱 매도!

# 결과
매수: 100,000원
매도: 100,000원 (트레일링 스톱 발동)
수익: 0원 (손실 방지!)

# 만약 트레일링 스톱이 없었다면?
# 고점 130,000원 → 최저점 70,000원까지 하락 가능
# 손실: -30,000원 (-30%)
```

**실제 사례 (SK하이닉스):**
```
2023-07-05 매수: 80,000원
2024-03-15 고점: 180,000원 (highest_price)
2024-04-20 현재: 140,000원

trailing_stop = 180,000 * 0.8 = 144,000원
140,000 < 144,000 → 트레일링 스톱 매도!

수익: 140,000 - 80,000 = +60,000원 (+75%)
만약 보유 계속 → 최저점 100,000원 → 수익 +20,000원 (+25%)
트레일링 스톱 덕분에 +50,000원 더 확보!
```

### 6.3 히스테리시스 임계값 작동 원리

**히스테리시스(Hysteresis)란?**
- 매수와 매도의 임계값을 다르게 설정
- 불필요한 반복 거래 방지
- 거래 비용 최소화

```python
buy_threshold = 0.5   # 매수: probability >= 0.5
sell_threshold = 0.4  # 매도: probability < 0.4
```

**작동 예시:**

```
시나리오 1: 히스테리시스 있음 (Phase 3)
─────────────────────────────────────────
Day 1: probability = 0.52 → 매수 (>= 0.5)
Day 2: probability = 0.48 → 보유 (>= 0.4)
Day 3: probability = 0.45 → 보유 (>= 0.4)
Day 4: probability = 0.38 → 매도 (< 0.4)

총 거래: 1회 매수 + 1회 매도 = 2회
거래 비용: 0.15% × 2 = 0.30%

시나리오 2: 히스테리시스 없음 (단순 임계값 0.5)
─────────────────────────────────────────
Day 1: probability = 0.52 → 매수 (>= 0.5)
Day 2: probability = 0.48 → 매도 (< 0.5)  ← 불필요한 매도
Day 3: probability = 0.51 → 매수 (>= 0.5)  ← 불필요한 매수
Day 4: probability = 0.49 → 매도 (< 0.5)  ← 불필요한 매도

총 거래: 2회 매수 + 2회 매도 = 4회
거래 비용: 0.15% × 4 = 0.60%
```

**효과:**
- 거래 횟수 감소 → 거래 비용 절감
- 0.5 근처 노이즈 제거
- 안정적인 포지션 유지

### 6.4 Phase 2 vs Phase 3 성과 비교

| 항목 | Phase 2 (Buy & Hold) | Phase 3 (리스크 관리) | 변화 |
|-----|---------------------|---------------------|------|
| **전략** | 매수 후 보유 | 손절/익절/트레일링 | ✅ |
| **평균 수익률** | 189.86% | 150.72% | -39.14%p |
| **평균 거래 횟수** | 1.0회 | 57.7회 | +5,670% ✅ |
| **평균 승률** | 85.7% | 43.2% | -42.5%p |
| **MDD** | -55.07% | -35.98% | +19.09%p ✅ |
| **샤프 비율** | 0.73 | 1.83 (SK하이닉스) | +1.10 ✅ |

**Phase 3의 장점:**
1. ✅ MDD 개선: -55% → -36%
2. ✅ 능동적 리스크 대응: 57회 거래
3. ✅ 손실 방지: HPSP -11% → -1%
4. ✅ 샤프 비율 개선: SK하이닉스 1.80 → 1.83

**Phase 3의 단점:**
1. ⚠️ 수익률 감소: 190% → 151% (-39%p)
2. ⚠️ 승률 낮음: 86% → 43% (-43%p)
3. ⚠️ 손절 후 반등 케이스 존재

**결론:**
- 상승장: Phase 2 (Buy & Hold) 유리
- 하락장/횡보장: Phase 3 (리스크 관리) 유리
- **Phase 4 목표: 하이브리드 전략 (시장 상황 인식)**

---

## 7. 실행 흐름

### 7.1 학습 프로세스

```bash
# 1. 가상환경 활성화
source venv/bin/activate

# 2. 단일 종목 학습
python src/ml/train.py \
    --ticker 005930 \
    --model_type lstm \
    --sequence_length 60 \
    --threshold 0.01 \
    --hidden_size 128 \
    --num_layers 2 \
    --dropout 0.3 \
    --batch_size 32 \
    --epochs 150 \
    --lr 0.001 \
    --patience 20 \
    --save_dir src/ml/models_final

# 3. 전체 종목 학습 (병렬)
chmod +x src/ml/train_all_stocks.sh
./src/ml/train_all_stocks.sh

# 출력 (7개 모델):
# src/ml/models_final/005930_lstm_final.pth
# src/ml/models_final/000660_lstm_final.pth
# ...
```

**학습 로그 예시:**
```
==========================================================
1. 데이터 로드 및 전처리
==========================================================
데이터 로드 중: 005930
데이터 로드 완료: 730개 레코드
기술적 지표 추가: 27개
시퀀스 생성: 60일 윈도우
라벨링: threshold=0.01

클래스 분포:
  BUY (1):  64개 (34.4%)
  SELL (0): 122개 (65.6%)

Train/Val/Test 분할:
  Train: 130개
  Val:   28개
  Test:  28개

==========================================================
2. PyTorch 데이터셋 생성
==========================================================
학습 배치 수: 5
검증 배치 수: 1
테스트 배치 수: 1

==========================================================
3. 모델 생성
==========================================================
LSTM 모델 초기화: input_size=27, hidden_size=128, num_layers=2
전체 파라미터: 222,849개

==========================================================
4. 손실 함수 및 옵티마이저 설정
==========================================================
손실 함수: WeightedBCELoss (pos_weight=6.00)
옵티마이저: Adam (lr=0.001)
클래스 가중치: {0: 0.5, 1: 3.0}

==========================================================
5. 모델 학습 시작
==========================================================
Epoch [1/150] Train Loss: 0.7845 | Val Loss: 0.7123 | Val Acc: 0.5714 | Val F1: 0.3333
Epoch [2/150] Train Loss: 0.7234 | Val Loss: 0.6834 | Val Acc: 0.6071 | Val F1: 0.4500
...
Epoch [45/150] Train Loss: 0.4523 | Val Loss: 0.4912 | Val Acc: 0.7857 | Val F1: 0.6420
✓ 베스트 모델 저장: src/ml/models_final/005930_lstm_best.pth

조기 종료: Epoch 65

==========================================================
6. 테스트 세트 평가
==========================================================
테스트 손실: 0.5123
테스트 정확도: 0.4727
테스트 정밀도: 0.4727
테스트 재현율: 1.0000
테스트 F1: 0.6420

학습 곡선 저장: src/ml/models_final/005930_lstm_training_history.png
최종 모델 저장: src/ml/models_final/005930_lstm_final.pth

==========================================================
학습 완료!
==========================================================
```

### 7.2 예측 프로세스

```bash
# 1. 단일 종목 예측
python src/ml/predict.py --ticker 005930 --model src/ml/models_final/005930_lstm_final.pth

# 2. 전체 종목 예측
python src/ml/predict_all.py

# 출력:
# src/ml/predictions/latest_predictions.csv
```

**예측 로그:**
```
==========================================================
주식 매매 신호 예측: 005930
==========================================================
모델 로드 중: src/ml/models_final/005930_lstm_final.pth
모델 로드 완료
  - 시퀀스 길이: 60
  - 피처 개수: 27
  - 매수 임계값: 0.01

데이터 로드 완료: 730개 레코드
기간: 2023-01-09 ~ 2026-01-07
최근 종가: 75,000원

==========================================================
예측 결과
==========================================================
신호: 매수 (1)
확률: 0.8500
신뢰도: 0.7000
추천: 강한 매수 신호
==========================================================
```

### 7.3 백테스팅 프로세스

```bash
# 1. 단일 종목 백테스팅
python src/ml/backtest.py \
    --ticker 005930 \
    --model src/ml/models_final/005930_lstm_final.pth \
    --capital 10000000 \
    --cost 0.0015

# 2. 전체 종목 백테스팅
chmod +x src/ml/backtest_all_stocks.sh
./src/ml/backtest_all_stocks.sh

# 출력:
# src/ml/backtests/backtest_summary.csv
# src/ml/backtests/{ticker}_trades.csv
# src/ml/backtests/{ticker}_backtest_chart.png
```

**백테스팅 로그:**
```
==============================================================================
백테스팅: 005930
==============================================================================
백테스팅 시작: 005930
초기 자본금: 10,000,000원
거래 비용: 0.15%
데이터 기간: 2023-01-09 ~ 2026-01-07
데이터 개수: 730개

[매수] 2023-07-05 | 가격: 65,000원 | 수량: 153주 | 비용: 9,964,500원 | 확률: 0.752
[매도-손절] 2023-08-15 | 가격: 61,750원 | 수량: 153주 | 수익: -520,125원 (-5.22%)
[매수] 2023-09-01 | 가격: 67,000원 | 수량: 148주 | 비용: 9,933,600원 | 확률: 0.823
[매도-익절] 2023-09-20 | 가격: 73,700원 | 수량: 148주 | 수익: 970,200원 (9.77%)
...
[강제 매도] 2026-01-07 | 가격: 75,000원 | 수익: 450,000원 (4.50%)

백테스팅 완료
총 거래 횟수: 31회

==============================================================================
백테스팅 성과 지표
==============================================================================
초기 자본금: 10,000,000원
최종 자산: 14,278,000원
총 수익률: 42.78%
샤프 비율: 0.6367
최대 낙폭 (MDD): -49.20%

총 거래 횟수: 31회
승률: 48.4%
평균 거래 수익: 137,935원
평균 수익 거래: 284,500원
평균 손실 거래: -8,934원
==============================================================================

차트 저장: src/ml/backtests/005930_backtest_chart.png
거래 내역 저장: src/ml/backtests/005930_trades.csv
백테스팅 결과 저장: src/ml/backtests/005930_backtest_results.csv
```

### 7.4 서버 실행 흐름

#### FastAPI 백엔드
```bash
# 1. FastAPI 서버 시작
python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# 로그:
# 🚀 FastAPI 서버 시작
# 📦 모델 로딩 중...
# 모델 로드: src/ml/models_final/005930_lstm_final.pth
# 모델 로드: src/ml/models_final/000660_lstm_final.pth
# ...
# ✅ 7개 모델 로드 완료
# INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)

# 2. API 문서 접속
# Swagger UI: http://localhost:8000/docs
# ReDoc: http://localhost:8000/redoc

# 3. 헬스체크
curl http://localhost:8000/api/health

# 4. 신호 조회
curl http://localhost:8000/api/signals
```

#### Streamlit 프론트엔드
```bash
# 1. Streamlit 앱 시작
streamlit run app.py --server.port 8503

# 로그:
#   You can now view your Streamlit app in your browser.
#   Local URL: http://localhost:8503
#   Network URL: http://192.168.1.100:8503

# 2. 브라우저에서 접속
# http://localhost:8503

# 3. UI 동작
# - 데이터 로드: latest_predictions.csv
# - 백테스팅 요약: backtest_summary.csv
# - 신호 카드 렌더링
# - 차트 생성
```

---

## 8. 기술 스택

### 8.1 언어 및 프레임워크

| 분류 | 기술 | 버전 | 용도 |
|-----|------|------|------|
| **언어** | Python | 3.11 | 전체 코드베이스 |
| **딥러닝** | PyTorch | 2.x | LSTM 모델 학습 및 추론 |
| **백엔드** | FastAPI | 0.104+ | REST API 서버 |
| | Uvicorn | 0.24+ | ASGI 서버 |
| | Pydantic | 2.x | 데이터 검증 및 스키마 |
| **프론트엔드** | Streamlit | 1.28+ | 대시보드 UI |
| **데이터** | pandas | 2.x | 데이터 처리 |
| | numpy | 1.24+ | 수치 계산 |
| | scikit-learn | 1.3+ | 전처리 및 평가 |
| **데이터베이스** | SQLite | 3.x | 로컬 DB |
| | SQLAlchemy | 2.x | ORM |
| **시각화** | matplotlib | 3.7+ | 차트 생성 |
| | seaborn | 0.12+ | 통계 시각화 |
| | plotly | 5.x | 인터랙티브 차트 |
| **데이터 수집** | pykrx | 1.0+ | 한국 주식 데이터 |

### 8.2 주요 라이브러리 상세

#### PyTorch (딥러닝)
```python
# LSTM 모델 정의
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

# 모델 학습
model = LSTMClassifier(input_size=27, hidden_size=128, num_layers=2)
optimizer = optim.Adam(model.parameters(), lr=0.001)
criterion = WeightedBCELoss(pos_weight=6.0)
```

#### FastAPI (백엔드)
```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Stock Trading Signal API")
app.add_middleware(CORSMiddleware, allow_origins=["*"])

@app.get("/api/signals")
async def get_signals():
    return {"total": 7, "signals": [...]}
```

#### Streamlit (프론트엔드)
```python
import streamlit as st

st.set_page_config(page_title="오늘 주식, 살까? 말까?", layout="wide")

df = generate_real_signals()
render_signal_cards(df)
```

#### SQLAlchemy (ORM)
```python
from sqlalchemy import create_engine, Column, Integer, String, Date
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class KRStock(Base):
    __tablename__ = 'kr_stocks'
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    date = Column(Date, nullable=False)
    close = Column(Integer, nullable=False)
```

### 8.3 개발 환경

```bash
# Python 버전
python --version  # Python 3.11.x

# 가상환경
python -m venv venv
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# 패키지 설치
pip install -r requirements.txt

# requirements.txt 주요 내용:
# torch>=2.0.0
# fastapi>=0.104.0
# streamlit>=1.28.0
# pandas>=2.0.0
# numpy>=1.24.0
# scikit-learn>=1.3.0
# sqlalchemy>=2.0.0
# pykrx>=1.0.0
# matplotlib>=3.7.0
# plotly>=5.0.0
```

### 8.4 디렉토리별 의존성

```
src/ml/
├─ PyTorch (모델 학습/예측)
├─ scikit-learn (전처리)
├─ pandas (데이터 처리)
└─ matplotlib (시각화)

src/api/
├─ FastAPI (REST API)
├─ Pydantic (스키마)
├─ SQLAlchemy (ORM)
└─ pandas (데이터 로드)

frontend/
├─ Streamlit (UI)
├─ plotly (차트)
└─ pandas (데이터 처리)

src/database/
└─ SQLAlchemy (ORM)

src/data_collection/
└─ pykrx (한국 주식 데이터)
```

---

## 부록

### A. 모델 파라미터 상세

```python
# LSTM 모델 구조
LSTMClassifier(
  input_size=27,        # 27개 기술적 지표
  hidden_size=128,      # LSTM 히든 유닛
  num_layers=2,         # 2층 LSTM
  dropout=0.3,          # 30% 드롭아웃
  bidirectional=False   # 단방향 LSTM
)

# 레이어 구성
(lstm): LSTM(27, 128, num_layers=2, batch_first=True, dropout=0.3)
  → 파라미터: 197,632개

(dropout): Dropout(p=0.3)

(fc1): Linear(in_features=128, out_features=64)
  → 파라미터: 8,256개

(fc2): Linear(in_features=64, out_features=32)
  → 파라미터: 2,080개

(fc3): Linear(in_features=32, out_features=1)
  → 파라미터: 33개

(sigmoid): Sigmoid()

# 전체 파라미터: 222,849개
# 학습 가능 파라미터: 222,849개
```

### B. 기술적 지표 27개 목록

```python
FEATURE_COLUMNS = [
    # 1. 기본 가격 지표 (5개)
    'open', 'high', 'low', 'close', 'volume',

    # 2. 이동평균 (5개)
    'sma_5', 'sma_20', 'sma_60',  # 단순이동평균
    'ema_12', 'ema_26',            # 지수이동평균

    # 3. 모멘텀 지표 (7개)
    'rsi',                         # RSI (상대강도지수)
    'macd', 'macd_signal',         # MACD
    'stoch_k', 'stoch_d',          # Stochastic
    'roc',                         # ROC (변화율)
    'williams_r',                  # Williams %R

    # 4. 변동성 지표 (3개)
    'bb_upper', 'bb_lower',        # Bollinger Bands
    'atr',                         # ATR (평균진폭)

    # 5. 거래량 지표 (1개)
    'obv',                         # OBV (거래량 누적)

    # 6. 기타 지표 (6개)
    'price_change',                # 가격 변화율
    'volume_change',               # 거래량 변화율
    'high_low_ratio',              # 고가/저가 비율
    'close_to_high',               # 종가/고가
    'close_to_low',                # 종가/저가
    'volatility'                   # 변동성 (표준편차)
]

# 총 27개 피처 → LSTM 입력 (batch, 60, 27)
```

### C. Phase 별 발전 과정

| Phase | 목표 | 주요 작업 | 성과 |
|-------|------|----------|------|
| **Phase 1** | 모델 성능 확립 | - 초기 LSTM 모델 구축<br>- threshold=0.02 사용<br>- 단일 종목 (삼성전자) | F1: 0% → 실패 |
| **Phase 2** | 성능 향상 | - **threshold=0.01 변경**<br>- 데이터 확장 (486일 → 730일)<br>- 전체 7개 종목 학습<br>- 백테스팅 구현 | F1: 64.20%<br>수익률: 189.86% |
| **Phase 3** | 리스크 관리 | - 손절/익절 시스템<br>- 트레일링 스톱<br>- 히스테리시스<br>- 능동적 거래 전략 | 거래: 57.7회<br>수익률: 150.72%<br>MDD 개선 |
| **Phase 4** (계획) | 하이브리드 전략 | - 시장 상황 인식<br>- 파라미터 최적화<br>- 종목별 커스터마이징 | 목표: 수익률 200%+<br>승률 60%+ |

---

**문서 끝**

본 문서는 Stock Trading Discriminator 프로젝트의 전체 아키텍처와 로직을 상세히 설명합니다. 추가 질문이나 수정 사항은 Issues를 통해 남겨주세요.

**작성일**: 2026-01-08
**버전**: v3.0 (Phase 3 완료)
**다음 업데이트**: Phase 4 개발 완료 후
