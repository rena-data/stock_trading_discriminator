"""
고급 피처 엔지니어링

모델 성능 향상을 위한 추가 피처:
- 모멘텀 지표 (ROC, CMO, Williams %R)
- 볼륨 지표 (VWAP, MFI, Force Index)
- 트렌드 지표 (ADX, Aroon)
- 상호작용 피처 (Cross features)
- 시장 상태 피처 (Volatility regime, Trend strength)
"""

import pandas as pd
import numpy as np


def calculate_roc(df: pd.DataFrame, column: str = 'close', period: int = 12) -> pd.Series:
    """
    ROC (Rate of Change) 계산

    ROC = ((Close - Close_n) / Close_n) * 100

    Args:
        df: 주가 데이터프레임
        column: 계산에 사용할 컬럼명
        period: 기간

    Returns:
        ROC 시리즈
    """
    return ((df[column] - df[column].shift(period)) / df[column].shift(period)) * 100


def calculate_cmo(df: pd.DataFrame, column: str = 'close', period: int = 14) -> pd.Series:
    """
    CMO (Chande Momentum Oscillator) 계산

    CMO = ((Sum(ups) - Sum(downs)) / (Sum(ups) + Sum(downs))) * 100

    Args:
        df: 주가 데이터프레임
        column: 계산에 사용할 컬럼명
        period: 기간

    Returns:
        CMO 시리즈 (-100 ~ +100)
    """
    delta = df[column].diff()

    ups = delta.where(delta > 0, 0)
    downs = -delta.where(delta < 0, 0)

    sum_ups = ups.rolling(window=period).sum()
    sum_downs = downs.rolling(window=period).sum()

    cmo = ((sum_ups - sum_downs) / (sum_ups + sum_downs)) * 100

    return cmo


def calculate_williams_r(
    df: pd.DataFrame,
    high_col: str = 'high',
    low_col: str = 'low',
    close_col: str = 'close',
    period: int = 14
) -> pd.Series:
    """
    Williams %R 계산

    %R = (Highest High - Close) / (Highest High - Lowest Low) * -100

    Args:
        df: 주가 데이터프레임
        high_col: 고가 컬럼명
        low_col: 저가 컬럼명
        close_col: 종가 컬럼명
        period: 기간

    Returns:
        Williams %R 시리즈 (-100 ~ 0)
    """
    highest_high = df[high_col].rolling(window=period).max()
    lowest_low = df[low_col].rolling(window=period).min()

    williams_r = ((highest_high - df[close_col]) / (highest_high - lowest_low)) * -100

    return williams_r


def calculate_vwap(df: pd.DataFrame) -> pd.Series:
    """
    VWAP (Volume Weighted Average Price) 계산

    VWAP = Cumulative(Typical Price * Volume) / Cumulative(Volume)
    Typical Price = (High + Low + Close) / 3

    Args:
        df: 주가 데이터프레임

    Returns:
        VWAP 시리즈
    """
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    vwap = (typical_price * df['volume']).cumsum() / df['volume'].cumsum()

    return vwap


def calculate_mfi(
    df: pd.DataFrame,
    high_col: str = 'high',
    low_col: str = 'low',
    close_col: str = 'close',
    volume_col: str = 'volume',
    period: int = 14
) -> pd.Series:
    """
    MFI (Money Flow Index) 계산

    Args:
        df: 주가 데이터프레임
        period: 기간

    Returns:
        MFI 시리즈 (0~100)
    """
    # Typical Price
    typical_price = (df[high_col] + df[low_col] + df[close_col]) / 3

    # Raw Money Flow
    raw_money_flow = typical_price * df[volume_col]

    # Positive/Negative Money Flow
    positive_flow = pd.Series(0.0, index=df.index)
    negative_flow = pd.Series(0.0, index=df.index)

    for i in range(1, len(df)):
        if typical_price.iloc[i] > typical_price.iloc[i-1]:
            positive_flow.iloc[i] = raw_money_flow.iloc[i]
        elif typical_price.iloc[i] < typical_price.iloc[i-1]:
            negative_flow.iloc[i] = raw_money_flow.iloc[i]

    # Money Flow Ratio
    positive_mf = positive_flow.rolling(window=period).sum()
    negative_mf = negative_flow.rolling(window=period).sum()

    mfi = 100 - (100 / (1 + positive_mf / negative_mf))

    return mfi


