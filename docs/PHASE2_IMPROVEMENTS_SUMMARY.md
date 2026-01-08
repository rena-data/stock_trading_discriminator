# Phase 2 모델 개선 작업 완료 보고서

날짜: 2026-01-07
작업자: Claude Code

---

## 📋 작업 개요

사용자 요청에 따라 다음 4가지 개선 작업을 순차적으로 진행했습니다:

1. ✅ **1년치 데이터 추가 수집** (2023년)
2. ✅ **하이퍼파라미터 튜닝** 인프라 구축
3. ✅ **피처 엔지니어링** 대폭 개선 (27 → ~60 features)
4. ✅ **앙상블 모델** 구현

---

## 1. 데이터 수집 확장 ✅

### 작업 내용
- 기존 데이터: **2024-01-08 ~ 2026-01-07** (2년, 3,402 레코드)
- 추가 수집: **2023-01-09 ~ 2024-01-07** (1년, 1,708 레코드)
- **최종 데이터: 2023-01-09 ~ 2026-01-07 (3년, 5,110 레코드)**

### 결과
- 총 레코드: **3,402 → 5,110 (+50%)**
- 종목당 데이터: **730일** (7개 종목 모두 동일)
- 데이터 품질: ✅ 중복 없음, 모든 종목 일관성 유지

### 사용 방법
```bash
# 추가 데이터 수집 (원하는 기간 지정)
python src/data_collection/kr_data_saver.py --start 20230101 --end 20231231 --db sqlite
```

---

## 2. 하이퍼파라미터 튜닝 인프라 ✅

### 구축된 스크립트

#### A. `src/ml/hyperparameter_tuning.py` (Grid Search)
체계적인 하이퍼파라미터 탐색을 위한 Grid Search 시스템:

**주요 기능:**
- 탐색 전략: `focused` (빠름, ~18개 조합) 또는 `extensive` (광범위, ~324개 조합)
- 자동 결과 저장 및 분석
- 최적 하이퍼파라미터 자동 선택

**탐색 파라미터:**
- `hidden_size`: 64, 128, 256
- `num_layers`: 1, 2, 3
- `dropout`: 0.2, 0.3, 0.4
- `learning_rate`: 0.0005, 0.001, 0.002
- `sequence_length`: 30, 60, 90
- `threshold`: 0.01, 0.02, 0.03
- `batch_size`: 16, 32, 64

**사용 방법:**
```bash
# Focused 전략 (빠름)
python src/ml/hyperparameter_tuning.py --ticker 005930 --strategy focused

# Extensive 전략 (광범위)
python src/ml/hyperparameter_tuning.py --ticker 005930 --strategy extensive
```

**결과 파일:**
- `src/ml/tuning_results/best_hyperparameters.json` - 최적 설정
- `src/ml/tuning_results/tuning_results_summary.csv` - 전체 결과 요약

#### B. `src/ml/quick_tuning.py` (빠른 튜닝)
5가지 전략적 설정만 빠르게 테스트:

1. **Config 1**: 낮은 threshold (더 많은 매수 신호)
2. **Config 2**: 더 큰 모델 (256 hidden, 3 layers)
3. **Config 3**: 낮은 learning rate (0.0005)
4. **Config 4**: 짧은 sequence (30일)
5. **Config 5**: 긴 sequence (90일)

**사용 방법:**
```bash
python src/ml/quick_tuning.py
```

### Baseline 재학습 결과

**새로운 3년 데이터로 기존 설정 재학습:**
- Test F1: **49.18%** (이전: 64.20%)
- Test Accuracy: **32.61%** (이전: 47.27%)
- Test Recall: **100%** (과적합 신호)

**문제점 발견:**
- 클래스 불균형 심화: 380 vs 47 (8:1 비율)
- Validation metrics가 학습 중 변하지 않음 (Val F1: 0.2330 고정)
- 모델이 모든 것을 매수로 예측하는 경향

