# Stock Trading Discriminator

**국내외 주식 AI 매매 신호 예측 시스템**

> 90% 이상의 정확도로 실제 매매가 가능한 수준의 주식 예측 시스템

## 🎯 프로젝트 개요

이 프로젝트는 **한국 및 해외 주식 시장**에서 데이터 기반 매매 신호를 예측하는 End-to-End ML 시스템입니다. LSTM, Transformer 등 최첨단 딥러닝 모델과 앙상블 기법을 활용하여 **90% 이상의 예측 정확도**를 목표로 합니다.

### 핵심 목표
- ✅ **국내 주식** (코스피, 코스닥) 데이터 수집 및 예측
- ✅ **해외 주식** (미국, 중국, 일본 등) 데이터 수집 및 예측
- ✅ ML 모델 정확도 **90% 이상** 달성
- ✅ 실제 매매 가능한 수준의 신뢰성 확보
- ✅ 대시보드를 통한 실시간 매매 신호 제공

## ⚡ 빠른 시작 (Quick Start)

### 1단계: 환경 설정

```bash
# 가상환경 활성화
source venv/bin/activate

# 패키지 설치
pip install -r requirements.txt

# 환경 변수 설정
cp .env.example .env
# .env 파일을 편집하여 PostgreSQL 정보 입력
```

### 2단계: PostgreSQL 설치 및 데이터베이스 생성

```bash
# macOS (Homebrew)
brew install postgresql@15
brew services start postgresql@15

# 데이터베이스 생성
psql postgres
CREATE DATABASE stock_trading;
\q
```

### 3단계: 데이터 수집 실행

```bash
# 전체 파이프라인 실행 (최초 1회)
python -m src.data_collection.pipeline

# 결과: 미국 Mag7 + 한국 HBM 종목 1년치 데이터 수집
```

### 📖 상세 가이드

전체 설치 과정은 **[SETUP_GUIDE.md](SETUP_GUIDE.md)**를 참고하세요.

---

## 시작하기

### 필수 요구사항
- Python 3.8 이상
- PostgreSQL 12 이상
- pip (Python 패키지 관리자)

## 프로젝트 구조

```
stock_trading_discriminator/
├── .claude/              # AI 작업 이력
│   └── project-history.md
├── docs/                 # 📚 프로젝트 문서 (9개)
│   ├── 01-domain-knowledge.md
│   ├── 02-project-proposal-guide.md
│   ├── 03-user-flow-and-setup.md
│   ├── 04-development-roadmap.md
│   ├── 05-achieving-90-percent-accuracy.md
│   ├── 06-global-stock-data-collection.md
│   ├── 07-global-trading-strategies-2025-2026.md  # ChatGPT 검증
│   ├── 08-implementation-priority-strategies.md
│   └── 09-verified-strategies-2025-2026.md  # ⭐ 최종 전략
├── src/                  # ✅ 소스 코드 (Week 1 완성)
│   ├── data_collection/
│   │   ├── us_collector.py       # 미국 주식 수집기
│   │   ├── kr_collector.py       # 한국 주식 수집기
│   │   └── pipeline.py           # 통합 파이프라인
│   ├── database/
│   │   ├── models.py             # PostgreSQL 스키마
│   │   └── connection.py         # DB 연결 관리
│   ├── strategies/               # 전략 구현 (Week 2)
│   ├── backtesting/              # 백테스팅 (Week 3-4)
│   └── utils/
├── tests/                # 테스트 코드
├── venv/                 # Python 가상환경
├── .env.example          # 환경 변수 템플릿
├── .gitignore
├── requirements.txt      # ✅ 패키지 의존성 (pykrx 추가됨)
├── SETUP_GUIDE.md        # ⭐ 설치 및 실행 가이드
└── README.md            # 프로젝트 개요 (현재 파일)
```

## 🌟 주요 기능

