# Stock Trading Discriminator - 프로젝트 문서

**총 문서 수**: 13개
**마지막 업데이트**: 2026년 1월 6일

---

## 🚀 빠른 시작 (5분만 있다면?)

### ⏱️ 초고속 코스
→ **[10-project-proposal-summary.md](10-project-proposal-summary.md)** 하나만 읽기 (A4 2장, 5분)

### 📖 상세 읽기 순서가 필요하다면?
→ **[00-READING-GUIDE.md](00-READING-GUIDE.md)** 참고 (독자 유형별 추천 순서 제공)

---

## 📚 전체 문서 목록

### 🎯 기획 & 제안 (프로젝트 소개용)

| 문서 | 분량 | 대상 | 읽기 시간 |
|------|------|------|----------|
| **[10-project-proposal-summary.md](10-project-proposal-summary.md)** ⭐ | A4 2장 | 비전공자, 처음 보는 사람 | 5분 |
| [10-project-proposal-draft.md](10-project-proposal-draft.md) | A4 15장 | 상세 검토 필요 시 | 30분 |
| [02-project-proposal-guide.md](02-project-proposal-guide.md) | | 기획서 작성법 배우기 | 20분 |

---

### 📊 전략 & 도메인 지식

| 문서 | 내용 | 중요도 |
|------|------|--------|
| **[09-verified-strategies-2025-2026.md](09-verified-strategies-2025-2026.md)** ⭐⭐⭐ | 최종 확정 전략 (Mag7, HBM 골든크로스 등) | 필독 |
| [08-implementation-priority-strategies.md](08-implementation-priority-strategies.md) | 전략 우선순위 (Tier 1-3) | 추천 |
| [07-global-trading-strategies-2025-2026.md](07-global-trading-strategies-2025-2026.md) | ChatGPT 답변 검증 과정 | 참고 |
| [01-domain-knowledge.md](01-domain-knowledge.md) | 주식 기초 지식 (RSI, MACD 등) | 초보자 필수 |

---

### 🛠️ 개발 & 구현

| 문서 | 내용 | 대상 |
|------|------|------|
| **[04-development-roadmap.md](04-development-roadmap.md)** ⭐⭐ | 12주 로드맵 (Week별 작업) | 개발자 필독 |
| [05-achieving-90-percent-accuracy.md](05-achieving-90-percent-accuracy.md) | 90% 정확도 달성 전략 | ML 엔지니어 |
| [06-global-stock-data-collection.md](06-global-stock-data-collection.md) | 데이터 수집 방법 (yfinance, pykrx) | 백엔드 개발자 |
| [03-user-flow-and-setup.md](03-user-flow-and-setup.md) | 유저플로우, PostgreSQL 스키마 | 풀스택 개발자 |

---

### 📖 가이드 & 참고

| 문서 | 내용 | 용도 |
|------|------|------|
| **[00-READING-GUIDE.md](00-READING-GUIDE.md)** ⭐ | 문서 읽기 순서 가이드 (독자 유형별) | 시작점 |
| [README.md](README.md) | 현재 파일 (문서 목록) | 인덱스 |

---

## 🎯 독자 유형별 추천 순서 (요약)

상세 순서는 **[00-READING-GUIDE.md](00-READING-GUIDE.md)** 참고

### 👤 처음 보는 사람 (10분)
```
10-summary → 09-strategies → 03-user-flow (5.1만)
```

### 💻 개발자 (1시간)
```
10-summary → 04-roadmap → 06-data-collection → 09-strategies
→ 05-accuracy → 03-user-flow → SETUP_GUIDE
```

### 🤖 ML 엔지니어 (45분)
```
05-accuracy → 09-strategies → 06-data-collection
→ 10-draft (3-4섹션)
```

### 💰 투자자/PM (30분)
```
10-summary → 09-strategies → 04-roadmap → 10-draft (6섹션)
```

### 📊 전략 연구자 (40분)
```
09-strategies → 08-priority → 07-chatgpt → 01-domain
```

---

## 📌 필독 문서 (별표 기준)

### ⭐⭐⭐ 반드시 읽기
1. **10-project-proposal-summary.md** - 전체 프로젝트 요약
2. **09-verified-strategies-2025-2026.md** - 최종 전략

### ⭐⭐ 강력 추천
3. **04-development-roadmap.md** - 개발 일정
4. **00-READING-GUIDE.md** - 읽기 순서 가이드