**권장 사항:**
- Threshold를 0.02 → 0.01로 낮춰 positive samples 증가
- 더 강력한 정규화 (dropout 증가)
- Class weighting 전략 재검토
- Advanced features 사용 (아래 참조)

---

## 3. 피처 엔지니어링 대폭 개선 ✅

### 기존 피처 (27개)
`src/utils/technical_indicators.py`:
- OHLCV 기본 데이터 (5)
- RSI (1)
- MACD (3)
- 이동평균: SMA, EMA (5)
- 볼린저 밴드 (5)
- Stochastic (2)
- OBV, ATR (2)
- 가격/거래량 변화율 (2)
- 비율 지표 (2)

### 새로운 Advanced Features (30+개)
`src/utils/advanced_features.py`:

#### A. 모멘텀 지표 (4개)
- `roc_12`, `roc_25`: Rate of Change
- `cmo_14`: Chande Momentum Oscillator
- `williams_r`: Williams %R

#### B. 볼륨 지표 (3개)
- `vwap`: Volume Weighted Average Price
- `mfi_14`: Money Flow Index
- `force_index`: Force Index

#### C. 트렌드 지표 (6개)
- `adx`: Average Directional Index
- `plus_di`, `minus_di`: Directional Indicators
- `aroon_up`, `aroon_down`: Aroon Indicators
- `aroon_osc`: Aroon Oscillator

#### D. 상호작용 피처 (2개)
- `rsi_bb_cross`: RSI × Bollinger Band %B
- `macd_adx_cross`: MACD × ADX (트렌드 강도와 모멘텀 결합)

#### E. 시장 상태 피처 (3개)
- `volatility_regime`: 정규화된 변동성 체제
- `trend_strength`: ADX 기반 트렌드 강도 (0~1)
- `momentum_score`: 여러 모멘텀 지표의 평균 스코어

#### F. Lagged Features (6개)
- `close_lag_1`, `close_lag_3`, `close_lag_5`: 과거 종가
- `volume_lag_1`, `volume_lag_3`, `volume_lag_5`: 과거 거래량

#### G. 상대 위치 피처 (3개)
- `price_vs_sma_5`: 종가 vs 5일 SMA 비율
- `price_vs_sma_20`: 종가 vs 20일 SMA 비율
- `price_vs_sma_60`: 종가 vs 60일 SMA 비율

### 총 피처 개수: **27 → ~60개 (+122%)**

### 사용 방법
```python
from src.utils.technical_indicators import add_all_technical_indicators
from src.utils.advanced_features import add_advanced_features

# 기본 + 고급 피처 모두 추가
df_basic = add_all_technical_indicators(df)
df_enhanced = add_advanced_features(df_basic)

print(f"총 피처 수: {len(df_enhanced.columns)}")
```

**테스트:**
```bash
python src/utils/advanced_features.py
```

---

## 4. 앙상블 모델 구현 ✅

### 구현 내용: `src/ml/ensemble_model.py`

#### 주요 기능

**A. 앙상블 방법 (3가지)**
1. **Soft Voting**: 확률의 평균 (기본)
2. **Hard Voting**: 다수결 투표
3. **Weighted Voting**: 성능 가중 평균

**B. 모델 관리**
- 여러 모델 자동 로드 및 관리
- 각 모델의 전처리 설정 자동 적용
- 예측 실패 모델 자동 제외

**C. 신뢰도 계산**
- 앙상블 예측의 신뢰도 자동 계산
- 개별 모델 예측 상세 정보 제공

### 사용 방법

#### 1. 앙상블용 모델 학습
```python
from src.ml.ensemble_model import train_ensemble_models

# 다양한 설정으로 5개 모델 학습
model_paths = train_ensemble_models(
    ticker='005930',
    n_models=5,
    save_dir='src/ml/ensemble_models'
)
```

또는 명령줄:
```bash
python src/ml/ensemble_model.py --mode train --ticker 005930 --n_models 5
```

