# 📈 Stock Trading Discriminator

**국내 반도체 7종목 AI 매매 신호 예측 및 실전 정량 백테스트·포트폴리오 시뮬레이션 시스템**

> LSTM 딥러닝 기반 매매 신호 예측 + Walk-Forward 시계열 검증 + 실전 거래비용 반영 백테스트
> 7종목 포트폴리오(동일비중·역변동성·정기 리밸런싱) + 손절×익절 OOS 그리드 서치 + FastAPI & Streamlit 대시보드
> 품질 검증: `pytest` **50 passed** | `ruff` **0 errors** (CI 대상) | GitHub Actions CI 적용

> [!WARNING]
> **면책 조항 (Disclaimer)**
> 본 프로젝트는 국내 반도체 7개 종목의 과거 3년(2023~2026) 역사적 주가 데이터를 활용한 **연구·학습 목적의 백테스팅 및 시뮬레이션 시스템**입니다.
> 대시보드 및 문서에 표시되는 수익률·샤프 비율 등의 수치는 과거 구간 시뮬레이션(또는 내장 데모 시뮬레이션) 결과이며 미래 수익을 보장하지 않습니다. **실제 투자 권유나 실거래 조언이 아니며**, 모든 투자 판단과 책임은 사용자 본인에게 있습니다.

---

## 🎯 프로젝트 개요

국내 반도체 대표 7종목에 대해 LSTM 딥러닝 모델로 매매 신호를 예측하고, 실전 거래 환경(수수료·KRX 매도세·슬리피지)과 리스크 제어(손절·익절·트레일링 스톱)를 반영해 전략과 포트폴리오를 정량적으로 검증하는 프로젝트입니다.

초기 Phase 1~3에서 LSTM 모델 학습·리스크 관리·FastAPI/Streamlit 기본 구조를 구축한 데 이어, 최신 업그레이드에서는 **Look-ahead Bias 차단(Walk-Forward & OOS 분할)**, **다종목 포트폴리오 백테스트 및 리밸런싱**, **파라미터 그리드 서치 히트맵**, **실전 Streamlit 시뮬레이터**, **CI 자동 검증**까지 완성했습니다.

---

## 🚀 최신 핵심 업그레이드

### 1. Walk-Forward 시계열 검증 & 실전 비용 반영 백테스트 (`src/evaluation.py`)
- **Zero Look-Ahead Walk-Forward 분할 (`generate_walk_forward_splits`)**: `train < val < test` 시간순을 엄격히 강제하며, `expanding`/`rolling` 윈도우 모드와 라벨 구간 중첩 방지를 위한 **Purge/Embargo Gap(`purge_gap`)** 을 지원합니다.
- **실전 거래비용 & 리스크 제어 백테스트 (`run_realistic_backtest`, `BacktestConfig`)**:
  - 증권사 수수료(`commission_rate`, 기본 `0.015%`, 매수·매도 양방향)
  - KRX 증권거래세(`sell_tax_rate`, 기본 `0.18%`, 매도 시)
  - 불리한 체결 슬리피지(`slippage_rate`, 기본 `0.05%`, 양방향)
  - 손절(`stop_loss`), 익절(`take_profit`), 트레일링 스톱(`trailing_stop`), 히스테리시스(`buy_threshold`/`sell_threshold`)
- **위험조정 성과 및 벤치마크 비교 (`compute_performance_metrics`)**: 총 수익률, CAGR, 연환산 **Sharpe Ratio**, 최대 낙폭(**MDD**), 승률, Profit Factor, 총 거래비용을 **Buy & Hold 벤치마크** 대비 초과수익(`excess_return_pct`) 및 MDD 차이(`mdd_delta_pct`)와 함께 산출합니다.

### 2. 7종목 반도체 포트폴리오 백테스트 & 리밸런싱 (`src/portfolio_backtest.py`)
- **결측일 가상 체결 방지**: 종목별 실제 관측 거래일에서만 매매를 체결한 뒤 합집합 거래 캘린더에 플랫 이월(carry-forward) 정렬합니다.
- **비중 배분 전략**:
  - **동일비중 (`equal`)**
  - **역변동성 비중 (`inverse_vol`)**: 매매 시작 전 프리-백테스트 웜업 구간(`vol_lookback`, 기본 20거래일) 데이터만 사용하여 Look-ahead 없이 변동성을 추정합니다.
