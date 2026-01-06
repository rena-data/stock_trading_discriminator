# 📦 설치 및 실행 가이드

**작성일**: 2026년 1월 6일
**대상**: Week 1 데이터 수집 파이프라인 테스트

---

## 🎯 목표

이 가이드를 따라하면 다음을 완료할 수 있습니다:
1. ✅ PostgreSQL 설치 및 데이터베이스 생성
2. ✅ Python 패키지 설치
3. ✅ 환경 변수 설정
4. ✅ 데이터 수집 파이프라인 실행
5. ✅ 데이터 검증

---

## 📋 사전 요구사항

- Python 3.8 이상
- PostgreSQL 12 이상
- macOS/Linux 환경 (Windows는 일부 명령어 수정 필요)

---

## 1️⃣ PostgreSQL 설치 및 설정

### macOS (Homebrew 사용)

```bash
# PostgreSQL 설치
brew install postgresql@15

# PostgreSQL 서비스 시작
brew services start postgresql@15

# 설치 확인
psql --version
```

### 데이터베이스 생성

```bash
# PostgreSQL 접속
psql postgres

# 데이터베이스 생성
CREATE DATABASE stock_trading;

# 사용자 생성 (선택사항 - 보안 강화)
CREATE USER trading_user WITH PASSWORD 'your_secure_password';

# 권한 부여
GRANT ALL PRIVILEGES ON DATABASE stock_trading TO trading_user;

# 종료
\q
```

---

## 2️⃣ Python 패키지 설치

### 가상환경 활성화

```bash
# 프로젝트 루트로 이동
cd /Users/data_team/Desktop/rena_test/project/stock_trading_discriminator

# 가상환경 활성화
source venv/bin/activate
```

### 패키지 설치

```bash
# requirements.txt 기반 설치
pip install -r requirements.txt

# 설치 확인
pip list | grep -E "yfinance|pykrx|sqlalchemy|psycopg2"
```

**예상 출력**:
```
pykrx              1.0.46
psycopg2-binary    2.9.9
sqlalchemy         2.0.25
yfinance           0.2.35
```

---

## 3️⃣ 환경 변수 설정

### .env 파일 생성

```bash
# .env.example을 .env로 복사
cp .env.example .env

# .env 파일 편집
nano .env  # 또는 vscode, vim 등 사용
```

### .env 파일 내용 (수정 필요)

```bash
# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=stock_trading
DB_USER=postgres  # 또는 trading_user
DB_PASSWORD=  # 비밀번호가 없으면 비워두기 (기본 postgres 사용자)

# API Keys (현재는 불필요, 나중에 추가)
ALPHA_VANTAGE_API_KEY=
FINNHUB_API_KEY=

# Data Collection Settings
DATA_START_DATE=2020-01-01
COLLECT_INTERVAL_HOURS=1

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
```

**주의사항**:
- `DB_USER`가 `postgres`이고 비밀번호가 없으면 `DB_PASSWORD=` 비워두기
- 사용자 정의 계정(`trading_user`)을 만들었다면 비밀번호 입력

---

## 4️⃣ 데이터 수집 테스트

### Step 1: 데이터베이스 연결 테스트

```bash
# 데이터베이스 연결 및 테이블 생성 테스트
cd src/database
python connection.py
```

**예상 출력**:
```
=== 데이터베이스 연결 테스트 ===

✅ 데이터베이스 연결 성공: localhost:5432/stock_trading
✅ 연결 테스트 성공
✅ 모든 테이블 생성 완료

=== 테스트 데이터 삽입 ===
✅ 1개 미국 주식 데이터 삽입 완료

=== 데이터 조회 ===
<USStock(ticker=AAPL, date=2025-01-06, close=184.0)>

✅ 데이터베이스 연결 종료
✅ 모든 테스트 완료!
```

---

### Step 2: 미국 주식 데이터 수집 테스트

```bash
# 미국 데이터 수집기 단독 테스트
cd src/data_collection
python us_collector.py
```