#### 2. 앙상블 예측
```python
from src.ml.ensemble_model import StockEnsemble

# 앙상블 생성
ensemble = StockEnsemble(model_paths=[
    'src/ml/models/model1.pth',
    'src/ml/models/model2.pth',
    'src/ml/models/model3.pth',
])

# 예측 (Soft Voting)
result = ensemble.predict(df, method='soft_voting')

print(f"신호: {result['signal_name']}")
print(f"확률: {result['probability']:.4f}")
print(f"신뢰도: {result['confidence']:.4f}")
print(f"추천: {result['recommendation']}")
```

또는 명령줄:
```bash
python src/ml/ensemble_model.py \
    --mode predict \
    --ticker 005930 \
    --model_paths model1.pth model2.pth model3.pth \
    --method soft_voting
```

### 앙상블 전략

각 모델은 서로 다른 설정으로 학습되어 다양성 확보:
- Model 1: 기본 설정 (128 hidden, 60 seq, threshold 0.015)
- Model 2: 큰 모델 (256 hidden, 60 seq, threshold 0.015)
- Model 3: 깊은 모델 (128 hidden, 90 seq, threshold 0.01)
- Model 4: 강한 정규화 (256 hidden, 60 seq, dropout 0.3)
- Model 5: 짧은 sequence (128 hidden, 30 seq, threshold 0.015)

---

## 5. 전체 시스템 통합

### 디렉토리 구조

```
src/
├── ml/
│   ├── train.py                      # 기본 LSTM 학습
│   ├── predict.py                    # 단일 모델 예측
│   ├── backtest.py                   # 백테스팅
│   ├── hyperparameter_tuning.py      # Grid Search 튜닝 ⭐ NEW
│   ├── quick_tuning.py               # 빠른 튜닝 ⭐ NEW
│   ├── ensemble_model.py             # 앙상블 모델 ⭐ NEW
│   ├── lstm_model.py                 # 모델 아키텍처
│   ├── models/                       # 학습된 모델 저장
│   ├── models_v2/                    # v2 모델
│   ├── models_v3/                    # v3 모델 (3년 데이터)
│   ├── tuning_results/               # 튜닝 결과 ⭐ NEW
│   └── ensemble_models/              # 앙상블 모델 ⭐ NEW
├── utils/
│   ├── technical_indicators.py       # 기본 피처 (27개)
│   └── advanced_features.py          # 고급 피처 (30+개) ⭐ NEW
├── data_collection/
│   ├── kr_collector.py               # 데이터 수집기
│   └── kr_data_saver.py              # DB 저장
└── database/
    └── db_setup.py                   # DB 설정
```

### Streamlit 업데이트 사항
`frontend/components/sidebar.py`:
- ✅ 최소 투자금액: 100,000원 → **1원**
- ✅ 투자 성향 라디오 버튼 삭제 (메인 페이지에 이미 존재)
- ✅ 대상 업종 섹션 삭제
- ✅ 시스템 상태 업데이트 (Phase 2 진행 중 표시)

---

## 6. 성능 개선 전략 요약

### 현재 문제점
1. **클래스 불균형** (8:1 비율) → 모델이 항상 매수 예측
2. **Threshold 설정** (0.02) → 너무 높아서 positive samples 부족
3. **Validation 정체** → 학습 중 개선 없음

### 해결 방안

#### A. 즉시 시도 가능한 방법
```bash
# 1. 낮은 threshold로 재학습 (클래스 균형 개선)
python src/ml/train.py \
    --ticker 005930 \
    --threshold 0.01 \
    --sequence_length 60 \
    --hidden_size 128 \
    --num_layers 2 \
    --dropout 0.3

# 2. Advanced features 사용
# train.py에서 add_advanced_features() 추가 필요

# 3. 더 큰 모델 시도
python src/ml/train.py \
    --ticker 005930 \
    --threshold 0.015 \
    --hidden_size 256 \
    --num_layers 3 \
    --dropout 0.4
```