- **주기적 리밸런싱 (`rebalance_freq`: `none` / `monthly` / `quarterly`)**:
  - 월간·분기 캘린더 경계에서 목표 비중으로 재조정하며, 리밸런싱 횟수(`rebalance_count`)와 누적 회전율(`total_turnover`)을 추적합니다.
  - **주식 보유분(Security-only) 기준 비용 계산**: 실제 주식 매수/매도 발생분(`inv_ratio`)에만 수수료·매도세·슬리피지를 부과하고, 현금 간 재배분에는 비용을 부과하지 않습니다.
- **포트폴리오 분석 지표**: 섹터 동일비중 Buy & Hold 대비 자산곡선, 종목별 수익 기여도(`per_stock_contribution`), 종목 간 일별 수익률 **상관관계 매트릭스(`correlation_matrix`)** 를 제공합니다.

### 3. 손절 × 익절 파라미터 그리드 서치 & OOS 검증 (`src/grid_search.py`)
- **2D 파라미터 탐색 (`run_stop_take_grid_search`)**: 실전 거래비용이 반영된 상태에서 손절(Stop-Loss) × 익절(Take-Profit) 조합별 Sharpe Ratio·수익률·MDD 매트릭스를 산출합니다.
- **시간순 OOS(Out-of-Sample) 분할 검증**: `train_ratio`(예: 70% 학습 / 30% 테스트)를 지정하면 학습 구간에서만 최적 조합을 선택하고, 미관측 테스트 구간에서 OOS 성과를 독립 검증해 과적합과 Look-ahead 편향을 방지합니다.
- **Plotly Sharpe 히트맵**: 각 조합의 Sharpe Ratio와 누적 수익률을 인터랙티브 히트맵으로 시각화합니다.

### 4. Streamlit 인터랙티브 대시보드 고도화 (`app.py`, `frontend/components/`)
- **`🎛️ 실전 백테스트 시뮬레이터` (`frontend/components/backtest_simulator.py`)**:
  - **1-Click 전략 프리셋**: `🛡️ 보수형`(-3% / +8% / 트레일링 10%), `⚖️ 균형형`(-5% / +12% / 트레일링 15%), `🚀 공격형`(-8% / +20% / 트레일링 25%)
  - **실시간 슬라이더**: 수수료·매도세·슬리피지 및 손절/익절/트레일링 스탑 즉각 조정
  - **시각화**: 전략 vs Buy & Hold 누적 수익률 오버레이 차트, Drawdown(Underwater) 차트, 확장형 **손절×익절 Sharpe 히트맵(70/30 OOS 분할 토글 포함)**, 체결 내역 상세 테이블
- **`📊 7종목 포트폴리오 비교` (`frontend/components/portfolio_backtest_panel.py`)**:
  - 비중 배분(동일비중 / 역변동성), 리밸런싱 주기(무조정 / 월간 / 분기), 종목 멀티셀렉트 및 거래비용 설정
  - 포트폴리오 vs 섹터 Buy & Hold 자산곡선, 종목 간 수익률 상관관계 히트맵, 리밸런싱 회전율·비용 요약, 종목별 비중 및 수익 기여도 테이블

### 5. 테스트 및 CI 품질 보증 (`tests/`, `.github/workflows/ci.yml`)
- **단위 테스트 (`pytest`)**: **50 passed**
  - `tests/test_evaluation.py`: Walk-Forward 무누수·Purge Gap, 거래비용·슬리피지, Sharpe/MDD/벤치마크 지표 검증
  - `tests/test_portfolio_backtest.py`: 7종목 포트폴리오 비중·웜업 무누수·상관관계·결측일 처리 검증
  - `tests/test_grid_search_and_rebalance.py`: 손절×익절 그리드 서치·OOS 분할·월간/분기 리밸런싱 회전율 및 security-only 비용 검증
  - `tests/test_simulator_ui.py`: 시뮬레이터 차트/드로우다운 데이터 및 데모 생성기 검증
