"""
데이터베이스 모델 정의 (SQLAlchemy ORM)

PostgreSQL 테이블 스키마:
1. us_stocks: 미국 주식 가격 데이터
2. kr_stocks: 한국 주식 가격 데이터
3. kr_trading_value: 한국 투자자별 매매 데이터
4. stock_info: 종목 기본 정보
5. trading_signals: ML 모델 예측 신호
6. backtest_results: 백테스팅 결과
7. market_indices: 시장 지수 데이터
8. vix_data: VIX 지수 데이터
9. news_articles: 뉴스 기사 데이터 (Phase 2)
"""

from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime, Boolean,
    ForeignKey, UniqueConstraint, Index, Text, BigInteger
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()


class USStock(Base):
    """미국 주식 가격 데이터"""
    __tablename__ = 'us_stocks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(BigInteger, nullable=False)
    adj_close = Column(Float)  # 배당/액면분할 조정 종가
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 복합 유니크 제약 (같은 날짜에 같은 종목 중복 방지)
    __table_args__ = (
        UniqueConstraint('ticker', 'date', name='uix_us_ticker_date'),
        Index('ix_us_ticker_date', 'ticker', 'date'),
    )

    def __repr__(self):
        return f"<USStock(ticker={self.ticker}, date={self.date}, close={self.close})>"


class KRStock(Base):
    """한국 주식 가격 데이터"""
    __tablename__ = 'kr_stocks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, index=True)  # 6자리 종목코드
    ticker_name = Column(String(50))  # 종목명 (한글)
    date = Column(Date, nullable=False, index=True)
    open = Column(Integer, nullable=False)  # 한국은 원 단위 (정수)
    high = Column(Integer, nullable=False)
    low = Column(Integer, nullable=False)
    close = Column(Integer, nullable=False)
    volume = Column(BigInteger, nullable=False)
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        UniqueConstraint('ticker', 'date', name='uix_kr_ticker_date'),
        Index('ix_kr_ticker_date', 'ticker', 'date'),
    )

    def __repr__(self):
        return f"<KRStock(ticker={self.ticker}, name={self.ticker_name}, date={self.date}, close={self.close})>"


class KRTradingValue(Base):
    """한국 투자자별 매매 데이터 (외국인/기관/개인)"""
    __tablename__ = 'kr_trading_value'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, index=True)
    ticker_name = Column(String(50))
    date = Column(Date, nullable=False, index=True)
    foreign = Column(BigInteger, default=0)  # 외국인 순매수 (원)
    institution = Column(BigInteger, default=0)  # 기관 순매수
    individual = Column(BigInteger, default=0)  # 개인 순매수
    corporation = Column(BigInteger, default=0)  # 기타법인 순매수
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    __table_args__ = (
        UniqueConstraint('ticker', 'date', name='uix_kr_trading_ticker_date'),
        Index('ix_kr_trading_ticker_date', 'ticker', 'date'),
    )

    def __repr__(self):
        return f"<KRTradingValue(ticker={self.ticker}, date={self.date}, foreign={self.foreign})>"


class StockInfo(Base):
    """종목 기본 정보"""
    __tablename__ = 'stock_info'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, unique=True, index=True)
    name = Column(String(100), nullable=False)
    market = Column(String(10), nullable=False)  # US, KR, CN, JP, EU
    sector = Column(String(50))  # 섹터
    industry = Column(String(50))  # 산업
    market_cap = Column(BigInteger)  # 시가총액
    currency = Column(String(3))  # USD, KRW, CNY, JPY, EUR
    listed_shares = Column(BigInteger)  # 상장주식수
    is_active = Column(Boolean, default=True)  # 상장 여부
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f"<StockInfo(ticker={self.ticker}, name={self.name}, market={self.market})>"


class TradingSignal(Base):
    """ML 모델 예측 신호"""
    __tablename__ = 'trading_signals'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    signal = Column(String(10), nullable=False)  # BUY, SELL, HOLD
    confidence = Column(Float, nullable=False)  # 예측 확률 (0-1)
    model_name = Column(String(50), nullable=False)  # LSTM, Transformer, XGBoost 등
    strategy_name = Column(String(50))  # Mag7_Momentum, HBM_Golden_Cross 등

    # 예측 근거
    reason = Column(Text)  # 예측 이유 설명

    # 예측 가격
    predicted_price = Column(Float)
    target_price = Column(Float)  # 목표가
    stop_loss = Column(Float)  # 손절가

    created_at = Column(DateTime, default=datetime.now, nullable=False)

    __table_args__ = (
        Index('ix_signal_ticker_date', 'ticker', 'date'),
        Index('ix_signal_date', 'date'),
    )

    def __repr__(self):
        return f"<TradingSignal(ticker={self.ticker}, date={self.date}, signal={self.signal}, conf={self.confidence:.2f})>"


