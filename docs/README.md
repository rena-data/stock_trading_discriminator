# Stock Trading Discriminator - 프로젝트 문서

## 📚 문서 목록

이 폴더에는 Stock Trading Discriminator 프로젝트의 전체 기획 및 개발 가이드가 포함되어 있습니다.

### 문서 읽는 순서 (권장)

1. **[01-domain-knowledge.md](01-domain-knowledge.md)** ⭐⭐⭐ 필수!
   - 주식 시장 기본 개념
   - 기술적 분석 지표 (RSI, MACD, 이동평균선 등)
   - ML 모델 소개 (LSTM, Prophet, Transformer)
   - 국내외 주식 데이터 수집 방법
   - **읽는 시간**: 약 30~40분

2. **[02-project-proposal-guide.md](02-project-proposal-guide.md)** ⭐⭐
   - 프로젝트 기획서 작성 템플릿
   - 각 섹션별 상세 가이드
   - 피드백 요청 방법
   - **사용 시점**: 기획서 작성 시

3. **[03-user-flow-and-setup.md](03-user-flow-and-setup.md)** ⭐⭐
   - 유저 플로우 다이어그램
   - 환경 셋팅 6단계 로드맵
   - PostgreSQL, Airflow 설치 가이드
   - **사용 시점**: 개발 환경 구축 시

4. **[04-development-roadmap.md](04-development-roadmap.md)** ⭐⭐⭐
   - 12주 프로젝트 실행 계획
   - 주차별 상세 작업 내용
   - 마일스톤 및 KPI
   - **사용 시점**: 개발 진행 중 매주 참조

---

## 🎯 프로젝트 개요

### 핵심 목표
- **국내외 주식** 데이터 기반 매매 신호 예측 시스템
- ML 모델 정확도 **90% 이상** 달성
- 실제 매매 가능한 수준의 신뢰성 확보

### 주요 기술 스택
- **데이터 수집**: pykrx (한국), yfinance (해외), Alpha Vantage (실시간)
- **데이터베이스**: PostgreSQL
- **ML 프레임워크**: TensorFlow (LSTM), Prophet, Transformer
- **스케줄링**: Apache Airflow
- **웹 프레임워크**: Streamlit, FastAPI
- **분석**: Google Analytics 4

### 개발 기간
- **Phase 1** (Week 1-4): 기초 구축
- **Phase 2** (Week 5-8): 모델 개발 및 최적화
- **Phase 3** (Week 9-12): 배포 및 평가

---

## 🚀 빠른 시작

### 1. 도메인 지식 학습
```bash
# 주식 기본 개념 학습 (필수)
cat docs/01-domain-knowledge.md
```

### 2. 환경 구축
```bash
# PostgreSQL 설치
brew install postgresql@15

# 가상환경 활성화 및 패키지 설치
source venv/bin/activate
pip install -r requirements.txt
```

### 3. 개발 시작
```bash
# Week 1 작업 시작
# docs/04-development-roadmap.md의 Week 1 섹션 참조
```

---

## 📝 피드백 요청

이 프로젝트는 불특정 다수에게 피드백을 받을 예정입니다.

### 피드백 요청 영역
1. **아키텍처 검토**: 기술 스택이 적절한가?
2. **모델링 접근법**: 90% 정확도 달성 전략이 타당한가?
3. **사용성 평가**: 실제 매매에 활용 가능한가?

### 피드백 방법
- GitHub Issues
- 이메일: [작성 필요]
- Google Form: [작성 필요]

---

## 📊 프로젝트 현황

**현재 단계**: Phase 0 (사전 준비) 완료 ✅

**완료된 작업**:
- ✅ Python 가상환경 설정
- ✅ 프로젝트 문서화 완료
- ✅ 기술 스택 선정
- ✅ 12주 로드맵 수립

**다음 단계**:
- ⬜ PostgreSQL 환경 구축
- ⬜ 데이터 수집 파이프라인 구축
- ⬜ EDA 및 피처 엔지니어링

---

## 🔗 관련 링크

- [프로젝트 GitHub](작성 필요)
- [대시보드 (배포 후)](작성 필요)
- [기술 블로그](작성 필요)

---

## 📞 문의

프로젝트 관련 문의사항은 아래로 연락 주세요:
- 이메일: [작성 필요]
- GitHub: [작성 필요]

---

**마지막 업데이트**: 2026-01-06