- **정적 분석 (`ruff`)**: CI 대상(`src/evaluation.py`, `src/portfolio_backtest.py`, `src/grid_search.py`, `src/backtesting`, `tests`) **0 errors**
- **GitHub Actions CI**: `.github/workflows/ci.yml`에서 Python 3.11 기준으로 `main` 및 `feat/**` 푸시·PR마다 Ruff 린트와 Pytest를 자동 실행합니다.

---

## ⚡ 빠른 시작

### 1. 환경 설정

```bash
# 가상환경 활성화
source venv/bin/activate

# 패키지 설치
pip install -r requirements.txt
```

### 2. 데이터베이스 확인

```bash
# SQLite 데이터베이스
# data/stock_trading.db
# 5,110개 레코드 (7개 종목 × 730일)
```

### 3. 테스트 및 린트 실행 (CI 동일 기준)

```bash
# 개발/검증 도구 설치 (requirements.txt에 미포함)
pip install ruff pytest

# Ruff 린트 검사 (0 errors)
ruff check src/evaluation.py src/portfolio_backtest.py src/grid_search.py src/backtesting tests

# Pytest 단위 테스트 (50 passed)
pytest -q
```

### 4. 모델 예측 및 기존 백테스팅 실행

```bash
# 전체 종목 예측
python src/ml/predict_all.py
cat src/ml/predictions/latest_predictions.csv

# 전체 종목 백테스팅
chmod +x src/ml/backtest_all_stocks.sh
./src/ml/backtest_all_stocks.sh
cat src/ml/backtests/backtest_summary.csv
```

### 5. FastAPI 백엔드 서버 실행

```bash
# FastAPI 서버 시작 (포트 8000)
source venv/bin/activate
python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# API 문서 확인
# http://localhost:8000/docs (Swagger UI)
# http://localhost:8000/redoc (ReDoc)
```

### 6. Streamlit 대시보드 실행

```bash
# Streamlit 앱 시작 (포트 8503)
streamlit run app.py --server.port 8503

# 참고: 로컬 백테스트 CSV가 없는 환경에서도 시뮬레이터·포트폴리오 탭은 내장 데모 데이터로 동작합니다.
```

---

## 📁 프로젝트 구조

```text
stock_trading_discriminator/
├── .github/
│   └── workflows/
│       └── ci.yml                               # GitHub Actions CI (Ruff + Pytest)
├── 01_데이터_탐색_및_분석.ipynb                  # 데이터 탐색 (Phase 1)
├── 02_데이터_수집_확장.ipynb                     # 데이터 수집 (Phase 2)
├── 03_Threshold_최적화_실험.ipynb                # Threshold 최적화 (Phase 2)
├── 04_전체_종목_학습.ipynb                       # 전체 학습 (Phase 2)
├── 05_전체_종목_백테스팅_분석.ipynb              # 백테스팅 분석 (Phase 2)
├── app.py                                       # Streamlit 메인 앱 (5개 탭 구성)
├── data/
│   └── stock_trading.db                         # SQLite DB (5,110 레코드)
├── src/
│   ├── evaluation.py                            # Walk-Forward 분할, 실전 비용 백테스트, Sharpe/MDD/B&H 지표
│   ├── portfolio_backtest.py                    # 7종목 포트폴리오, 역변동성 웜업, 리밸런싱, 상관관계 엔진
│   ├── grid_search.py                           # 손절×익절 2D 그리드 서치 & 시간순 OOS 검증
│   ├── backtesting/
│   │   └── simulator_ui.py                      # 시뮬레이터용 데모 생성 및 Drawdown/Equity 유틸
│   ├── api/                                     # FastAPI 백엔드
│   │   ├── main.py                              # FastAPI 앱
│   │   ├── schemas/                             # Pydantic 스키마 (signal, prediction, backtest, health)
│   │   └── services/
│   │       └── model_service.py                 # 모델 로딩 & 예측
│   ├── ml/
│   │   ├── models_final/                        # 학습된 모델 (7개)
│   │   ├── predictions/                         # 예측 결과
│   │   ├── backtests/                           # 백테스팅 결과
│   │   ├── train.py / predict.py / backtest.py  # 학습·예측·백테스트 스크립트
│   │   ├── lstm_model.py                        # LSTM 모델 정의
│   │   └── train_all_stocks.sh / predict_all.py / backtest_all_stocks.sh
│   ├── database/                                # DB 모델
│   ├── data_collection/                         # 데이터 수집 (pykrx)
│   └── utils/                                   # 유틸리티
├── frontend/                                    # Streamlit UI 모듈
│   ├── components/
│   │   ├── backtest_simulator.py                # 🎛️ 실전 백테스트 시뮬레이터 + Sharpe 히트맵
│   │   ├── portfolio_backtest_panel.py          # 📊 7종목 포트폴리오 비교 + 상관관계 히트맵
│   │   ├── signal_card.py / comparison_table.py / metrics_cards.py
│   │   └── header.py / sidebar.py / filter_section.py / market_status.py / news_section.py / footer.py
│   ├── utils/                                   # 시장 상태·모델 데이터 유틸리티
│   └── services/
│       └── api_client.py                        # FastAPI 클라이언트
├── tests/                                       # 단위 테스트 (50 passed)
│   ├── test_evaluation.py
│   ├── test_portfolio_backtest.py
│   ├── test_grid_search_and_rebalance.py
│   └── test_simulator_ui.py
└── docs/                                        # 프로젝트 문서
```

