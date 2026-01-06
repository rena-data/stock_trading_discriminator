# 주식 거래 예측 시스템 프로젝트 실행 로드맵

## 🗺 전체 프로젝트 실행 순서 및 타임라인

### 프로젝트 개요
- **기간**: 12주 (약 3개월)
- **방법론**: Agile + MVP 접근
- **주간 작업**: 주 20시간 투입 가정
- **검토 포인트**: 매 2주마다 중간 점검

---

## 📅 Phase별 상세 로드맵

```
┌──────────────────────────────────────────────────────────────┐
│                    Project Timeline                           │
│                      (12 Weeks)                               │
└──────────────────────────────────────────────────────────────┘

Phase 0: 준비 (Week 0)           ████ 완료!
Phase 1: 기초 구축 (Week 1-4)    ░░░░░░░░░░░░░░░░
Phase 2: 모델 개발 (Week 5-8)    ░░░░░░░░░░░░░░░░
Phase 3: 배포/평가 (Week 9-12)   ░░░░░░░░░░░░░░░░
```

---

## ✅ Phase 0: 사전 준비 (이미 완료!)

### 완료된 작업
- ✅ Python 가상환경 초기 설정
- ✅ `.gitignore`, `requirements.txt` 생성
- ✅ 프로젝트 이력 문서 작성
- ✅ 도메인 지식 학습 가이드 작성
- ✅ 기획서 작성 가이드 준비
- ✅ 유저 플로우 설계
- ✅ 환경 셋팅 로드맵 작성

### 다음 단계로 가기 전 체크
□ 도메인 지식 문서 숙독 (`.claude/domain-knowledge.md`)
□ 기획서 초안 작성 시작 결정
□ 환경 셋팅 순서 이해

---

## 🏗 Phase 1: 기초 구축 (Week 1-4)

### 목표
데이터 파이프라인 완성 + 기초 EDA

---

### Week 1: 환경 셋팅 및 데이터 수집

#### 작업 내용

**Day 1-2: PostgreSQL 환경 구축**
```bash
# 작업 리스트
□ PostgreSQL 설치 및 실행 확인
□ 데이터베이스 생성 (stock_trading_db)
□ 스키마 파일 작성 및 테이블 생성
□ Python 연결 테스트
□ .env 파일 설정

# 예상 소요 시간: 4시간
```

**Day 3-4: 데이터 수집 코드 작성**
```python
# src/data/collector.py 작성

"""
기능:
1. pykrx를 사용한 주가 데이터 수집
2. Top 10 종목 자동 선정 (시가총액 기준)
3. PostgreSQL 저장
4. 에러 핸들링 및 로깅
"""

# 목표:
□ collector.py 모듈 완성
□ 단일 종목 데이터 수집 테스트
□ DB 저장 확인
□ 로그 파일 생성 확인

# 예상 소요 시간: 6시간
```

**Day 5-7: Airflow DAG 설정**
```bash
# 작업 리스트
□ Airflow 설치 및 초기화
□ DAG 파일 작성 (stock_data_collection_dag.py)
□ 스케줄 테스트 (수동 트리거)
□ 자동 실행 확인 (평일 16:00)

# 예상 소요 시간: 6시간
```

#### Week 1 산출물
- ✅ PostgreSQL 데이터베이스 가동
- ✅ `src/data/collector.py` 완성
- ✅ Airflow DAG 정상 작동
- ✅ 최소 5개 종목 1개월치 데이터 수집

#### Week 1 마일스톤
🎯 **M1-1**: 데이터가 자동으로 DB에 적재되는가?

---

### Week 2: EDA 및 데이터 분석

#### 작업 내용

**Day 1-3: Jupyter Notebook EDA**
```python
# notebooks/01_exploratory_data_analysis.ipynb

"""
분석 항목:
1. 데이터 기본 통계 (평균, 표준편차, 분포)
2. 결측치 확인 및 처리 방법 결정
3. 이상치 탐지 (IQR, Z-score)
4. 상관관계 분석 (종목 간, 지표 간)
5. 시각화
   - 주가 추이
   - 거래량 변화
   - 등락률 분포
"""

# 목표:
□ EDA 노트북 완성
□ 데이터 품질 리포트 작성
□ 전처리 전략 수립

# 예상 소요 시간: 8시간
```

