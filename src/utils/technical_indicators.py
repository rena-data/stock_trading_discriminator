"""
기술적 지표 계산 유틸리티

LSTM/Transformer 모델의 입력 피처로 사용될 기술적 지표 계산
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- 이동평균 (SMA, EMA)
- 볼린저 밴드 (Bollinger Bands)
- 스토캐스틱 (Stochastic Oscillator)
"""

import pandas as pd
import numpy as np
from typing import Optional


def calculate_rsi(df: pd.DataFrame, column: str = 'close', period: int = 14) -> pd.Series:
    """
    RSI (Relative Strength Index) 계산

    RSI = 100 - (100 / (1 + RS))
    RS = Average Gain / Average Loss

    Args:
        df: 주가 데이터프레임
        column: 계산에 사용할 컬럼명 (기본: close)
        period: RSI 기간 (기본: 14일)

    Returns:
        RSI 값 시리즈 (0-100 사이 값)
    """
    delta = df[column].diff()

    # 상승/하락 분리
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    # 평균 상승/하락 계산 (EMA 방식)
    avg_gain = gain.ewm(span=period, adjust=False).mean()
    avg_loss = loss.ewm(span=period, adjust=False).mean()

    # RS 계산
    rs = avg_gain / avg_loss

    # RSI 계산
    rsi = 100 - (100 / (1 + rs))

    return rsi