---

## 🧠 모델 아키텍처

### LSTM 모델

- **입력**: `(배치, 60일, 27개 피처)`
- **구조**: 2층 LSTM (128 히든 유닛) + FC 레이어
- **출력**: 매수/매도 확률 (0~1)
- **손실 함수**: `WeightedBCELoss (pos_weight=6.0)`
- **파라미터**: 222,849개

### 주요 하이퍼파라미터 (Phase 2 기준)

```python
threshold = 0.01         # 1% 이상 상승 시 매수 라벨링
sequence_length = 60     # 과거 60일 시퀀스
hidden_size = 128        # LSTM 히든 유닛
num_layers = 2           # LSTM 레이어 수
dropout = 0.3            # 드롭아웃
batch_size = 32
epochs = 150
learning_rate = 0.001
patience = 20            # 조기 종료
```

### 기술적 지표 (27개)

- **기본 지표**: Open, High, Low, Close, Volume
- **이동평균**: SMA (5, 20, 60), EMA (12, 26)
- **모멘텀**: RSI, MACD, 스토캐스틱
- **변동성**: 볼린저 밴드, ATR
- **거래량**: OBV
- **기타**: 가격 변화율, 거래량 변화율 등

---

## 📊 데이터셋 및 대상 종목

- **기간**: 2023-01-09 ~ 2026-01-07 (약 3년)
- **종목 수**: 7개 (국내 반도체 섹터)
- **총 레코드**: 5,110개 (7종목 × 730일)
- **데이터 소스**: `pykrx` API

| # | 종목명 | 티커 |
|---|--------|------|
| 1 | 삼성전자 | `005930` |
| 2 | SK하이닉스 | `000660` |
| 3 | 한미반도체 | `042700` |
| 4 | 이오테크닉스 | `039030` |
| 5 | DB하이텍 | `000990` |
| 6 | LG이노텍 | `011070` |
| 7 | HPSP | `403870` |

---

## 📈 역사적 연구 백테스트 기록 (Phase 2 vs Phase 3)

> 아래 수치는 Phase 2~3 당시 3년 역사적 데이터(2023~2026) 기준 단일 종목 연구 실험 기록입니다. 실전 거래비용(수수료·매도세·슬리피지) 및 OOS 검증 조건에서의 결과는 `🎛️ 실전 백테스트 시뮬레이터` 및 `📊 7종목 포트폴리오 비교` 탭에서 직접 파라미터를 조정해 확인할 수 있습니다.