**Day 4-7: 피처 엔지니어링 설계**
```python
# src/features/engineer.py

"""
생성할 피처:
1. 기술적 지표
   - 이동평균 (MA_5, MA_20, MA_60)
   - RSI (14일)
   - MACD
   - Bollinger Bands
   - OBV (On-Balance Volume)

2. 파생 피처
   - 등락률 (전일 대비 %)
   - 거래량 변화율
   - 가격 변동성 (ATR)

3. 라벨 생성
   - 내일 종가 > 오늘 종가 → BUY (1)
   - 내일 종가 < 오늘 종가 → SELL (0)
   - 변화율 ±1% 이내 → HOLD (2)
"""

# 목표:
□ engineer.py 모듈 완성
□ 전체 피처 생성 테스트
□ 정규화 적용 (MinMaxScaler)

# 예상 소요 시간: 8시간
```

#### Week 2 산출물
- ✅ EDA 노트북 (시각화 포함)
- ✅ `src/features/engineer.py` 완성
- ✅ 피처 데이터셋 CSV 저장

#### Week 2 마일스톤
🎯 **M1-2**: 피처 엔지니어링이 완료되었는가?

---

### Week 3: 데이터 전처리 및 분할

#### 작업 내용

**Day 1-3: 시퀀스 데이터 생성**
```python
# src/data/preprocessor.py

"""
시퀀스 데이터 생성:
- Window Size: 60일 (과거 60일로 내일 예측)
- Stride: 1일
- X shape: (samples, 60, features)
- y shape: (samples, 3)  # BUY/SELL/HOLD One-Hot

예시:
Day 1~60 → Day 61 예측
Day 2~61 → Day 62 예측
...
"""

# 목표:
□ 시퀀스 생성 함수 작성
□ Train/Val/Test 분할 (70/15/15)
□ 시간순 정렬 확인 (Data Leakage 방지)

# 예상 소요 시간: 6시간
```

**Day 4-7: 데이터 파이프라인 통합**
```python
# src/data/pipeline.py

"""
전체 파이프라인 통합:
1. DB에서 데이터 로딩
2. 피처 엔지니어링
3. 시퀀스 생성
4. Train/Val/Test 분할
5. Numpy 파일로 저장

사용법:
python src/data/pipeline.py --ticker 005930 --window 60
→ data/processed/005930_train.npy 생성
"""

# 목표:
□ pipeline.py 완성
□ 전체 파이프라인 실행 테스트
□ 데이터 저장 확인

# 예상 소요 시간: 8시간
```

#### Week 3 산출물
- ✅ `src/data/preprocessor.py` 완성
- ✅ `src/data/pipeline.py` 완성
- ✅ Train/Val/Test 데이터셋 (.npy 파일)

#### Week 3 마일스톤
🎯 **M1-3**: ML 모델에 바로 사용 가능한 데이터가 준비되었는가?

---

### Week 4: 기초 모델 프로토타입

#### 작업 내용

**Day 1-4: Baseline 모델 개발**
```python
# notebooks/02_baseline_model.ipynb

"""
Baseline 모델:
- Random Guess (정확도 ~33%)
- Simple Moving Average Strategy
- Logistic Regression (간단한 ML)

목적:
LSTM 모델과 비교하기 위한 기준선 설정
"""

# 목표:
□ Baseline 모델 3개 구현
□ 성능 평가 (Accuracy, F1-Score)
□ 결과 비교 테이블 작성

# 예상 소요 시간: 8시간
```

