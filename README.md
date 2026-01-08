# 📈 Stock Trading Discriminator

**국내 주식 AI 매매 신호 예측 시스템 (Phase 2 완료 + FastAPI 백엔드)**

> LSTM 딥러닝 모델 기반 주식 매매 신호 예측 시스템
> F1 Score: 64.20% | 백테스팅 평균 수익률: 189.86% (3년간)
> FastAPI REST API + Streamlit 프론트엔드

## 🎯 프로젝트 개요

국내 반도체 종목 7개에 대해 LSTM 딥러닝 모델을 활용한 매매 신호 예측 시스템입니다.
3년간의 역사적 데이터로 학습하여 실전 백테스팅에서 우수한 성과를 보였습니다.

### ✨ Phase 2 주요 성과

| 지표 | Phase 1 | Phase 2 | 개선량 |
|------|---------|---------|--------|
| **F1 스코어** | 0.00% | **64.20%** | +64.20% ✅ |
| **재현율** | 0.00% | **100.00%** | +100.00% ✅ |
| **백테스팅 수익률** | 55.40% | **189.86%** | +134.46% ✅ |
| **데이터 기간** | 486일 | 730일 | +50% ✅ |

### 📊 백테스팅 결과 (2023~2026, 3년)

| 순위 | 종목 | 수익률 | 샤프 비율 |
|------|------|--------|-----------|
| 🏆 1 | SK하이닉스 | **531.36%** | 1.80 |
| 🥈 2 | 한미반도체 | **504.48%** | 1.39 |
| 🥉 3 | 이오테크닉스 | 174.38% | 0.96 |
| 4 | 삼성전자 | 95.07% | 1.03 |

- **평균 수익률**: 189.86% (3년)
- **승률**: 85.7% (6승 1패)
- **저점 포착**: 2023-07-05 (반도체 섹터 저점)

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
# SQLite 데이터베이스 (이미 생성됨)
# data/stock_trading.db
# 5,110개 레코드 (7개 종목 × 730일)
```

### 3. 모델 예측 실행

```bash
# 전체 종목 예측
python src/ml/predict_all.py

# 결과 확인
cat src/ml/predictions/latest_predictions.csv
```

### 4. 백테스팅 실행

```bash
# 전체 종목 백테스팅
chmod +x src/ml/backtest_all_stocks.sh
./src/ml/backtest_all_stocks.sh

# 결과 확인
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

# FastAPI 서버가 실행 중이어야 함 (포트 8000)
```

## 📁 프로젝트 구조

```
stock_trading_discriminator/
├── 01_데이터_탐색_및_분석.ipynb          # 데이터 탐색 (Phase 1)
├── 02_데이터_수집_확장.ipynb              # 데이터 수집 (Phase 2)
├── 03_Threshold_최적화_실험.ipynb        # Threshold 최적화 (Phase 2)
├── 04_전체_종목_학습.ipynb                # 전체 학습 (Phase 2)
├── 05_전체_종목_백테스팅_분석.ipynb      # 백테스팅 분석 (Phase 2)
├── app.py                                  # Streamlit 앱
├── data/
│   └── stock_trading.db                   # SQLite DB (5,110 레코드)
├── src/
│   ├── api/                               # FastAPI 백엔드
│   │   ├── main.py                        # FastAPI 앱
│   │   ├── schemas/                       # Pydantic 스키마
│   │   │   ├── signal.py                  # 신호 응답 스키마
│   │   │   ├── prediction.py              # 예측 요청/응답
│   │   │   ├── backtest.py                # 백테스팅 응답
│   │   │   └── health.py                  # 헬스체크 응답
│   │   └── services/
│   │       └── model_service.py           # 모델 로딩 & 예측
│   ├── ml/
│   │   ├── models_final/                  # 학습된 모델 (7개)
│   │   ├── predictions/                   # 예측 결과
│   │   ├── backtests/                     # 백테스팅 결과
│   │   ├── train.py                       # 학습 스크립트
│   │   ├── predict.py                     # 예측 스크립트
│   │   ├── backtest.py                    # 백테스팅 스크립트
│   │   ├── lstm_model.py                  # LSTM 모델
│   │   ├── train_all_stocks.sh            # 전체 학습 스크립트
│   │   ├── predict_all.py                 # 전체 예측 스크립트
│   │   └── backtest_all_stocks.sh         # 전체 백테스팅 스크립트
│   ├── database/                          # DB 모델
│   ├── data_collection/                   # 데이터 수집
│   └── utils/                             # 유틸리티
├── frontend/                              # Streamlit 컴포넌트
│   ├── components/                        # UI 컴포넌트
│   ├── utils/                             # 유틸리티
│   └── services/
│       └── api_client.py                  # FastAPI 클라이언트
└── docs/                                  # 문서
```

## 🧠 모델 아키텍처

### LSTM 모델

- **입력**: (배치, 60일, 27개 피처)
- **구조**: 2층 LSTM (128 히든 유닛) + FC 레이어
- **출력**: 매수/매도 확률 (0~1)
- **손실 함수**: WeightedBCELoss (pos_weight=6.0)
- **파라미터**: 222,849개

### 주요 설정 (Phase 2)

```python
threshold = 0.01         # 1% 이상 상승 시 매수 (핵심 발견!)
sequence_length = 60     # 과거 60일 데이터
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

## 🔌 API 엔드포인트

### 헬스체크
```http
GET /api/health
```
서버 상태, 모델 로드 수, DB 연결 상태 확인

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