### Phase 2 vs Phase 3 비교

| 지표 | Phase 2 (Buy & Hold 성향) | Phase 3 (규칙 기반 리스크 관리) | 변화 |
|------|---------------------------|----------------------------------|------|
| **평균 수익률** | 189.86% | **150.72%** | -39.14%p |
| **평균 거래 횟수** | 1.0회 | **57.7회** | +5,670% |
| **평균 승률** | 85.7% | **43.2%** | -42.5%p |
| **거래 전략** | 장기 보유 중심 | **손절(-5%)·익절(+10%)·트레일링(-20%)·히스테리시스** | 능동적 대응 |

### Phase 3 주요 종목 결과 (3년 과거 데이터 기준)

| 순위 | 종목 | 수익률 | 샤프 비율 | 거래 횟수 | 승률 |
|------|------|--------|-----------|-----------|------|
| 1 | SK하이닉스 | 491.75% | 1.83 | 57회 | 56.1% |
| 2 | 한미반도체 | 321.92% | 1.14 | 74회 | 43.2% |
| 3 | 이오테크닉스 | 239.74% | 1.20 | 81회 | 45.7% |
| 4 | 삼성전자 | 42.78% | 0.64 | 31회 | 48.4% |

### 핵심 연구 발견
1. **Threshold 민감도**: 매수 라벨 기준을 `0.02 → 0.01`로 조정해 클래스 불균형(6.1:1 → 3.0:1)을 완화하면서 삼성전자 기준 F1 Score가 `0% → 64.20%`로 개선되었습니다.
2. **리스크 관리 트레이드오프**: 상승 추세에서는 장기 보유가 유리하고, 변동성·조정 구간에서는 손절/익절 및 포트폴리오 역변동성 배분·리밸런싱이 낙폭 방어에 유리함을 확인했습니다.

---

## 🔌 API 엔드포인트

- **헬스체크**: `GET /api/health` — 서버 상태, 로드된 모델 수(7개), DB 연결 상태 반환
- **매매 신호 조회**: `GET /api/signals` — 전체 7종목의 최신 매매 신호, 신뢰도, 목표가, 손절가 반환
- **백테스팅 결과 조회**: `GET /api/backtest`, `GET /api/backtest/{ticker}` — 전체 또는 개별 종목 백테스팅 요약 반환
- **API 문서**: Swagger UI (`http://localhost:8000/docs`), ReDoc (`http://localhost:8000/redoc`)

---

## 🎓 학습 가이드 (주피터 노트북)

| 노트북 | 주요 내용 |
|--------|-----------|
| `01_데이터_탐색_및_분석.ipynb` | 초기 주가 데이터 탐색 및 기술적 지표 분석 |
| `02_데이터_수집_확장.ipynb` | 2023년 데이터 추가 수집 (486일 → 730일 확장) |
| `03_Threshold_최적화_실험.ipynb` | Threshold `0.02 → 0.01` 최적화 및 F1 `64.20%` 달성 과정 |
| `04_전체_종목_학습.ipynb` | 7개 종목 일괄 학습(`train_all_stocks.sh`) 및 성능 요약 |
| `05_전체_종목_백테스팅_분석.ipynb` | 7개 종목 백테스팅 결과 및 Top 3 상세 분석 |

---

## 🛠️ 기술 스택

- **언어**: Python 3.11
- **딥러닝**: PyTorch
- **정량 백테스트 & 분석**: NumPy, Pandas (`src/evaluation.py`, `src/portfolio_backtest.py`, `src/grid_search.py`)
- **백엔드**: FastAPI, Uvicorn, Pydantic
- **프론트엔드 & 시각화**: Streamlit, Plotly, Matplotlib, Seaborn
- **데이터베이스 & 수집**: SQLite, SQLAlchemy, pykrx
- **테스트 & 품질 관리**: Pytest (50 passed), Ruff (0 errors), GitHub Actions CI

---

## 📞 문의

프로젝트 관련 문의사항이나 개선 제안은 GitHub Issues를 통해 남겨주세요.