**Day 5-7: LSTM 초기 모델**
```python
# src/models/lstm.py

"""
LSTM 아키텍처 (v1):
Input (60, 10) → LSTM(64) → Dropout(0.2)
                → Dense(3, softmax) → Output

학습:
- Optimizer: Adam
- Loss: Categorical Crossentropy
- Metrics: Accuracy, Precision, Recall
- Epochs: 50 (Early Stopping)
"""

# 목표:
□ LSTM 모델 클래스 작성
□ 학습 코드 작성
□ Validation 정확도 60% 이상

# 예상 소요 시간: 8시간
```

#### Week 4 산출물
- ✅ Baseline 성능 리포트
- ✅ `src/models/lstm.py` v1 완성
- ✅ 초기 LSTM 모델 학습 완료

#### Week 4 마일스톤
🎯 **M1-4 (Phase 1 완료)**: LSTM 모델이 Baseline보다 우수한가?

---

### Phase 1 검토 체크리스트

```
□ 데이터 파이프라인이 안정적으로 작동하는가?
□ PostgreSQL에 최소 5개 종목 데이터가 저장되어 있는가?
□ 피처 엔지니어링이 완료되었는가?
□ Train/Val/Test 데이터셋이 준비되었는가?
□ LSTM 초기 모델이 학습되었는가?
□ Validation 정확도가 50% 이상인가?

만약 위 항목 중 하나라도 미달이면 Phase 2로 진행하지 말고 보완!
```

---

## 🤖 Phase 2: 모델 개발 및 최적화 (Week 5-8)

### 목표
고성능 예측 모델 완성 + 백테스팅

---

### Week 5: LSTM 모델 고도화

#### 작업 내용

**Day 1-3: 하이퍼파라미터 튜닝**
```python
# notebooks/03_hyperparameter_tuning.ipynb

"""
튜닝 대상:
1. LSTM Units (32, 64, 128, 256)
2. Dropout Rate (0.1, 0.2, 0.3)
3. Learning Rate (0.001, 0.0001)
4. Batch Size (32, 64, 128)
5. Window Size (30, 60, 90일)

방법:
- Grid Search 또는 Random Search
- Keras Tuner 사용
"""

# 목표:
□ 최적 하이퍼파라미터 발견
□ Validation 정확도 65% 이상

# 예상 소요 시간: 10시간
```

**Day 4-7: 모델 아키텍처 개선**
```python
# src/models/lstm.py (v2)

"""
개선된 아키텍처:
Input (60, 10) → LSTM(128, return_sequences=True)
                → Dropout(0.2)
                → LSTM(64)
                → Dropout(0.2)
                → Dense(32, relu)
                → Dense(3, softmax)

추가 기법:
- Batch Normalization
- Bidirectional LSTM
- Attention Mechanism (선택사항)
"""

# 목표:
□ v2 모델 구현
□ 학습 및 평가
□ v1 vs v2 성능 비교

# 예상 소요 시간: 8시간
```

#### Week 5 산출물
- ✅ 하이퍼파라미터 튜닝 결과 리포트
- ✅ LSTM v2 모델
- ✅ Validation 정확도 개선

---

### Week 6: 앙상블 및 추가 모델

#### 작업 내용

**Day 1-4: Prophet 모델 추가**
```python
# src/models/prophet_model.py

"""
Prophet 모델:
- Facebook의 시계열 예측 라이브러리
- LSTM과 다른 접근법 (Additive Model)
- 앙상블에 활용

특징:
- 추세 + 계절성 자동 감지
- 결측치 처리 우수
"""

# 목표:
□ Prophet 모델 구현
□ LSTM과 독립적으로 평가
□ 예측 결과 저장

# 예상 소요 시간: 6시간
```

**Day 5-7: 앙상블 모델**
```python
# src/models/ensemble.py

"""
앙상블 전략:
1. Voting (Hard/Soft)
   - LSTM + Prophet 결과 결합
   - 다수결 또는 확률 평균

2. Stacking
   - Meta Learner로 최종 예측

3. 가중 평균
   - 각 모델 성능에 따라 가중치 부여
"""

# 목표:
□ 앙상블 모델 구현
□ 단일 모델 대비 성능 향상 확인
□ 최종 모델 선택

# 예상 소요 시간: 10시간
```

