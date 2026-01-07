# 📚 문서 읽기 가이드

**총 문서 수**: 12개 (README 포함)
**작성일**: 2026년 1월 6일

> 💡 **Tip**: 목적과 시간에 따라 읽기 순서가 다릅니다!

---

## 🎯 독자 유형별 추천 순서

### 1️⃣ 처음 보는 사람 (비전공자, 외부 검토자) - ⏱️ 10분

**목표**: "이 프로젝트가 뭐 하는 건지" 빠르게 파악

| 순서 | 문서 | 읽는 이유 | 예상 시간 |
|------|------|----------|----------|
| 1 | **10-project-proposal-summary.md** ⭐ | 전체 프로젝트 요약 (A4 2장) | 5분 |
| 2 | **09-verified-strategies-2025-2026.md** | 어떤 전략으로 투자하는지 | 3분 |
| 3 | **03-user-flow-and-setup.md** (5.1만) | 사용자가 어떻게 사용하는지 | 2분 |

**완료 후**: 프로젝트의 목표, 방법, 기대효과 이해 완료 ✅

---

### 2️⃣ 개발자 (코드 구현하려는 사람) - ⏱️ 1시간

**목표**: 실제 개발 시작 준비

| 순서 | 문서 | 읽는 이유 | 예상 시간 |
|------|------|----------|----------|
| 1 | **10-project-proposal-summary.md** ⭐ | 전체 흐름 파악 | 5분 |
| 2 | **04-development-roadmap.md** | 12주 일정, Week별 작업 | 10분 |
| 3 | **06-global-stock-data-collection.md** | 데이터 수집 방법 (yfinance, pykrx) | 10분 |
| 4 | **09-verified-strategies-2025-2026.md** | 구현할 전략 상세 | 10분 |
| 5 | **05-achieving-90-percent-accuracy.md** | ML 모델 전략 | 10분 |
| 6 | **03-user-flow-and-setup.md** | PostgreSQL 스키마, GA4 설정 | 10분 |
| 7 | **SETUP_GUIDE.md** (docs 외부) | 실제 설치 및 실행 | 5분 |

**완료 후**: PostgreSQL 설치 → 데이터 수집 → 전략 구현 시작 가능 ✅

---

### 3️⃣ ML 엔지니어 (모델 개발자) - ⏱️ 45분

**목표**: 90% 정확도 달성 방법 이해

| 순서 | 문서 | 읽는 이유 | 예상 시간 |
|------|------|----------|----------|
| 1 | **05-achieving-90-percent-accuracy.md** ⭐ | 90% 정확도 5단계 전략 | 15분 |
| 2 | **09-verified-strategies-2025-2026.md** | 백테스팅할 전략 | 10분 |
| 3 | **06-global-stock-data-collection.md** | 피처 엔지니어링 데이터 | 10분 |
| 4 | **10-project-proposal-draft.md** (3-4섹션) | ML 로직 상세 | 10분 |

**완료 후**: LSTM, Transformer 모델 설계 시작 가능 ✅

---

### 4️⃣ 투자자/PM (타당성 검토) - ⏱️ 30분

**목표**: 프로젝트 타당성, 리스크, ROI 평가

| 순서 | 문서 | 읽는 이유 | 예상 시간 |
|------|------|----------|----------|
| 1 | **10-project-proposal-summary.md** ⭐ | 전체 요약 (목표, 일정, 기대효과) | 5분 |
| 2 | **09-verified-strategies-2025-2026.md** | 전략 검증 (2025-2026 실적) | 10분 |
| 3 | **04-development-roadmap.md** | 12주 일정 현실성 | 10분 |
| 4 | **10-project-proposal-draft.md** (6섹션) | 현재 한계, 피드백 요청 | 5분 |

**완료 후**: 투자 여부, 지원 범위 결정 가능 ✅

---

### 5️⃣ 트레이딩 전략 연구자 - ⏱️ 40분

**목표**: 어떤 전략을 사용하는지, 왜 그 전략인지 심층 이해

| 순서 | 문서 | 읽는 이유 | 예상 시간 |
|------|------|----------|----------|
| 1 | **09-verified-strategies-2025-2026.md** ⭐ | 최종 확정 전략 (골든크로스, 0DTE 등) | 10분 |
| 2 | **08-implementation-priority-strategies.md** | 전략 우선순위 (Tier 1-3) | 10분 |
| 3 | **07-global-trading-strategies-2025-2026.md** | ChatGPT 답변 검증 과정 | 10분 |
| 4 | **01-domain-knowledge.md** | 기술적 지표 기초 (RSI, MACD) | 10분 |

**완료 후**: 전략 백테스팅, 추가 전략 제안 가능 ✅

---

### 6️⃣ 처음부터 끝까지 다 읽기 (풀타임) - ⏱️ 2시간

**목표**: 프로젝트 완벽 이해 (기획 → 구현 → 배포)

**Phase 0: 기획 이해 (30분)**
1. **10-project-proposal-summary.md** (5분) - 전체 요약
2. **10-project-proposal-draft.md** (20분) - 상세 기획서
3. **02-project-proposal-guide.md** (5분) - 기획서 작성 가이드