def calculate_force_index(
    df: pd.DataFrame,
    close_col: str = 'close',
    volume_col: str = 'volume',
    period: int = 13
) -> pd.Series:
    """
    Force Index 계산

    Force Index = (Close - Close_prev) * Volume

    Args:
        df: 주가 데이터프레임
        period: EMA 기간

    Returns:
        Force Index 시리즈
    """
    force_index = (df[close_col] - df[close_col].shift(1)) * df[volume_col]
    force_index_ema = force_index.ewm(span=period, adjust=False).mean()

    return force_index_ema


def calculate_adx(
    df: pd.DataFrame,
    high_col: str = 'high',
    low_col: str = 'low',
    close_col: str = 'close',
    period: int = 14
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    ADX (Average Directional Index) 계산

    Args:
        df: 주가 데이터프레임
        period: 기간

    Returns:
        (ADX, +DI, -DI) 튜플
    """
    # True Range
    high_low = df[high_col] - df[low_col]
    high_close = (df[high_col] - df[close_col].shift()).abs()
    low_close = (df[low_col] - df[close_col].shift()).abs()

    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = tr.ewm(span=period, adjust=False).mean()

    # Directional Movement
    up_move = df[high_col] - df[high_col].shift()
    down_move = df[low_col].shift() - df[low_col]

    plus_dm = pd.Series(0.0, index=df.index)
    minus_dm = pd.Series(0.0, index=df.index)

    plus_dm[(up_move > down_move) & (up_move > 0)] = up_move
    minus_dm[(down_move > up_move) & (down_move > 0)] = down_move

    # Directional Indicators
    plus_di = 100 * (plus_dm.ewm(span=period, adjust=False).mean() / atr)
    minus_di = 100 * (minus_dm.ewm(span=period, adjust=False).mean() / atr)

    # ADX
    dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di))
    adx = dx.ewm(span=period, adjust=False).mean()

    return adx, plus_di, minus_di


def calculate_aroon(
    df: pd.DataFrame,
    high_col: str = 'high',
    low_col: str = 'low',
    period: int = 25
) -> tuple[pd.Series, pd.Series]:
    """
    Aroon Indicator 계산

    Args:
        df: 주가 데이터프레임
        period: 기간

    Returns:
        (Aroon Up, Aroon Down) 튜플
    """
    aroon_up = pd.Series(index=df.index, dtype=float)
    aroon_down = pd.Series(index=df.index, dtype=float)

    for i in range(period, len(df)):
        window_high = df[high_col].iloc[i-period:i+1]
        window_low = df[low_col].iloc[i-period:i+1]

        days_since_high = period - window_high.argmax()
        days_since_low = period - window_low.argmin()

        aroon_up.iloc[i] = ((period - days_since_high) / period) * 100
        aroon_down.iloc[i] = ((period - days_since_low) / period) * 100

    return aroon_up, aroon_down


def add_advanced_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    고급 피처를 데이터프레임에 추가

    Args:
        df: 주가 데이터프레임

    Returns:
        고급 피처가 추가된 데이터프레임
    """
    result = df.copy()

    # 모멘텀 지표
    result['roc_12'] = calculate_roc(df, period=12)
    result['roc_25'] = calculate_roc(df, period=25)
    result['cmo_14'] = calculate_cmo(df, period=14)
    result['williams_r'] = calculate_williams_r(df)

    # 볼륨 지표
    result['vwap'] = calculate_vwap(df)
    result['mfi_14'] = calculate_mfi(df)
    result['force_index'] = calculate_force_index(df)

    # 트렌드 지표
    adx, plus_di, minus_di = calculate_adx(df)
    result['adx'] = adx
    result['plus_di'] = plus_di
    result['minus_di'] = minus_di

    aroon_up, aroon_down = calculate_aroon(df)
    result['aroon_up'] = aroon_up
    result['aroon_down'] = aroon_down
    result['aroon_osc'] = aroon_up - aroon_down

    # 상호작용 피처 (Cross features)
    # RSI와 볼린저 밴드 상호작용
    if 'rsi_14' in df.columns and 'bb_pctb' in df.columns:
        result['rsi_bb_cross'] = df['rsi_14'] * df['bb_pctb']

    # MACD와 ADX 상호작용 (트렌드 강도와 모멘텀)
    if 'macd' in df.columns:
        result['macd_adx_cross'] = df['macd'] * adx

    # 시장 상태 피처
    # 변동성 체제 (High/Low volatility regime)
    if 'atr_14' in df.columns:
        atr_sma = df['atr_14'].rolling(window=20).mean()
        result['volatility_regime'] = (df['atr_14'] / atr_sma) - 1  # 정규화된 변동성

    # 트렌드 강도 (Trend strength)
    result['trend_strength'] = adx / 100  # 0~1 범위로 정규화

    # 모멘텀 스코어 (여러 모멘텀 지표의 평균)
    if 'rsi_14' in df.columns:
        momentum_indicators = []
        if 'rsi_14' in df.columns:
            momentum_indicators.append((df['rsi_14'] - 50) / 50)  # -1 ~ 1 범위
        if 'cmo_14' in result.columns:
            momentum_indicators.append(result['cmo_14'] / 100)  # -1 ~ 1 범위
        if 'roc_12' in result.columns:
            momentum_indicators.append(result['roc_12'].clip(-50, 50) / 50)  # -1 ~ 1 범위

        if momentum_indicators:
            result['momentum_score'] = pd.concat(momentum_indicators, axis=1).mean(axis=1)

    # Lagged features (이전 N일 데이터)
    for lag in [1, 3, 5]:
        result[f'close_lag_{lag}'] = df['close'].shift(lag)
        result[f'volume_lag_{lag}'] = df['volume'].shift(lag)

    # 가격 이동 평균 대비 위치
    for period in [5, 20, 60]:
        sma_col = f'sma_{period}'
        if sma_col in df.columns:
            result[f'price_vs_sma_{period}'] = (df['close'] / df[sma_col]) - 1

    return result


def get_advanced_feature_columns() -> list[str]:
    """
    고급 피처 컬럼 리스트 반환

    Returns:
        고급 피처 컬럼명 리스트
    """
    return [
        # 모멘텀 지표
        'roc_12', 'roc_25', 'cmo_14', 'williams_r',

        # 볼륨 지표
        'vwap', 'mfi_14', 'force_index',

        # 트렌드 지표
        'adx', 'plus_di', 'minus_di',
        'aroon_up', 'aroon_down', 'aroon_osc',

        # 상호작용 피처
        'rsi_bb_cross', 'macd_adx_cross',

        # 시장 상태 피처
        'volatility_regime', 'trend_strength', 'momentum_score',

        # Lagged features
        'close_lag_1', 'close_lag_3', 'close_lag_5',
        'volume_lag_1', 'volume_lag_3', 'volume_lag_5',

        # 가격 vs 이동평균
        'price_vs_sma_5', 'price_vs_sma_20', 'price_vs_sma_60'
    ]


if __name__ == "__main__":
    # 테스트 코드
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

    from src.database.db_setup import get_session
    from src.database.models import KRStock
    from src.utils.technical_indicators import add_all_technical_indicators

    print("=== 고급 피처 엔지니어링 테스트 ===\n")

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

    # 기본 기술적 지표 추가
    df_with_indicators = add_all_technical_indicators(df)

    # 고급 피처 추가
    df_enhanced = add_advanced_features(df_with_indicators)

    # 결과 확인
    print("추가된 고급 피처:")
    advanced_features = get_advanced_feature_columns()
    for col in advanced_features:
        if col in df_enhanced.columns:
            print(f"  ✓ {col}")

    print(f"\n총 피처 수: {len(df_enhanced.columns)}")

    # NaN 개수 확인
    print(f"\nNaN 개수:")
    nan_counts = df_enhanced.isna().sum()
    print(nan_counts[nan_counts > 0])

    session.close()
    print("\n✅ 테스트 완료")