class BacktestResult(Base):
    """백테스팅 결과"""
    __tablename__ = 'backtest_results'

    id = Column(Integer, primary_key=True, autoincrement=True)
    strategy_name = Column(String(50), nullable=False, index=True)
    model_name = Column(String(50))

    # 테스트 기간
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)

    # 성과 지표
    total_return = Column(Float)  # 총 수익률 (%)
    annual_return = Column(Float)  # 연간 수익률 (%)
    sharpe_ratio = Column(Float)  # 샤프 비율
    max_drawdown = Column(Float)  # 최대 낙폭 (%)
    win_rate = Column(Float)  # 승률 (%)

    # 거래 통계
    total_trades = Column(Integer)  # 총 거래 횟수
    winning_trades = Column(Integer)  # 수익 거래
    losing_trades = Column(Integer)  # 손실 거래

    # 추가 지표
    volatility = Column(Float)  # 변동성
    sortino_ratio = Column(Float)  # 소르티노 비율
    calmar_ratio = Column(Float)  # 칼마 비율

    # 상세 결과 (JSON)
    details = Column(Text)  # JSON 형식의 상세 결과

    created_at = Column(DateTime, default=datetime.now, nullable=False)

    __table_args__ = (
        Index('ix_backtest_strategy', 'strategy_name'),
        Index('ix_backtest_date', 'start_date', 'end_date'),
    )

    def __repr__(self):
        return f"<BacktestResult(strategy={self.strategy_name}, return={self.total_return:.2f}%, sharpe={self.sharpe_ratio:.2f})>"


class MarketIndex(Base):
    """시장 지수 데이터 (벤치마크)"""
    __tablename__ = 'market_indices'

    id = Column(Integer, primary_key=True, autoincrement=True)
    index_code = Column(String(10), nullable=False, index=True)  # SPY, QQQ, KOSPI 등
    index_name = Column(String(50), nullable=False)
    date = Column(Date, nullable=False, index=True)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(BigInteger)
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    __table_args__ = (
        UniqueConstraint('index_code', 'date', name='uix_index_code_date'),
        Index('ix_index_code_date', 'index_code', 'date'),
    )

    def __repr__(self):
        return f"<MarketIndex(code={self.index_code}, date={self.date}, close={self.close})>"


class VIXData(Base):
    """VIX 지수 데이터 (0DTE 전략용)"""
    __tablename__ = 'vix_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, unique=True, index=True)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    def __repr__(self):
        return f"<VIXData(date={self.date}, close={self.close})>"


class NewsArticle(Base):
    """뉴스 기사 데이터 (Phase 2 - 보조 지표)"""
    __tablename__ = 'news_articles'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, index=True)  # 관련 종목
    ticker_name = Column(String(50))  # 종목명

    # 기사 정보
    title = Column(String(500), nullable=False)  # 기사 제목
    content = Column(Text)  # 기사 본문
    summary = Column(Text)  # 요약 (선택적)

    # 출처 정보
    source = Column(String(50), nullable=False)  # Naver, Daum, 매일경제 등
    url = Column(String(1000))  # 원문 URL
    author = Column(String(100))  # 기자명

    # 시간 정보
    published_at = Column(DateTime, nullable=False, index=True)  # 기사 발행 시간
    created_at = Column(DateTime, default=datetime.now, nullable=False)  # 수집 시간

    # 감성 분석 (Phase 2에서 구현)
    sentiment_score = Column(Float)  # -1.0 ~ 1.0 (부정 ~ 긍정)
    sentiment_label = Column(String(10))  # POSITIVE, NEGATIVE, NEUTRAL

    # 카테고리
    category = Column(String(50))  # 실적, 공시, 시황, 분석 등

    __table_args__ = (
        Index('ix_news_ticker_published', 'ticker', 'published_at'),
        Index('ix_news_published', 'published_at'),
        Index('ix_news_sentiment', 'sentiment_score'),
    )

    def __repr__(self):
        return f"<NewsArticle(ticker={self.ticker}, title={self.title[:30]}..., published={self.published_at})>"


# === 데이터베이스 초기화 함수 ===

def create_all_tables(engine):
    """모든 테이블 생성"""
    Base.metadata.create_all(engine)
    print("✅ 모든 테이블 생성 완료")


def drop_all_tables(engine):
    """모든 테이블 삭제 (주의!)"""
    Base.metadata.drop_all(engine)
    print("⚠️ 모든 테이블 삭제 완료")