### Phase 1 (Week 1-4): 기초 구축
- 📊 **국내외 주식 데이터 자동 수집** (pykrx, yfinance, Alpha Vantage)
- 🔄 **데이터 파이프라인 자동화** (Apache Airflow)
- 📈 **기술적 지표 생성** (RSI, MACD, 이동평균선 등 100개 이상)
- 🗄️ **PostgreSQL 데이터베이스 구축**

### Phase 2 (Week 5-8): 모델 개발
- 🤖 **최첨단 ML 모델**: LSTM, Transformer, XGBoost 앙상블
- 🎯 **90% 정확도 달성 전략** 실행
- 💰 **백테스팅 시스템** (Sharpe Ratio, MDD 계산)
- 📊 **예측 성능 검증** (과거 3년 데이터)

### Phase 3 (Week 9-12): 배포 및 평가
- 🖥️ **실시간 대시보드** (Top 10 종목, 매매 신호)
- 📱 **웹 애플리케이션 배포** (Streamlit/FastAPI)
- 📊 **GA4 유저 행동 분석**
- 🚀 **실전 매매 적용 준비**

## 👤 사용자 흐름 (User Flow)

### 간단 버전

```
백엔드 (자동화)                  프론트엔드 (사용자)
─────────────                    ───────────────
📊 데이터 수집                   👤 웹사이트 접속
   (매일 자동)                      │
   │                                ▼
   ▼                           📊 Top 10 확인
🤖 ML 예측                        - 매수 추천 5개
   (Buy/Sell)                     - 매도 추천 5개
   │                                │
   ▼                                ▼
💾 PostgreSQL 저장              📈 종목 상세 페이지
                                   - 예측 근거
                                   - 목표가/손절가
                                   │
                                   ▼
                                💡 의사결정
                                   → 증권사 앱에서 매매
```

**상세 플로우**: [docs/03-user-flow-and-setup.md](docs/03-user-flow-and-setup.md)

---

## 개발 가이드

### 가상환경 사용
작업 시작 전 항상 가상환경을 활성화하세요:
```bash
source venv/bin/activate  # macOS/Linux
```

### 코드 품질 관리
```bash
# 코드 포매팅
black .

# 린팅 검사
flake8 src/

# 테스트 실행
pytest tests/
```

## 📚 프로젝트 문서

전체 문서는 [`docs/` 폴더](docs/)에 있습니다:

### 기획 문서 (Phase 0)
1. **[01-domain-knowledge.md](docs/01-domain-knowledge.md)** - 주식 도메인 기초 지식
2. **[02-project-proposal-guide.md](docs/02-project-proposal-guide.md)** - 프로젝트 기획서 작성 가이드
3. **[03-user-flow-and-setup.md](docs/03-user-flow-and-setup.md)** - 유저 플로우 및 환경 셋팅
4. **[04-development-roadmap.md](docs/04-development-roadmap.md)** - 12주 개발 로드맵
5. **[05-achieving-90-percent-accuracy.md](docs/05-achieving-90-percent-accuracy.md)** ⭐ - 90% 정확도 달성 전략
6. **[06-global-stock-data-collection.md](docs/06-global-stock-data-collection.md)** - 국내외 데이터 수집 방법

### 전략 조사 문서 (2025-2026 최신)
7. **[07-global-trading-strategies-2025-2026.md](docs/07-global-trading-strategies-2025-2026.md)** - ChatGPT 답변 검증
8. **[08-implementation-priority-strategies.md](docs/08-implementation-priority-strategies.md)** - 구현 우선순위
9. **[09-verified-strategies-2025-2026.md](docs/09-verified-strategies-2025-2026.md)** ⭐⭐⭐ - **최종 확정 전략**

### 기획서 (프로젝트 소개용)
10. **[10-project-proposal-summary.md](docs/10-project-proposal-summary.md)** ⭐ - **기획서 요약본 (A4 2장)**
    - 비전공자, 신규 개발자/기획자용
    - 프로젝트 전반 빠른 이해