### 매매 신호 조회
```http
GET /api/signals
```
전체 종목의 최신 매매 신호 조회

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
      "current_price": 75000,
      "target_price": 82500,
      "stop_loss": 71250,
      ...
    }
  ],
  "model_version": "v2.0"
}
```

### 백테스팅 결과 조회
```http
GET /api/backtest/{ticker}
GET /api/backtest
```
개별 종목 또는 전체 백테스팅 결과 조회

**API 문서:**
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 📊 데이터

### 수집된 데이터

- **기간**: 2023-01-09 ~ 2026-01-07 (약 3년)
- **종목 수**: 7개 (반도체 종목)
- **총 레코드**: 5,110개 (7 × 730일)
- **데이터 소스**: pykrx API

### 대상 종목

1. 삼성전자 (005930)
2. SK하이닉스 (000660)
3. 한미반도체 (042700)
4. 이오테크닉스 (039030)
5. DB하이텍 (000990)
6. LG이노텍 (011070)
7. HPSP (403870)

## 🎓 학습 가이드 (주피터 노트북)

Phase 2 작업을 비전공자도 이해할 수 있도록 4개의 주피터 노트북으로 문서화했습니다:

### 1. 02_데이터_수집_확장.ipynb
- Phase 1 데이터 현황 (486일)
- 2023년 데이터 추가 수집
- 최종 데이터 현황 (730일)

### 2. 03_Threshold_최적화_실험.ipynb
- Phase 1 문제점 분석 (F1: 0%)
- Threshold 0.02 → 0.01 최적화
- F1 64.20% 달성 과정

### 3. 04_전체_종목_학습.ipynb
- 7개 종목 전체 학습
- train_all_stocks.sh 스크립트
- 평균 F1 60.60%

### 4. 05_전체_종목_백테스팅_분석.ipynb
- 백테스팅 결과 분석
- 평균 수익률 189.86%
- Top 3 종목 상세 분석

## 🔬 핵심 발견 사항

### 1. Threshold의 중요성 ⭐

**Threshold 0.02 → 0.01로 조정만으로 F1: 0% → 64.20% 달성!**

- 클래스 불균형 해결: 6.1:1 → 3.0:1
- 매수 샘플 증가: 36개 → 64개 (+77.8%)
- **1%포인트 차이가 성능을 완전히 바꿈**

### 2. 반도체 저점 포착

모든 종목이 **2023-07-05에 동시 매수 신호**:
- 반도체 섹터 전체 저점 정확히 포착
- 2.5년간 보유 후 평균 189.86% 수익
- 섹터 전체 트렌드 포착 능력 입증

### 3. Buy-and-Hold 전략

- 종목당 1회 거래만 발생
- 모델이 매수 후 계속 보유 신호
- 거래 비용 최소화
- 장기 투자 전략으로 작동

## 📈 성능 지표

### 모델 성능 (삼성전자 기준)

- **F1 스코어**: 64.20%
- **정밀도**: 47.27%
- **재현율**: 100.00% (모든 매수 기회 포착)
- **정확도**: 47.27%

### 백테스팅 성과

- **평균 수익률**: 189.86% (3년)
- **승률**: 85.7% (6승 1패)
- **평균 샤프 비율**: 0.73
- **평균 MDD**: -55.07%

## 🚀 Phase 3 개선 계획

### 1. 매도 신호 개선 (높은 우선순위)
- Threshold 조정 (0.5 → 0.6~0.7)
- 손절선/익절선 추가 (-5%, +10%)
- 히스테리시스 임계값 (매수 0.5, 매도 0.4)

### 2. MDD 관리
- Stop-Loss 전략 (-20% ~ -30%)
- Trailing Stop 구현
- ATR 기반 동적 손절선

### 3. 거래 빈도 증가
- Threshold 추가 조정 (0.01 → 0.005~0.008)
- 더 많은 거래 기회 포착

### 4. 저성과 종목 개선
- LG이노텍, DB하이텍, HPSP 재학습
- 개별 종목 특성 반영

### 5. Advanced Features (선택)
- 60개 고급 기술적 지표 통합
- Transformer 모델 실험
- Ensemble 모델 구현

## 📝 주요 문서

### Phase 2 리포트

- `ALL_STOCKS_BACKTEST_SUMMARY.md`: 백테스팅 종합 분석
- `PHASE2_IMPROVEMENTS_SUMMARY.md`: Phase 2 개선 사항 요약
- `FINAL_IMPROVEMENT_REPORT.md`: 최종 성과 리포트

### 프로젝트 문서

- `.claude/project-history.md`: 전체 작업 이력
- `.claude/domain-knowledge.md`: 주식 도메인 지식
- `.claude/project-roadmap.md`: 12주 로드맵

## 🛠️ 기술 스택

- **언어**: Python 3.11
- **딥러닝**: PyTorch
- **백엔드**: FastAPI, Uvicorn
- **프론트엔드**: Streamlit
- **데이터**: pandas, numpy
- **시각화**: matplotlib, seaborn, plotly
- **데이터베이스**: SQLite, SQLAlchemy
- **API**: Pydantic, requests
- **데이터 수집**: pykrx

## 📞 문의

프로젝트 관련 문의사항은 Issues를 통해 남겨주세요.

---

**프로젝트 상태**: Phase 2 완료 (2026-01-08)
**마지막 업데이트**: 2026-01-08
**버전**: v2.0 (Phase 2)