**Phase 1: 전략 & 도메인 지식 (40분)**
4. **01-domain-knowledge.md** (10분) - 주식 기초
5. **07-global-trading-strategies-2025-2026.md** (10분) - ChatGPT 검증
6. **08-implementation-priority-strategies.md** (10분) - 우선순위
7. **09-verified-strategies-2025-2026.md** (10분) - 최종 전략

**Phase 2: 개발 계획 (40분)**
8. **04-development-roadmap.md** (10분) - 12주 로드맵
9. **05-achieving-90-percent-accuracy.md** (10분) - 90% 정확도 전략
10. **06-global-stock-data-collection.md** (10분) - 데이터 수집
11. **03-user-flow-and-setup.md** (10분) - 유저플로우, 스키마

**Phase 3: 실행 준비 (10분)**
12. **SETUP_GUIDE.md** (docs 외부) (10분) - 설치 및 실행

**완료 후**: 프로젝트 기여자, 코어 팀원 수준 이해 ✅

---

## 📂 문서 카테고리별 분류

### 🎯 기획 & 제안
- **10-project-proposal-summary.md** ⭐ (A4 2장, 필독)
- **10-project-proposal-draft.md** (A4 15장, 상세)
- **02-project-proposal-guide.md** (기획서 작성 가이드)

### 📊 전략 & 도메인
- **09-verified-strategies-2025-2026.md** ⭐ (최종 확정 전략)
- **08-implementation-priority-strategies.md** (우선순위)
- **07-global-trading-strategies-2025-2026.md** (ChatGPT 검증)
- **01-domain-knowledge.md** (주식 기초 지식)

### 🛠️ 개발 & 구현
- **04-development-roadmap.md** (12주 로드맵)
- **05-achieving-90-percent-accuracy.md** (90% 정확도 전략)
- **06-global-stock-data-collection.md** (데이터 수집 방법)
- **03-user-flow-and-setup.md** (유저플로우, PostgreSQL)

### 📖 참고
- **README.md** (문서 목록)
- **00-READING-GUIDE.md** (현재 파일)

---

## 🚀 시간별 빠른 추천

### ⏱️ 5분만 있다면
→ **10-project-proposal-summary.md** 하나만 읽기

### ⏱️ 15분 있다면
1. **10-project-proposal-summary.md** (5분)
2. **09-verified-strategies-2025-2026.md** (5분)
3. **04-development-roadmap.md** (5분)

### ⏱️ 30분 있다면
→ **"투자자/PM" 순서** 따라가기

### ⏱️ 1시간 이상 있다면
→ **"개발자" 또는 "처음부터 끝까지"** 순서 따라가기

---

## ❓ 자주 묻는 질문

### Q1. "이 프로젝트가 뭐 하는 건가요?"
→ **10-project-proposal-summary.md** 5분 읽기

### Q2. "어떤 전략으로 투자하나요?"
→ **09-verified-strategies-2025-2026.md** 읽기

### Q3. "90% 정확도 어떻게 달성하나요?"
→ **05-achieving-90-percent-accuracy.md** 읽기

### Q4. "일정이 현실적인가요?"
→ **04-development-roadmap.md** 읽기

### Q5. "지금 당장 실행하고 싶어요!"
→ **SETUP_GUIDE.md** (docs 외부) 읽기

### Q6. "PostgreSQL 스키마 구조는?"
→ **03-user-flow-and-setup.md** 6장 또는 `src/database/models.py` 코드 확인

### Q7. "백테스팅 결과는 어디 있나요?"
→ 아직 없음. Week 3 완료 후 업데이트 예정 (04-development-roadmap.md 참고)

---

## 📌 중요 문서 우선순위 (별표 기준)

### ⭐⭐⭐ 필독 (반드시 읽기)
1. **10-project-proposal-summary.md** - 전체 요약
2. **09-verified-strategies-2025-2026.md** - 최종 전략

### ⭐⭐ 강력 추천 (역할에 따라 필수)
3. **04-development-roadmap.md** - 개발자
4. **05-achieving-90-percent-accuracy.md** - ML 엔지니어
5. **06-global-stock-data-collection.md** - 백엔드 개발자

### ⭐ 추천 (필요 시)
6. **10-project-proposal-draft.md** - 상세 검토 시
7. **03-user-flow-and-setup.md** - DB 스키마 필요 시
8. **01-domain-knowledge.md** - 주식 초보자

### 참고용
9. **08-implementation-priority-strategies.md** - 전략 연구자
10. **07-global-trading-strategies-2025-2026.md** - 조사 과정 궁금한 경우
11. **02-project-proposal-guide.md** - 기획서 작성법 배우고 싶을 때
12. **README.md** - 문서 목록 확인

---

## 🎓 학습 경로 (역할별)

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
실제 코드 작성 시작! 💻
```

### 투자 초보 → 전략 연구자
```
10-summary (5분)
  ↓
01-domain-knowledge (10분)
  ↓
09-verified-strategies (10분)
  ↓
07-chatgpt-verification (10분)
  ↓
05-90-percent-accuracy (15분)
  ↓
전략 백테스팅 시작! 📊
```

---

## 📞 추가 도움이 필요하다면

- **코드 확인**: `/src` 폴더 (데이터 수집, DB 스키마)
- **설치 가이드**: `/SETUP_GUIDE.md` (프로젝트 루트)
- **전체 README**: `/README.md` (프로젝트 루트)

---

**작성일**: 2026년 1월 6일
**업데이트**: 문서 추가 시 자동 업데이트