### ⭐ 역할별 추천
5. **05-achieving-90-percent-accuracy.md** - ML 엔지니어
6. **06-global-stock-data-collection.md** - 백엔드 개발자
7. **03-user-flow-and-setup.md** - 풀스택 개발자

---

## 🎓 학습 경로

### 비전공자 → 프로젝트 이해자
```
10-summary (5분)
  ↓
01-domain-knowledge (10분)
  ↓
09-verified-strategies (5분)
  ↓
완료! ✅
```

### 초보 개발자 → 실무 개발자
```
10-summary (5분)
  ↓
04-roadmap (10분)
  ↓
06-data-collection (10분)
  ↓
SETUP_GUIDE (10분)
  ↓
실제 코드 작성! 💻
```

---

## 🎯 프로젝트 핵심 정보

### 목표
> **매일 갱신되는 Top 10 매수/매도 추천 종목을 90% 정확도로 제공**

### 성공 지표
- 예측 정확도: **90% 이상**
- 백테스팅 수익률: **+15% 이상**
- Sharpe Ratio: **2.0 이상**
- DAU: **50명 이상** (배포 후 3개월)

### 주요 전략
| 시장 | 전략 | 2025 수익률 |
|------|------|------------|
| 🇺🇸 미국 | Magnificent 7 모멘텀 | +27.4% |
| 🇰🇷 한국 | AI/반도체 골든크로스 | +20-22% |
| 🇰🇷 한국 | 외국인 수급 추종 | +18% |

### 기술 스택
- **데이터**: PostgreSQL, yfinance, pykrx
- **ML**: PyTorch, TensorFlow (LSTM, Transformer)
- **백엔드**: FastAPI, Apache Airflow
- **프론트**: Streamlit → React
- **배포**: Docker, AWS EC2

### 개발 기간
- **12주** (2026.01.06 ~ 2026.03.31)
- **현재**: Week 1 Day 2 (진행률 8%)

---

## 📊 프로젝트 현황 (최신)

**Phase 0**: 기획 완료 ✅
**Week 1 Day 1-2**: 완료 ✅
- ✅ PostgreSQL 스키마 설계 (8개 테이블)
- ✅ 미국 주식 수집기 (yfinance)
- ✅ 한국 주식 수집기 (pykrx)
- ✅ 통합 파이프라인
- ✅ 2025-2026 전략 조사 및 검증

**다음 단계** (Week 1 Day 3-7):
- ⬜ PostgreSQL 설치 및 테스트
- ⬜ 1년치 데이터 수집 (미국 Mag7, 한국 HBM)
- ⬜ 데이터 품질 검증

---

## 🔗 외부 링크

### 문서 외부 참고 자료
- **설치 가이드**: [../SETUP_GUIDE.md](../SETUP_GUIDE.md)
- **프로젝트 README**: [../README.md](../README.md)
- **소스 코드**: [../src/](../src/)

### 배포 후 링크 (예정)
- 대시보드: [작성 예정]
- GitHub: [작성 예정]
- 기술 블로그: [작성 예정]

---

## ❓ FAQ

### Q. 어디서부터 읽어야 하나요?
→ **[00-READING-GUIDE.md](00-READING-GUIDE.md)** 먼저 읽기

### Q. 프로젝트가 뭐 하는 건가요?
→ **[10-project-proposal-summary.md](10-project-proposal-summary.md)** 5분 읽기

### Q. 바로 코드 보고 싶어요!
→ `../src/` 폴더 또는 **[SETUP_GUIDE.md](../SETUP_GUIDE.md)** 참고

### Q. 90% 정확도 어떻게 달성하나요?
→ **[05-achieving-90-percent-accuracy.md](05-achieving-90-percent-accuracy.md)** 읽기

### Q. 백테스팅 결과는?
→ 아직 없음. Week 3 완료 후 업데이트 예정

---

## 📞 피드백 요청

이 프로젝트는 불특정 다수에게 피드백을 받을 예정입니다.

### 피드백 영역
1. **데이터**: yfinance 신뢰도 충분한가?
2. **예측**: 90% 목표 현실적인가?
3. **UX**: Top 10 종목이 적절한가?
4. **구조**: 12주 일정 타당한가?

### 피드백 방법
- GitHub Issues: [작성 예정]
- 이메일: [작성 예정]
- 설문조사: [작성 예정]

---

**작성일**: 2026년 1월 6일
**업데이트**: 문서 추가 시 자동 업데이트