11. **[10-project-proposal-draft.md](docs/10-project-proposal-draft.md)** - 기획서 상세본 (A4 15장)

| 버전 | 분량 | 대상 | 추천 |
|------|------|------|------|
| **요약본** | A4 2장 | 비전공자, 처음 보는 사람 | ⭐ 먼저 읽기 |
| 상세본 | A4 15장 | 상세 검토 필요 시 | 참고용 |

### 실행 가이드
- 🚀 **[SETUP_GUIDE.md](SETUP_GUIDE.md)** - 설치 및 데이터 수집 실행 방법
- 📖 [도메인 지식 학습](docs/01-domain-knowledge.md)
- 🗓️ [Week 1 작업 시작](docs/04-development-roadmap.md#week-1-환경-셋팅-및-데이터-수집)

## 📊 기술 스택

### 데이터 수집
- **국내**: pykrx, FinanceDataReader
- **해외**: yfinance, Alpha Vantage, Finnhub
- **스케줄링**: Apache Airflow

### ML/DL 프레임워크
- **딥러닝**: TensorFlow, PyTorch, Transformers
- **전통 ML**: XGBoost, LightGBM, CatBoost
- **시계열**: Prophet, NeuralProphet, statsmodels

### 백엔드
- **데이터베이스**: PostgreSQL
- **캐싱**: Redis
- **API**: FastAPI
- **태스크 큐**: Celery

### 프론트엔드 & 배포
- **대시보드**: Streamlit
- **분석**: Google Analytics 4
- **배포**: Docker, AWS EC2
- **CI/CD**: GitHub Actions

## 🎯 성공 지표 (KPI)

| 지표 | 목표 | 현재 상태 |
|------|------|----------|
| 모델 정확도 | **90% 이상** | 개발 예정 |
| 백테스팅 수익률 | +15% 이상 | 개발 예정 |
| Sharpe Ratio | 2.0 이상 | 개발 예정 |
| MDD | -10% 이하 | 개발 예정 |
| DAU | 50명 이상 | 배포 후 측정 |

## 🚀 로드맵

- [x] **Phase 0** (완료): 프로젝트 기획 및 문서화
- [x] **Week 1 Day 1-2** (완료): 프로젝트 구조 및 데이터 수집 코드
  - ✅ PostgreSQL 스키마 설계 (8개 테이블)
  - ✅ 미국 주식 수집기 (yfinance)
  - ✅ 한국 주식 수집기 (pykrx)
  - ✅ 통합 파이프라인 구현
  - ✅ 2025-2026 전략 조사 및 검증
- [ ] **Week 1 Day 3-7**: 데이터 수집 실행 및 검증
  - [ ] PostgreSQL 설치 및 테스트
  - [ ] 1년치 데이터 수집 (미국 Mag7, 한국 HBM)
  - [ ] 데이터 품질 검증
- [ ] **Week 2-4**: 전략 구현 및 백테스팅
- [ ] **Phase 2** (Week 5-8): ML 모델 개발 및 90% 정확도 달성
- [ ] **Phase 3** (Week 9-12): 배포 및 실전 검증

## 📞 문의 및 피드백

이 프로젝트는 **불특정 다수의 피드백**을 받을 예정입니다.

### 피드백 요청 영역
1. ⚙️ **아키텍처**: 기술 스택이 적절한가?
2. 🧠 **모델링**: 90% 정확도 달성 전략이 타당한가?
3. 💼 **실용성**: 실제 매매에 활용 가능한가?

### 연락처
- GitHub Issues: [작성 필요]
- 이메일: [작성 필요]

## 📄 라이선스

TBD

## 👥 기여

현재 1인 개발 프로젝트이며, 추후 오픈소스 커뮤니티 형성 예정

---

**프로젝트 시작일**: 2026-01-06
**예상 완료일**: 2026-03-31 (12주)
**작업 이력**: [`.claude/project-history.md`](.claude/project-history.md)