**예상 출력**:
```
=== Magnificent 7 데이터 수집 ===
INFO:__main__:USStockCollector 초기화 완료 - 대상 종목: 7개
INFO:__main__:데이터 수집 시작: 2024-01-06 ~ 2026-01-06, 종목 수: 7
INFO:__main__:수집 중: AAPL
INFO:__main__:AAPL: 252개 데이터 수집 완료
...
INFO:__main__:총 1764개 레코드 수집 완료

수집 결과:
  ticker       date   open   high    low  close     volume  adj_close
0   AAPL 2024-01-08  180.0  185.0  179.0  184.0   50000000      184.0
...
```

---

### Step 3: 한국 주식 데이터 수집 테스트

```bash
# 한국 데이터 수집기 단독 테스트
python kr_collector.py
```

**예상 출력**:
```
=== HBM 종목 데이터 수집 ===
INFO:__main__:KRStockCollector 초기화 완료 - 대상 종목: 7개
INFO:__main__:데이터 수집 시작: 20250106 ~ 20260106, 종목 수: 7
INFO:__main__:수집 중: 005930 (삼성전자)
INFO:__main__:005930 (삼성전자): 245개 데이터 수집 완료
...

=== 삼성전자 투자자별 매매 데이터 ===
INFO:__main__:투자자별 매매 데이터 수집: 005930 (삼성전자)
...

=== 외국인 3일 연속 순매수 종목 ===
ticker_name
삼성전자    3
SK하이닉스   3
dtype: int64
```

---

### Step 4: 전체 파이프라인 실행

```bash
# 프로젝트 루트로 이동
cd ../..

# 전체 파이프라인 실행
python -m src.data_collection.pipeline
```

**예상 실행 시간**: 5-10분 (1년치 데이터 수집)

**예상 출력**:
```
=== 데이터 수집 파이프라인 ===

1. 데이터베이스 테이블 생성...
✅ 모든 테이블 생성 완료

2. 미국 Magnificent 7 데이터 수집...
=== 미국 주식 데이터 수집 시작 ===
...
✅ 1764개 미국 주식 데이터 저장 완료
   ✅ 1764개 레코드 저장

3. 한국 HBM 종목 데이터 수집...
=== 한국 주식 데이터 수집 시작 ===
...
✅ 1715개 한국 주식 데이터 저장 완료
   ✅ 1715개 레코드 저장

4. 한국 투자자별 매매 데이터 수집...
✅ 1715개 투자자별 매매 데이터 저장 완료
   ✅ 1715개 레코드 저장

5. 종목 정보 저장...
✅ 005930 정보 저장 완료
...

6. 미국 종목 정보 저장...
✅ AAPL 정보 저장 완료
...

✅ 모든 데이터 수집 완료!
   - 미국: 1764개
   - 한국: 1715개
   - 투자자별: 1715개
```

---

## 5️⃣ 데이터 검증

### PostgreSQL에서 직접 확인

```bash
# PostgreSQL 접속
psql -d stock_trading

# 미국 주식 데이터 확인
SELECT ticker, COUNT(*) as count, MIN(date) as start, MAX(date) as end
FROM us_stocks
GROUP BY ticker;

# 예상 출력:
#  ticker | count |   start    |    end
# --------+-------+------------+------------
#  AAPL   |   252 | 2024-01-06 | 2026-01-06
#  MSFT   |   252 | 2024-01-06 | 2026-01-06
#  ...
```

```sql
-- 한국 주식 데이터 확인
SELECT ticker, ticker_name, COUNT(*) as count
FROM kr_stocks
GROUP BY ticker, ticker_name;

-- 투자자별 매매 데이터 - 외국인 순매수 Top 5
SELECT ticker_name, date, foreign
FROM kr_trading_value
WHERE date >= '2025-12-01'
ORDER BY foreign DESC
LIMIT 5;

-- 종목 정보 확인
SELECT * FROM stock_info;
```

### Python으로 검증

```bash
# Python 인터프리터 실행
python

>>> from src.database.connection import db
>>> from src.database.models import USStock, KRStock
>>>
>>> # 데이터베이스 연결
>>> db.connect()
>>> session = db.get_session()
>>>
>>> # 미국 주식 데이터 확인
>>> us_count = session.query(USStock).count()
>>> print(f"미국 주식 레코드: {us_count}개")
>>>
>>> # 한국 주식 데이터 확인
>>> kr_count = session.query(KRStock).count()
>>> print(f"한국 주식 레코드: {kr_count}개")
>>>
>>> # 최신 데이터 조회
>>> latest = session.query(USStock).filter(USStock.ticker=='AAPL').order_by(USStock.date.desc()).first()
>>> print(latest)
>>>
>>> session.close()
>>> db.close()
```