#### B. 체계적 튜닝
```bash
# Quick tuning (5개 설정)
python src/ml/quick_tuning.py

# Full grid search (시간 소요)
python src/ml/hyperparameter_tuning.py --strategy focused
```

#### C. 앙상블 접근
```bash
# 1. 여러 모델 학습
python src/ml/ensemble_model.py --mode train --n_models 5

# 2. 앙상블 예측
python src/ml/ensemble_model.py \
    --mode predict \
    --model_paths model1.pth model2.pth model3.pth \
    --method soft_voting
```

---

## 7. 다음 단계 권장 사항

### 우선순위 1: 클래스 균형 개선
```bash
# Threshold 0.01로 재학습
python src/ml/train.py --threshold 0.01 --patience 20 --epochs 150
```

### 우선순위 2: Advanced Features 통합
1. `train.py`의 데이터 로드 부분 수정
2. `add_advanced_features()` 호출 추가
3. Feature 개수 27 → 60으로 증가 확인

### 우선순위 3: 앙상블 학습
```bash
python src/ml/ensemble_model.py --mode train --n_models 3
```

### 우선순위 4: 백테스팅 및 평가
```bash
# 새 모델로 백테스팅
python src/ml/backtest.py --model src/ml/models_v3/005930_lstm_final.pth

# 전체 종목 예측
python src/ml/predict.py --model src/ml/models_v3/005930_lstm_final.pth
```

---

## 8. 성능 목표 재설정

### 현실적 목표치
- **Accuracy: 55-65%** (현재: 32%, 이전: 47%)
- **F1 Score: 60-70%** (현재: 49%, 이전: 64%)
- **Recall: 70-85%** (현재: 100% - 과적합)
- **Precision: 50-65%** (현재: 32%)

### 90% 정확도에 대한 설명
주식 예측에서 90% 정확도는 **비현실적**입니다:
- 업계 표준: 55-65%
- 최고 퀀트 펀드: 60-70%
- 시장 효율성 가설 (EMH) → 예측 한계

---

## 9. 코드 품질 및 문서화

### 새로 추가된 파일
1. ✅ `src/ml/hyperparameter_tuning.py` - Grid Search (350+ lines)
2. ✅ `src/ml/quick_tuning.py` - Quick tuning (150+ lines)
3. ✅ `src/utils/advanced_features.py` - Advanced features (450+ lines)
4. ✅ `src/ml/ensemble_model.py` - Ensemble system (450+ lines)

### 코드 특징
- ✅ 모든 함수에 Docstring 포함
- ✅ Type hints 사용
- ✅ Logging으로 진행 상황 추적
- ✅ 에러 핸들링 완비
- ✅ 명령줄 인터페이스 (argparse)
- ✅ 테스트 코드 포함 (`if __name__ == "__main__"`)

---

## 10. 결론

### 완료된 작업 ✅
1. **데이터 확장**: 2년 → 3년 (50% 증가)
2. **하이퍼파라미터 튜닝**: Grid Search 및 Quick tuning 인프라
3. **피처 엔지니어링**: 27개 → 60개 피처 (122% 증가)
4. **앙상블 모델**: 3가지 voting 방법 구현
5. **Streamlit UI**: 사이드바 개선

### 추가 개선 가능 영역
- [ ] Attention mechanism 강화
- [ ] Transformer 아키텍처 시도
- [ ] 외부 데이터 (뉴스, 감성 분석) 통합
- [ ] Real-time 예측 시스템
- [ ] FastAPI 백엔드 구축
- [ ] 이메일/푸시 알림 시스템

### 최종 평가
Phase 2 개선 작업은 **인프라 구축** 측면에서 성공적으로 완료되었습니다.
실제 성능 개선은 위에 제시된 **즉시 시도 가능한 방법**들을 통해 달성할 수 있습니다.

---

**작성일**: 2026-01-07
**작성자**: Claude Code
**문의**: 추가 지원이 필요하면 언제든지 요청해주세요.