#### Week 6 산출물
- ✅ Prophet 모델 완성
- ✅ 앙상블 모델 완성
- ✅ 모델 성능 비교표

---

### Week 7: 백테스팅 시스템 구축

#### 작업 내용

**Day 1-4: 백테스팅 엔진 개발**
```python
# src/models/backtester.py

"""
백테스팅 시스템:
1. 시뮬레이션 설정
   - 초기 자본: 10,000,000원
   - 거래 수수료: 0.015%
   - 세금: 매도 시 0.23%

2. 매매 로직
   - BUY 신호 → 전량 매수
   - SELL 신호 → 전량 매도
   - HOLD 신호 → 보유

3. 성과 지표 계산
   - 누적 수익률
   - 샤프 비율
   - MDD (Maximum Drawdown)
   - 승률
   - 평균 수익/손실
"""

# 목표:
□ 백테스팅 엔진 완성
□ 과거 데이터로 시뮬레이션
□ 수익률 +10% 이상

# 예상 소요 시간: 10시간
```

**Day 5-7: 성과 분석 및 리포트**
```python
# notebooks/04_backtest_analysis.ipynb

"""
분석 내용:
1. 기간별 성과
   - 월별 수익률
   - 분기별 수익률

2. 종목별 성과
   - 어떤 종목에서 잘 작동하는가?

3. 신뢰도별 성과
   - 신뢰도 구간별 승률 차이

4. 시장 상황별 성과
   - 상승장 vs 하락장
"""

# 목표:
□ 백테스팅 리포트 작성
□ 개선 포인트 도출
□ 최종 전략 확정

# 예상 소요 시간: 6시간
```

#### Week 7 산출물
- ✅ `src/models/backtester.py` 완성
- ✅ 백테스팅 리포트
- ✅ 수익률 +10% 이상 달성 확인

#### Week 7 마일스톤
🎯 **M2-1**: 백테스팅에서 수익을 냈는가?

---

### Week 8: 모델 배포 준비

#### 작업 내용

**Day 1-3: 모델 저장 및 로딩**
```python
# src/models/model_manager.py

"""
모델 관리:
1. 학습된 모델 저장 (.h5, .pkl)
2. 모델 버전 관리
3. 모델 로딩 함수
4. 예측 API 함수

파일 구조:
models/
├── lstm_v1_20240106.h5
├── lstm_v2_20240120.h5
├── prophet_20240127.pkl
└── ensemble_20240203.pkl
"""

# 목표:
□ 모델 저장/로딩 시스템 구축
□ 예측 API 함수 작성
□ 단위 테스트 작성

# 예상 소요 시간: 6시간
```

**Day 4-7: 자동화 파이프라인**
```python
# Airflow DAG 추가: model_prediction_dag.py

"""
예측 자동화:
1. 매일 16:00 데이터 수집 후
2. 최신 모델로 예측 실행
3. 결과를 predictions 테이블에 저장
4. 이메일 알림 (선택사항)

스케줄:
- 평일 16:30 (데이터 수집 후 30분 후)
"""

# 목표:
□ 예측 DAG 작성
□ 자동 예측 실행 테스트
□ DB에 예측 결과 저장 확인

# 예상 소요 시간: 8시간
```

#### Week 8 산출물
- ✅ `src/models/model_manager.py` 완성
- ✅ 자동 예측 Airflow DAG
- ✅ 예측 결과 DB 저장 확인

#### Week 8 마일스톤
🎯 **M2-2 (Phase 2 완료)**: 자동 예측 시스템이 작동하는가?

---

### Phase 2 검토 체크리스트

```
□ LSTM 모델 정확도 65% 이상인가?
□ 백테스팅 수익률 +10% 이상인가?
□ 샤프 비율 1.0 이상인가?
□ 자동 예측 파이프라인이 작동하는가?
□ 모델이 안정적으로 저장/로딩되는가?

모든 항목 통과 시 Phase 3로 진행!
```

