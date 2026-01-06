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

## 시작하기

### 필수 요구사항
- Python 3.8 이상
- pip (Python 패키지 관리자)

### 설치 방법

1. **저장소 클론 (이미 완료된 경우 생략)**
```bash
git clone <repository-url>
cd stock_trading_discriminator
```

2. **가상환경 활성화**
```bash
# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

3. **필요한 패키지 설치**
```bash
pip install -r requirements.txt
```

## 프로젝트 구조

```
stock_trading_discriminator/
├── .claude/              # 프로젝트 이력 및 문서
│   └── project-history.md
├── venv/                 # Python 가상환경
├── .gitignore           # Git 제외 파일 설정
├── requirements.txt     # Python 패키지 의존성
└── README.md           # 프로젝트 개요 (현재 파일)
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

1. **[01-domain-knowledge.md](docs/01-domain-knowledge.md)** - 주식 도메인 기초 지식
2. **[02-project-proposal-guide.md](docs/02-project-proposal-guide.md)** - 프로젝트 기획서 작성 가이드
3. **[03-user-flow-and-setup.md](docs/03-user-flow-and-setup.md)** - 유저 플로우 및 환경 셋팅
4. **[04-development-roadmap.md](docs/04-development-roadmap.md)** - 12주 개발 로드맵
5. **[05-achieving-90-percent-accuracy.md](docs/05-achieving-90-percent-accuracy.md)** ⭐ - 90% 정확도 달성 전략
6. **[06-global-stock-data-collection.md](docs/06-global-stock-data-collection.md)** - 국내외 데이터 수집 방법

### 빠른 시작
- 🚀 [환경 셋팅 가이드](docs/03-user-flow-and-setup.md#6-환경-셋팅-로드맵)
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
- [ ] **Phase 1** (Week 1-4): 데이터 파이프라인 구축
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
