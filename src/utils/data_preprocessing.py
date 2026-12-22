"""
데이터 전처리 유틸리티

LSTM/Transformer 모델 학습을 위한 데이터 전처리
- 정규화 (MinMaxScaler, StandardScaler)
- 시퀀스 생성 (시계열 데이터 → LSTM 입력 형태)
- 학습/검증/테스트 데이터 분할
- 타겟 레이블 생성 (Buy/Sell)
"""

import pandas as pd
import numpy as np
from typing import Tuple, Optional
from sklearn.preprocessing import MinMaxScaler, StandardScaler
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TimeSeriesPreprocessor:
    """시계열 데이터 전처리 클래스"""

    def __init__(self, scaler_type: str = 'minmax'):
        """
        초기화

        Args:
            scaler_type: 'minmax' 또는 'standard'
        """
        self.scaler_type = scaler_type
        self.scaler = None
        self.feature_columns = None

    def fit_scaler(self, df: pd.DataFrame, feature_columns: list[str]) -> None:
        """
        스케일러 학습

        Args:
            df: 데이터프레임
            feature_columns: 정규화할 피처 컬럼 리스트
        """
        self.feature_columns = feature_columns

        if self.scaler_type == 'minmax':
            self.scaler = MinMaxScaler(feature_range=(0, 1))
        elif self.scaler_type == 'standard':
            self.scaler = StandardScaler()
        else:
            raise ValueError(f"지원하지 않는 scaler_type: {self.scaler_type}")

        # NaN 제거
        df_clean = df[feature_columns].dropna()

        # 스케일러 학습
        self.scaler.fit(df_clean)
        logger.info(f"{self.scaler_type} 스케일러 학습 완료: {len(feature_columns)}개 피처")

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        """
        데이터 정규화

        Args:
            df: 데이터프레임

        Returns:
            정규화된 numpy 배열
        """
        if self.scaler is None:
            raise ValueError("스케일러가 학습되지 않았습니다. fit_scaler()를 먼저 호출하세요.")

        # NaN 제거
        df_clean = df[self.feature_columns].dropna()

        # 변환
        scaled_data = self.scaler.transform(df_clean)
        return scaled_data

    def inverse_transform(self, scaled_data: np.ndarray) -> np.ndarray:
        """
        정규화 역변환

        Args:
            scaled_data: 정규화된 데이터

        Returns:
            원본 스케일 데이터
        """
        if self.scaler is None:
            raise ValueError("스케일러가 학습되지 않았습니다.")

        return self.scaler.inverse_transform(scaled_data)


def create_sequences(
    data: np.ndarray,
    labels: np.ndarray,
    sequence_length: int = 60
) -> Tuple[np.ndarray, np.ndarray]:
    """
    시계열 데이터를 LSTM 입력 형태로 변환

    Args:
        data: 정규화된 피처 데이터 (n_samples, n_features)
        labels: 타겟 레이블 (n_samples,)
        sequence_length: 시퀀스 길이 (기본: 60일)

    Returns:
        (X, y) 튜플
        - X: (n_sequences, sequence_length, n_features)
        - y: (n_sequences,)

    Example:
        데이터: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        sequence_length = 3
        X = [[1,2,3], [2,3,4], [3,4,5], ..., [7,8,9]]
        y = [4, 5, 6, ..., 10]
    """
    X, y = [], []

    for i in range(sequence_length, len(data)):
        # 시퀀스: i-sequence_length ~ i-1
        X.append(data[i - sequence_length:i])
        # 타겟: i 시점의 레이블
        y.append(labels[i])

    X = np.array(X)
    y = np.array(y)

    logger.info(f"시퀀스 생성 완료: X={X.shape}, y={y.shape}")
    return X, y


def create_buy_sell_labels(
    df: pd.DataFrame,
    price_column: str = 'close',
    threshold: float = 0.02,
    future_days: int = 1
) -> np.ndarray:
    """
    Buy/Sell 레이블 생성

    다음 날 주가 상승률이 threshold 이상이면 1 (Buy), 아니면 0 (Sell)

    Args:
        df: 데이터프레임
        price_column: 가격 컬럼명
        threshold: 매수 판단 기준 (기본: 2% 이상 상승)
        future_days: 미래 예측 일수 (기본: 1일)

    Returns:
        레이블 배열 (1: Buy, 0: Sell)
    """
    prices = df[price_column].values

    # 미래 가격
    future_prices = np.roll(prices, -future_days)

    # 수익률 계산
    returns = (future_prices - prices) / prices

    # 레이블 생성
    labels = (returns >= threshold).astype(int)

    # 마지막 future_days개는 미래 데이터가 없으므로 NaN 처리
    labels[-future_days:] = -1  # -1은 무효 레이블

    return labels