---

## 🚀 Phase 3: 배포 및 평가 (Week 9-12)

### 목표
웹 서비스 배포 + 유저 피드백 수집 + 최종 평가

---

### Week 9: 대시보드 개발

#### 작업 내용

**Day 1-4: Streamlit 대시보드**
```python
# app.py

"""
페이지 구성:
1. 홈 (대시보드)
   - Top 10 종목 테이블
   - 실시간 업데이트 (자동 새로고침)

2. 종목 상세
   - 가격 차트
   - 기술적 지표
   - 예측 신호 및 근거
   - 과거 예측 정확도

3. 백테스팅
   - 성과 지표
   - 거래 내역
   - 수익 곡선

4. About
   - 프로젝트 소개
   - 면책 조항
"""

# 목표:
□ 전체 페이지 구현
□ 디자인 개선 (CSS)
□ 로컬 테스트 완료

# 예상 소요 시간: 12시간
```

**Day 5-7: GA4 연동**
```python
# GA4 태그 추가

"""
추적 이벤트:
1. page_view
2. view_stock_detail
3. set_alert
4. add_to_watchlist
5. share

구현:
- Streamlit에 Google Analytics 스크립트 삽입
- components.html() 사용
"""

# 목표:
□ GA4 속성 생성
□ 추적 코드 삽입
□ 이벤트 테스트

# 예상 소요 시간: 4시간
```

#### Week 9 산출물
- ✅ 완성된 Streamlit 대시보드
- ✅ GA4 연동 완료

---

### Week 10: 배포

#### 작업 내용

**Day 1-3: Streamlit Cloud 배포 (MVP)**
```bash
# 무료 배포 (Phase 1)

"""
Streamlit Cloud:
1. GitHub 저장소 연결
2. app.py 지정
3. requirements.txt 자동 설치
4. 무료 도메인 할당 (yourapp.streamlit.app)

장점:
- 무료
- 간단한 배포
- HTTPS 자동

단점:
- 커스텀 도메인 불가
- 리소스 제한
"""

# 목표:
□ GitHub에 코드 푸시
□ Streamlit Cloud 연결
□ 배포 성공
□ 접속 테스트

# 예상 소요 시간: 4시간
```

**Day 4-7: AWS 배포 (선택사항)**
```bash
# 프로덕션 배포 (Phase 2)

"""
AWS EC2 배포:
1. EC2 인스턴스 생성 (t3.medium)
2. Docker 컨테이너 배포
3. Nginx 리버스 프록시
4. SSL 인증서 (Let's Encrypt)
5. 도메인 연결

비용:
- EC2: ~$30/월
- RDS: ~$15/월
- 도메인: ~$12/년
"""

# 목표 (선택사항):
□ EC2 인스턴스 설정
□ Docker 이미지 빌드
□ 도메인 연결

# 예상 소요 시간: 10시간
```

#### Week 10 산출물
- ✅ 대시보드 온라인 배포
- ✅ 접속 가능한 URL

#### Week 10 마일스톤
🎯 **M3-1**: 웹사이트가 정상 작동하는가?

---

### Week 11: 유저 테스트 및 피드백

#### 작업 내용

**Day 1-3: 베타 테스트**
```bash
# 테스트 유저 모집

"""
목표:
- 10~20명의 테스터 확보

방법:
1. 지인 요청
2. 온라인 커뮤니티 공유 (클리앙, 네이트판 등)
3. LinkedIn 포스팅

피드백 수집:
- Google Form 설문
- 직접 인터뷰 (5명)
"""

# 수집할 피드백:
□ 사용성 (UI/UX)
□ 신뢰도 (예측 결과 믿을 만한가?)
□ 추가 기능 요청
□ 버그 리포트

# 예상 소요 시간: 6시간
```