def calculate_macd(
    df: pd.DataFrame,
    column: str = 'close',
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    MACD (Moving Average Convergence Divergence) 계산

    MACD Line = EMA(12) - EMA(26)
    Signal Line = EMA(MACD, 9)
    Histogram = MACD - Signal

    Args:
        df: 주가 데이터프레임
        column: 계산에 사용할 컬럼명 (기본: close)
        fast_period: 빠른 EMA 기간 (기본: 12)
        slow_period: 느린 EMA 기간 (기본: 26)
        signal_period: 시그널 EMA 기간 (기본: 9)

    Returns:
        (MACD Line, Signal Line, Histogram) 튜플
    """
    # EMA 계산
    ema_fast = df[column].ewm(span=fast_period, adjust=False).mean()
    ema_slow = df[column].ewm(span=slow_period, adjust=False).mean()

    # MACD Line
    macd_line = ema_fast - ema_slow

    # Signal Line
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()

    # Histogram
    histogram = macd_line - signal_line

    return macd_line, signal_line, histogram


def calculate_sma(df: pd.DataFrame, column: str = 'close', period: int = 20) -> pd.Series:
    """
    SMA (Simple Moving Average) 계산

    Args:
        df: 주가 데이터프레임
        column: 계산에 사용할 컬럼명 (기본: close)
        period: 이동평균 기간 (기본: 20일)

    Returns:
        SMA 값 시리즈
    """
    return df[column].rolling(window=period).mean()


def calculate_ema(df: pd.DataFrame, column: str = 'close', period: int = 20) -> pd.Series:
    """
    EMA (Exponential Moving Average) 계산

    Args:
        df: 주가 데이터프레임
        column: 계산에 사용할 컬럼명 (기본: close)
        period: 이동평균 기간 (기본: 20일)

    Returns:
        EMA 값 시리즈
    """
    return df[column].ewm(span=period, adjust=False).mean()


def calculate_bollinger_bands(
    df: pd.DataFrame,
    column: str = 'close',
    period: int = 20,
    num_std: float = 2.0
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    볼린저 밴드 (Bollinger Bands) 계산

    Upper Band = SMA + (std * num_std)
    Middle Band = SMA
    Lower Band = SMA - (std * num_std)

    Args:
        df: 주가 데이터프레임
        column: 계산에 사용할 컬럼명 (기본: close)
        period: SMA 기간 (기본: 20일)
        num_std: 표준편차 배수 (기본: 2.0)

    Returns:
        (Upper Band, Middle Band, Lower Band) 튜플
    """
    # Middle Band (SMA)
    middle_band = df[column].rolling(window=period).mean()

    # Standard Deviation
    std = df[column].rolling(window=period).std()

    # Upper/Lower Bands
    upper_band = middle_band + (std * num_std)
    lower_band = middle_band - (std * num_std)

    return upper_band, middle_band, lower_band


def calculate_stochastic(
    df: pd.DataFrame,
    high_col: str = 'high',
    low_col: str = 'low',
    close_col: str = 'close',
    k_period: int = 14,
    d_period: int = 3
) -> tuple[pd.Series, pd.Series]:
    """
    스토캐스틱 오실레이터 (Stochastic Oscillator) 계산

    %K = (Current Close - Lowest Low) / (Highest High - Lowest Low) * 100
    %D = SMA of %K

    Args:
        df: 주가 데이터프레임
        high_col: 고가 컬럼명
        low_col: 저가 컬럼명
        close_col: 종가 컬럼명
        k_period: %K 기간 (기본: 14)
        d_period: %D 기간 (기본: 3)

    Returns:
        (%K, %D) 튜플
    """
    # Lowest Low / Highest High
    lowest_low = df[low_col].rolling(window=k_period).min()
    highest_high = df[high_col].rolling(window=k_period).max()

    # %K 계산
    k = ((df[close_col] - lowest_low) / (highest_high - lowest_low)) * 100

    # %D 계산 (SMA of %K)
    d = k.rolling(window=d_period).mean()

    return k, d


def calculate_obv(df: pd.DataFrame, close_col: str = 'close', volume_col: str = 'volume') -> pd.Series:
    """
    OBV (On-Balance Volume) 계산

    상승일: OBV = 전일 OBV + 당일 거래량
    하락일: OBV = 전일 OBV - 당일 거래량

    Args:
        df: 주가 데이터프레임
        close_col: 종가 컬럼명
        volume_col: 거래량 컬럼명

    Returns:
        OBV 시리즈
    """
    obv = pd.Series(index=df.index, dtype=float)
    obv.iloc[0] = df[volume_col].iloc[0]

    for i in range(1, len(df)):
        if df[close_col].iloc[i] > df[close_col].iloc[i - 1]:
            obv.iloc[i] = obv.iloc[i - 1] + df[volume_col].iloc[i]
        elif df[close_col].iloc[i] < df[close_col].iloc[i - 1]:
            obv.iloc[i] = obv.iloc[i - 1] - df[volume_col].iloc[i]
        else:
            obv.iloc[i] = obv.iloc[i - 1]

    return obv


def calculate_atr(
    df: pd.DataFrame,
    high_col: str = 'high',
    low_col: str = 'low',
    close_col: str = 'close',
    period: int = 14
) -> pd.Series:
    """
    ATR (Average True Range) 계산

    True Range = max(high - low, abs(high - prev_close), abs(low - prev_close))
    ATR = EMA of True Range

    Args:
        df: 주가 데이터프레임
        high_col: 고가 컬럼명
        low_col: 저가 컬럼명
        close_col: 종가 컬럼명
        period: ATR 기간 (기본: 14)

    Returns:
        ATR 시리즈
    """
    # True Range 계산
    high_low = df[high_col] - df[low_col]
    high_close = (df[high_col] - df[close_col].shift()).abs()
    low_close = (df[low_col] - df[close_col].shift()).abs()

    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

    # ATR (EMA)
    atr = true_range.ewm(span=period, adjust=False).mean()

    return atr


def add_all_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    모든 기술적 지표를 한 번에 추가

    추가되는 지표:
    - RSI (14)
    - MACD (MACD Line, Signal, Histogram)
    - SMA (5, 20, 60일)
    - EMA (12, 26일)
    - Bollinger Bands (Upper, Middle, Lower)
    - Stochastic (%K, %D)
    - OBV
    - ATR (14)

    Args:
        df: 주가 데이터프레임 (open, high, low, close, volume 필요)

    Returns:
        기술적 지표가 추가된 데이터프레임
    """
    result = df.copy()

    # RSI
    result['rsi_14'] = calculate_rsi(df, period=14)

    # MACD
    macd_line, signal_line, histogram = calculate_macd(df)
    result['macd'] = macd_line
    result['macd_signal'] = signal_line
    result['macd_hist'] = histogram

    # SMA
    result['sma_5'] = calculate_sma(df, period=5)
    result['sma_20'] = calculate_sma(df, period=20)
    result['sma_60'] = calculate_sma(df, period=60)

    # EMA
    result['ema_12'] = calculate_ema(df, period=12)
    result['ema_26'] = calculate_ema(df, period=26)

    # Bollinger Bands
    bb_upper, bb_middle, bb_lower = calculate_bollinger_bands(df)
    result['bb_upper'] = bb_upper
    result['bb_middle'] = bb_middle
    result['bb_lower'] = bb_lower

    # Bollinger Band Width (변동성 지표)
    result['bb_width'] = (bb_upper - bb_lower) / bb_middle

    # Bollinger Band %B (위치 지표)
    result['bb_pctb'] = (df['close'] - bb_lower) / (bb_upper - bb_lower)

    # Stochastic
    stoch_k, stoch_d = calculate_stochastic(df)
    result['stoch_k'] = stoch_k
    result['stoch_d'] = stoch_d

    # OBV
    result['obv'] = calculate_obv(df)

    # ATR
    result['atr_14'] = calculate_atr(df)

    # 추가 피처: 가격 변화율
    result['price_change'] = df['close'].pct_change()
    result['volume_change'] = df['volume'].pct_change()

    # 추가 피처: 고가-저가 비율
    result['high_low_ratio'] = df['high'] / df['low']

    # 추가 피처: 종가-시가 비율
    result['close_open_ratio'] = df['close'] / df['open']

    return result


def get_feature_columns() -> list[str]:
    """
    모델 학습에 사용할 피처 컬럼 리스트 반환

    Returns:
        피처 컬럼명 리스트
    """
    return [
        # 가격 데이터
        'open', 'high', 'low', 'close', 'volume',

        # RSI
        'rsi_14',

        # MACD
        'macd', 'macd_signal', 'macd_hist',

        # 이동평균
        'sma_5', 'sma_20', 'sma_60',
        'ema_12', 'ema_26',

        # 볼린저 밴드
        'bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_pctb',

        # 스토캐스틱
        'stoch_k', 'stoch_d',

        # 기타
        'obv', 'atr_14',

        # 변화율
        'price_change', 'volume_change',

        # 비율
        'high_low_ratio', 'close_open_ratio'
    ]


if __name__ == "__main__":
    # 테스트 코드
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

    from src.database.db_setup import get_session
    from src.database.models import KRStock

    print("=== 기술적 지표 계산 테스트 ===\n")

    # 데이터베이스에서 삼성전자 데이터 조회
    session = get_session(db_type='sqlite')
    stocks = session.query(KRStock).filter_by(ticker='005930').order_by(KRStock.date).all()

    if not stocks:
        print("데이터가 없습니다.")
        session.close()
        exit()

    # DataFrame 변환
    data = {
        'date': [s.date for s in stocks],
        'open': [s.open for s in stocks],
        'high': [s.high for s in stocks],
        'low': [s.low for s in stocks],
        'close': [s.close for s in stocks],
        'volume': [s.volume for s in stocks]
    }
    df = pd.DataFrame(data)

    print(f"삼성전자 데이터: {len(df)}개 레코드")
    print(f"기간: {df['date'].min()} ~ {df['date'].max()}\n")

    # 기술적 지표 추가
    df_with_indicators = add_all_technical_indicators(df)

    # 결과 확인
    print("추가된 컬럼:")
    feature_cols = get_feature_columns()
    for col in feature_cols:
        if col in df_with_indicators.columns:
            print(f"  ✓ {col}")

    print(f"\n최근 5일 데이터 (기술적 지표 포함):")
    print(df_with_indicators.tail(5)[['date', 'close', 'rsi_14', 'macd', 'sma_20']].to_string())

    # NaN 개수 확인
    print(f"\nNaN 개수:")
    nan_counts = df_with_indicators.isna().sum()
    print(nan_counts[nan_counts > 0])

    session.close()
    print("\n✅ 테스트 완료")