---

## 6️⃣ 트러블슈팅

### 문제 1: PostgreSQL 연결 실패

**에러 메시지**:
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**해결 방법**:
```bash
# PostgreSQL 서비스 확인
brew services list

# 재시작
brew services restart postgresql@15

# 연결 테스트
psql -d stock_trading
```

---

### 문제 2: pykrx 설치 실패

**에러 메시지**:
```
ERROR: Could not find a version that satisfies the requirement pykrx
```

**해결 방법**:
```bash
# pip 업그레이드
pip install --upgrade pip

# pykrx 재설치
pip install pykrx==1.0.46
```

---

### 문제 3: 중복 데이터 에러

**에러 메시지**:
```
IntegrityError: duplicate key value violates unique constraint
```

**해결 방법**:
이는 정상입니다. 이미 존재하는 데이터를 다시 삽입하려고 할 때 발생합니다.

**해결책 1**: 테이블 초기화 후 재수집
```sql
-- PostgreSQL에서 실행
TRUNCATE TABLE us_stocks, kr_stocks, kr_trading_value, stock_info CASCADE;
```

**해결책 2**: 증분 업데이트 (최신 데이터만 수집)
- `pipeline.run_daily_update()` 메서드 사용

---

### 문제 4: yfinance 데이터 수집 실패

**에러 메시지**:
```
No data found for ticker XXXX
```

**원인**:
- 주말/공휴일
- 티커 오타
- Yahoo Finance API 일시적 장애

**해결 방법**:
```python
# 장이 열리는 평일에 실행
# 또는 과거 날짜 데이터 수집
```

---

## 7️⃣ 다음 단계

### Week 1 완료 체크리스트

- [ ] PostgreSQL 설치 및 데이터베이스 생성
- [ ] Python 패키지 설치 완료
- [ ] 환경 변수 설정 완료
- [ ] 데이터 수집 파이프라인 실행 성공
- [ ] 미국 주식 1년치 데이터 (1,500개 이상)
- [ ] 한국 주식 1년치 데이터 (1,500개 이상)
- [ ] 투자자별 매매 데이터 수집 성공
- [ ] 데이터 검증 완료

### Week 2 작업 미리보기

다음 작업을 준비하세요:
1. **전략 구현**: `src/strategies/` 폴더에 전략 코드 작성
   - `mag7_rotation.py`: Magnificent 7 모멘텀
   - `hbm_golden_cross.py`: HBM 골든크로스
   - `foreign_flow.py`: 외국인 추종

2. **백테스팅**: `src/backtesting/` 폴더에 백테스팅 엔진 작성

3. **대시보드 프로토타입**: Streamlit 기반 간단한 대시보드

---

## 8️⃣ 유용한 명령어 모음

### 데이터 수집 자동화 (cron 설정)

```bash
# crontab 편집
crontab -e

# 매일 오후 6시에 데이터 업데이트 (장 마감 후)
0 18 * * * cd /Users/data_team/Desktop/rena_test/project/stock_trading_discriminator && source venv/bin/activate && python -m src.data_collection.pipeline >> logs/cron.log 2>&1
```

### 로그 확인

```bash
# 로그 디렉토리 생성
mkdir -p logs

# 실시간 로그 확인
tail -f logs/app.log
```

### 데이터베이스 백업

```bash
# 백업 생성
pg_dump stock_trading > backup_$(date +%Y%m%d).sql

# 복원
psql stock_trading < backup_20260106.sql
```

---

## 📞 문제 발생 시

1. **에러 로그 확인**: `logs/app.log` 파일 검토
2. **데이터베이스 상태 확인**: `psql -d stock_trading`로 직접 접속하여 데이터 확인
3. **GitHub Issues**: [링크 작성 예정]

---

**작성자**: Stock Trading Discriminator Team
**업데이트**: 2026-01-06