**Day 4-7: GA4 데이터 분석**
```python
# notebooks/05_user_behavior_analysis.ipynb

"""
분석 항목:
1. 트래픽 분석
   - DAU (Daily Active Users)
   - 페이지뷰
   - 평균 체류 시간

2. 유저 행동
   - 가장 많이 본 종목
   - 클릭률 (BUY vs SELL 신호)
   - 이탈률

3. 전환율
   - 알림 설정 비율
   - 공유하기 비율

4. 인사이트 도출
   - 어떤 기능이 인기 있는가?
   - 개선이 필요한 부분은?
"""

# 목표:
□ GA4 데이터 추출
□ 분석 노트북 작성
□ 인사이트 리포트

# 예상 소요 시간: 8시간
```

#### Week 11 산출물
- ✅ 유저 피드백 리포트
- ✅ GA4 분석 리포트
- ✅ 개선 사항 목록

---

### Week 12: 최종 평가 및 문서화

#### 작업 내용

**Day 1-3: 프로젝트 최종 평가**
```markdown
# 평가 항목

## 1. 기술적 목표 달성도
□ 데이터 파이프라인 안정성: ____%
□ 모델 정확도: ____%
□ 백테스팅 수익률: ____%
□ 배포 안정성: ____%

## 2. 비기술적 목표 달성도
□ 유저 수: _____명
□ 평균 체류 시간: _____분
□ 피드백 수집: _____건

## 3. 학습 목표 달성도
□ End-to-End ML 경험: 완료 / 미완료
□ 도메인 지식 습득: ___/10점
□ 배포 경험: 완료 / 미완료
```

**Day 4-7: 문서화 및 포트폴리오**
```markdown
# 최종 산출물

1. README.md 업데이트
   - 프로젝트 소개
   - 주요 기능
   - 기술 스택
   - 성과 지표
   - 설치 및 실행 방법

2. 기술 블로그 작성
   - Medium 또는 Notion
   - 프로젝트 회고
   - 배운 점 / 아쉬운 점
   - 개선 방향

3. GitHub 정리
   - 코드 정리
   - 주석 추가
   - 라이선스 추가
   - Contributors 감사 인사

4. 발표 자료 (선택사항)
   - PPT 제작
   - 데모 영상 촬영
```

#### Week 12 산출물
- ✅ 최종 평가 리포트
- ✅ 완성된 README.md
- ✅ 기술 블로그 포스트
- ✅ 발표 자료 (선택사항)

#### Week 12 마일스톤
🎯 **M3-2 (프로젝트 완료)**: 모든 산출물이 완성되었는가?

---

## 📊 전체 타임라인 요약

```
┌─────┬────────────────────────────┬─────────────────┐
│Week │ 주요 작업                   │  핵심 산출물    │
├─────┼────────────────────────────┼─────────────────┤
│  1  │ 환경 셋팅, 데이터 수집      │ Airflow DAG     │
│  2  │ EDA, 피처 엔지니어링        │ engineer.py     │
│  3  │ 데이터 전처리, 분할         │ pipeline.py     │
│  4  │ Baseline 모델, LSTM v1     │ lstm.py v1      │
├─────┼────────────────────────────┼─────────────────┤
│  5  │ 하이퍼파라미터 튜닝         │ LSTM v2         │
│  6  │ Prophet, 앙상블            │ ensemble.py     │
│  7  │ 백테스팅 시스템             │ backtester.py   │
│  8  │ 자동화 파이프라인           │ 예측 DAG        │
├─────┼────────────────────────────┼─────────────────┤
│  9  │ 대시보드 개발               │ app.py          │
│ 10  │ 배포                       │ 온라인 URL      │
│ 11  │ 유저 테스트, 분석           │ 피드백 리포트   │
│ 12  │ 최종 평가, 문서화           │ 블로그 포스트   │
└─────┴────────────────────────────┴─────────────────┘
```

---

## 🎯 핵심 성공 지표 (KPI)

### 기술적 지표
- ✅ 모델 정확도: **60% 이상** (상승/하락/보합 3분류)
- ✅ 백테스팅 수익률: **+10% 이상**
- ✅ 샤프 비율: **1.0 이상**
- ✅ 데이터 파이프라인 안정성: **99% 이상**