def create_multi_class_labels(
    df: pd.DataFrame,
    price_column: str = 'close',
    buy_threshold: float = 0.02,
    sell_threshold: float = -0.02,
    future_days: int = 1
) -> np.ndarray:
    """
    3-class 레이블 생성 (Strong Buy, Hold, Strong Sell)

    Args:
        df: 데이터프레임
        price_column: 가격 컬럼명
        buy_threshold: 매수 기준 (예: 2% 이상 상승)
        sell_threshold: 매도 기준 (예: -2% 이하 하락)
        future_days: 미래 예측 일수

    Returns:
        레이블 배열 (2: Buy, 1: Hold, 0: Sell)
    """
    prices = df[price_column].values

    # 미래 가격
    future_prices = np.roll(prices, -future_days)

    # 수익률 계산
    returns = (future_prices - prices) / prices

    # 레이블 생성
    labels = np.ones(len(returns), dtype=int)  # 기본값: Hold (1)
    labels[returns >= buy_threshold] = 2  # Buy
    labels[returns <= sell_threshold] = 0  # Sell

    # 마지막 future_days개는 무효
    labels[-future_days:] = -1

    return labels


def split_train_val_test(
    X: np.ndarray,
    y: np.ndarray,
    train_ratio: float = 0.7,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    학습/검증/테스트 데이터 분할

    시계열 데이터이므로 랜덤 셔플하지 않고 순차적으로 분할

    Args:
        X: 피처 데이터
        y: 레이블 데이터
        train_ratio: 학습 데이터 비율 (기본: 70%)
        val_ratio: 검증 데이터 비율 (기본: 15%)
        test_ratio: 테스트 데이터 비율 (기본: 15%)

    Returns:
        (X_train, X_val, X_test, y_train, y_val, y_test)
    """
    assert abs(train_ratio + val_ratio + test_ratio - 1.0) < 1e-6, \
        "비율의 합이 1이어야 합니다"

    n_samples = len(X)

    # 무효 레이블(-1) 제거
    valid_indices = y != -1
    X = X[valid_indices]
    y = y[valid_indices]

    n_samples = len(X)
    train_end = int(n_samples * train_ratio)
    val_end = int(n_samples * (train_ratio + val_ratio))

    # 분할
    X_train = X[:train_end]
    X_val = X[train_end:val_end]
    X_test = X[val_end:]

    y_train = y[:train_end]
    y_val = y[train_end:val_end]
    y_test = y[val_end:]

    logger.info(f"데이터 분할 완료:")
    logger.info(f"  학습: {len(X_train)}개 ({train_ratio*100:.0f}%)")
    logger.info(f"  검증: {len(X_val)}개 ({val_ratio*100:.0f}%)")
    logger.info(f"  테스트: {len(X_test)}개 ({test_ratio*100:.0f}%)")

    return X_train, X_val, X_test, y_train, y_val, y_test


def walk_forward_split_sequences(
    X: np.ndarray,
    y: np.ndarray,
    train_size: int,
    val_size: int,
    test_size: int,
    step_size: Optional[int] = None,
    mode: str = 'expanding',
    purge_gap: int = 0,
) -> list[dict]:
    """
    시계열 시퀀스를 Walk-Forward 폴드로 순차 분할 (look-ahead 방지)

    Args:
        X: 피처 시퀀스 배열
        y: 레이블 배열 (-1 무효 레이블은 자동 제외)
        train_size: 학습 윈도우 크기
        val_size: 검증 윈도우 크기
        test_size: 테스트 윈도우 크기
        step_size: 폴드 이동 간격 (None이면 test_size)
        mode: 'expanding' 또는 'rolling'
        purge_gap: 분할 경계 간 퍼지/엠바고 갭

    Returns:
        폴드별 딕셔너리 리스트
    """
    from src.evaluation import generate_walk_forward_splits

    valid_indices = y != -1
    X_valid = X[valid_indices]
    y_valid = y[valid_indices]

    splits = generate_walk_forward_splits(
        n_samples=len(X_valid),
        train_size=train_size,
        val_size=val_size,
        test_size=test_size,
        step_size=step_size,
        mode=mode,
        purge_gap=purge_gap,
    )

    folds = []
    for split in splits:
        folds.append({
            'fold': split.fold,
            'split': split,
            'X_train': X_valid[split.train_indices],
            'y_train': y_valid[split.train_indices],
            'X_val': X_valid[split.val_indices],
            'y_val': y_valid[split.val_indices],
            'X_test': X_valid[split.test_indices],
            'y_test': y_valid[split.test_indices],
        })

    logger.info(f"Walk-Forward 분할 완료: {len(folds)}개 폴드 (mode={mode}, purge_gap={purge_gap})")
    return folds


def prepare_lstm_data(
    df: pd.DataFrame,
    feature_columns: list[str],
    price_column: str = 'close',
    sequence_length: int = 60,
    threshold: float = 0.02,
    scaler_type: str = 'minmax',
    train_ratio: float = 0.7,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15
) -> dict:
    """
    LSTM 모델 학습을 위한 데이터 전처리 파이프라인

    전체 과정:
    1. 기술적 지표가 포함된 데이터프레임 입력
    2. Buy/Sell 레이블 생성
    3. 데이터 정규화
    4. 시퀀스 생성
    5. 학습/검증/테스트 분할

    Args:
        df: 기술적 지표가 포함된 데이터프레임
        feature_columns: 모델 입력 피처 컬럼 리스트
        price_column: 가격 컬럼명
        sequence_length: LSTM 시퀀스 길이
        threshold: 매수 판단 기준
        scaler_type: 스케일러 타입
        train_ratio: 학습 데이터 비율
        val_ratio: 검증 데이터 비율
        test_ratio: 테스트 데이터 비율

    Returns:
        딕셔너리 {
            'X_train', 'X_val', 'X_test',
            'y_train', 'y_val', 'y_test',
            'scaler': TimeSeriesPreprocessor,
            'feature_columns': list
        }
    """
    logger.info("=== LSTM 데이터 전처리 시작 ===")
    logger.info(f"원본 데이터: {len(df)}개 레코드")

    # 1. 레이블 생성
    logger.info("1. Buy/Sell 레이블 생성 중...")
    labels = create_buy_sell_labels(df, price_column=price_column, threshold=threshold)

    # 2. 정규화
    logger.info("2. 데이터 정규화 중...")
    preprocessor = TimeSeriesPreprocessor(scaler_type=scaler_type)
    preprocessor.fit_scaler(df, feature_columns)
    scaled_data = preprocessor.transform(df)

    # 3. 시퀀스 생성
    logger.info("3. 시퀀스 생성 중...")
    # 레이블도 scaled_data와 동일한 길이로 조정 (NaN 제거된 길이)
    df_clean = df[feature_columns].dropna()
    labels_clean = labels[df.index.isin(df_clean.index)]

    X, y = create_sequences(scaled_data, labels_clean, sequence_length=sequence_length)

    # 4. 학습/검증/테스트 분할
    logger.info("4. 데이터 분할 중...")
    X_train, X_val, X_test, y_train, y_val, y_test = split_train_val_test(
        X, y, train_ratio=train_ratio, val_ratio=val_ratio, test_ratio=test_ratio
    )

    logger.info("=== 전처리 완료 ===")

    return {
        'X_train': X_train,
        'X_val': X_val,
        'X_test': X_test,
        'y_train': y_train,
        'y_val': y_val,
        'y_test': y_test,
        'scaler': preprocessor,
        'feature_columns': feature_columns
    }


def calculate_class_weights(y: np.ndarray) -> dict:
    """
    클래스 불균형 처리를 위한 가중치 계산

    Args:
        y: 레이블 배열

    Returns:
        클래스별 가중치 딕셔너리 {0: weight_0, 1: weight_1}
    """
    from collections import Counter

    # 무효 레이블 제거
    y_valid = y[y != -1]

    # 클래스별 개수
    counter = Counter(y_valid)
    total = len(y_valid)

    # 가중치 계산 (역빈도)
    weights = {}
    for label, count in counter.items():
        weights[label] = total / (len(counter) * count)

    logger.info(f"클래스 분포: {dict(counter)}")
    logger.info(f"클래스 가중치: {weights}")

    return weights


if __name__ == "__main__":
    # 테스트 코드
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

    from src.database.db_setup import get_session
    from src.database.models import KRStock
    from src.utils.technical_indicators import add_all_technical_indicators, get_feature_columns

    print("=== 데이터 전처리 테스트 ===\n")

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

    # LSTM 데이터 준비
    feature_cols = get_feature_columns()
    result = prepare_lstm_data(
        df=df_with_indicators,
        feature_columns=feature_cols,
        sequence_length=10,  # 테스트용으로 짧게
        threshold=0.02
    )

    # 결과 확인
    print(f"\n최종 데이터 형태:")
    print(f"  X_train: {result['X_train'].shape}")
    print(f"  X_val: {result['X_val'].shape}")
    print(f"  X_test: {result['X_test'].shape}")
    print(f"  y_train: {result['y_train'].shape}")
    print(f"  y_val: {result['y_val'].shape}")
    print(f"  y_test: {result['y_test'].shape}")

    # 클래스 분포 확인
    print(f"\n학습 데이터 클래스 분포:")
    unique, counts = np.unique(result['y_train'], return_counts=True)
    for label, count in zip(unique, counts):
        label_name = "Buy" if label == 1 else "Sell"
        print(f"  {label_name} ({label}): {count}개 ({count/len(result['y_train'])*100:.1f}%)")

    # 클래스 가중치
    weights = calculate_class_weights(result['y_train'])

    session.close()
    print("\n✅ 테스트 완료")