### 서비스 지표
- ✅ 배포 안정성: **24/7 가동**
- ✅ 평균 응답 시간: **3초 이내**
- ✅ DAU: **10명 이상** (초기 목표)

### 학습 지표
- ✅ End-to-End ML 프로젝트 완수
- ✅ 유저 피드백 **10건 이상** 수집
- ✅ 기술 블로그 **1편 이상** 작성

---

## ⚠️ 리스크 관리 및 대응

### 예상 리스크 및 완화 전략

```
┌─────────────────────┬────────┬─────────────────────┐
│ 리스크              │ 발생률 │ 완화 전략           │
├─────────────────────┼────────┼─────────────────────┤
│ 모델 정확도 미달     │  높음  │ 앙상블, 피처 추가   │
│ 데이터 수집 실패     │  중간  │ pykrx API 우선 사용 │
│ 배포 지연            │  중간  │ Streamlit Cloud 우선│
│ 유저 모집 실패       │  낮음  │ 지인 네트워크 활용  │
│ 시간 부족            │  높음  │ MVP 범위 축소       │
└─────────────────────┴────────┴─────────────────────┘
```

### 주간 점검 항목

매주 일요일 점검:
```
□ 이번 주 목표 달성률: ____%
□ 다음 주 우선순위 3가지 선정
□ 블로커(차단 요소) 있는가?
□ 범위 조정 필요한가?
```

---

## 🔄 Agile 방법론 적용

### 2주 스프린트

```
Sprint 1 (Week 1-2): 데이터 파이프라인
Sprint 2 (Week 3-4): 기초 모델
Sprint 3 (Week 5-6): 모델 고도화
Sprint 4 (Week 7-8): 백테스팅
Sprint 5 (Week 9-10): 배포
Sprint 6 (Week 11-12): 평가
```

### 스프린트 회고

각 스프린트 종료 시:
```
1. 잘한 점 (Keep)
2. 개선할 점 (Problem)
3. 시도할 것 (Try)
```

---

## 📚 참고 자료 및 학습 리소스

### 주식 도메인
- 📖 "주식투자 무작정 따라하기"
- 🎥 유튜브: 삼프로TV, 신사임당

### ML/시계열
- 📖 "Hands-On Machine Learning"
- 🎓 Coursera: "Sequences, Time Series and Prediction"
- 📝 TensorFlow Time Series Tutorial

### 배포
- 📖 "Designing Data-Intensive Applications"
- 🎓 AWS Certified Solutions Architect

---

## ✅ 최종 체크리스트

프로젝트 시작 전:
```
□ 도메인 지식 문서 읽기
□ 환경 셋팅 완료
□ 기획서 초안 작성
□ 일정 확보 (주 20시간)
```

프로젝트 진행 중:
```
□ 매주 일요일 회고
□ 코드 커밋 (최소 주 2회)
□ 문서 업데이트 (project-history.md)
```

프로젝트 종료 후:
```
□ 최종 평가 리포트 작성
□ GitHub 정리
□ 기술 블로그 발행
□ 포트폴리오 추가
```

---

## 🎉 다음 단계

**지금 바로 시작하세요!**

```bash
# 1. PostgreSQL 설치
brew install postgresql@15

# 2. 데이터베이스 생성
psql postgres
CREATE DATABASE stock_trading_db;

# 3. 첫 번째 데이터 수집 테스트
python test_data_collection.py

# 4. 작업 이력 업데이트
# .claude/project-history.md 파일에 진행 상황 기록
```

---

**핵심 메시지**:
- 완벽한 계획보다 **실행**이 중요합니다
- **작은 것부터 시작**하고 점진적으로 확장하세요 (MVP!)
- 막히면 **범위를 줄이되**, 포기하지 마세요
- **문서화**를 게을리하지 마세요 (미래의 나를 위해!)

**행운을 빕니다! 🚀**
