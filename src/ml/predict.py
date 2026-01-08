"""
주식 매매 신호 예측 스크립트

학습된 LSTM 모델을 사용하여 매매 신호 예측
- 모델 로드
- 실시간 데이터 예측
- 매매 신호 생성
"""

import os
import sys
import numpy as np
import pandas as pd
import torch
from pathlib import Path
from datetime import datetime, timedelta
import logging

# 프로젝트 루트 경로 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.database.db_setup import get_session
from src.database.models import KRStock
from src.utils.technical_indicators import add_all_technical_indicators
from src.ml.lstm_model import get_model

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StockPredictor:
    """주식 매매 신호 예측기"""

    def __init__(self, model_path, device=None):
        """
        Args:
            model_path: 학습된 모델 경로
            device: 디바이스 (None이면 자동 감지)
        """
        self.model_path = Path(model_path)
        self.device = device if device else torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        # 모델 및 설정 로드
        self._load_model()

        logger.info(f"예측기 초기화 완료: {self.model_path}")
        logger.info(f"디바이스: {self.device}")

    def _load_model(self):
        """모델 및 설정 로드"""
        logger.info(f"모델 로드 중: {self.model_path}")

        checkpoint = torch.load(self.model_path, map_location=self.device, weights_only=False)

        # 설정 로드
        self.model_config = checkpoint['model_config']
        self.preprocessing_config = checkpoint['preprocessing_config']

        # 모델 생성 및 가중치 로드
        self.model = get_model(**self.model_config)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.to(self.device)
        self.model.eval()

        # 전처리 설정
        self.scaler = self.preprocessing_config['scaler']
        self.feature_columns = self.preprocessing_config['feature_columns']
        self.sequence_length = self.preprocessing_config['sequence_length']
        self.threshold = self.preprocessing_config['threshold']

        logger.info(f"모델 로드 완료")
        logger.info(f"  - 시퀀스 길이: {self.sequence_length}")
        logger.info(f"  - 피처 개수: {len(self.feature_columns)}")
        logger.info(f"  - 매수 임계값: {self.threshold}")

    def prepare_data(self, df):
        """
        예측을 위한 데이터 준비

        Args:
            df: 주가 데이터프레임 (최소 sequence_length + 60개 이상 필요)

        Returns:
            정규화된 시퀀스 데이터
        """
        # 기술적 지표 추가
        df_with_indicators = add_all_technical_indicators(df)

        # 피처 선택 및 NaN 제거
        df_clean = df_with_indicators[self.feature_columns].dropna()

        if len(df_clean) < self.sequence_length:
            raise ValueError(f"데이터가 부족합니다. 최소 {self.sequence_length}개 필요 (현재: {len(df_clean)}개)")

        # 정규화
        scaled_data = self.scaler.transform(df_clean)

        # 마지막 시퀀스 생성
        last_sequence = scaled_data[-self.sequence_length:]
        X = np.array([last_sequence])  # (1, sequence_length, n_features)

        return torch.FloatTensor(X)

    def predict(self, df, return_probability=False):
        """
        매매 신호 예측

        Args:
            df: 주가 데이터프레임
            return_probability: 확률값 반환 여부

        Returns:
            예측 신호 (0: Sell, 1: Buy) 또는 확률값
        """
        X = self.prepare_data(df).to(self.device)

        with torch.no_grad():
            probability = self.model(X).item()

        if return_probability:
            return probability
        else:
            return 1 if probability >= 0.5 else 0

    def predict_with_confidence(self, df):
        """
        신뢰도와 함께 예측

        Args:
            df: 주가 데이터프레임

        Returns:
            딕셔너리 {
                'signal': 예측 신호 (0 or 1),
                'probability': 확률값,
                'confidence': 신뢰도,
                'recommendation': 추천 메시지
            }
        """
        probability = self.predict(df, return_probability=True)
        signal = 1 if probability >= 0.5 else 0

        # 신뢰도 계산 (확률이 0.5에서 멀수록 높음)
        confidence = abs(probability - 0.5) * 2  # 0~1 범위

        # 추천 메시지
        if signal == 1:
            if confidence >= 0.7:
                recommendation = "강한 매수 신호"
            elif confidence >= 0.4:
                recommendation = "매수 신호"
            else:
                recommendation = "약한 매수 신호 (주의)"
        else:
            if confidence >= 0.7:
                recommendation = "강한 매도 신호"
            elif confidence >= 0.4:
                recommendation = "매도 신호"
            else:
                recommendation = "약한 매도 신호 (주의)"

        return {
            'signal': signal,
            'signal_name': '매수' if signal == 1 else '매도',
            'probability': probability,
            'confidence': confidence,
            'recommendation': recommendation
        }

    def predict_batch(self, df_list):
        """
        배치 예측

        Args:
            df_list: 데이터프레임 리스트

        Returns:
            예측 결과 리스트
        """
        results = []
        for df in df_list:
            try:
                result = self.predict_with_confidence(df)
                results.append(result)
            except Exception as e:
                logger.error(f"예측 실패: {e}")
                results.append(None)

        return results


def predict_stock(ticker, model_path='src/ml/models/005930_lstm_final.pth', db_type='sqlite'):
    """
    특정 종목의 매매 신호 예측

    Args:
        ticker: 종목 코드
        model_path: 모델 경로
        db_type: 데이터베이스 타입

    Returns:
        예측 결과 딕셔너리
    """
    logger.info(f"=" * 60)
    logger.info(f"주식 매매 신호 예측: {ticker}")
    logger.info(f"=" * 60)

    # 데이터 로드
    session = get_session(db_type=db_type)
    stocks = session.query(KRStock).filter_by(ticker=ticker).order_by(KRStock.date).all()

    if not stocks:
        session.close()
        raise ValueError(f"데이터가 없습니다: {ticker}")

    # 데이터프레임 변환
    data = {
        'date': [s.date for s in stocks],
        'open': [s.open for s in stocks],
        'high': [s.high for s in stocks],
        'low': [s.low for s in stocks],
        'close': [s.close for s in stocks],
        'volume': [s.volume for s in stocks]
    }
    df = pd.DataFrame(data)

    session.close()

    logger.info(f"데이터 로드 완료: {len(df)}개 레코드")
    logger.info(f"기간: {df['date'].min()} ~ {df['date'].max()}")
    logger.info(f"최근 종가: {df['close'].iloc[-1]:,.0f}원\n")

    # 예측기 생성
    predictor = StockPredictor(model_path)

    # 예측
    result = predictor.predict_with_confidence(df)

    logger.info("=" * 60)
    logger.info("예측 결과")
    logger.info("=" * 60)
    logger.info(f"신호: {result['signal_name']} ({result['signal']})")
    logger.info(f"확률: {result['probability']:.4f}")
    logger.info(f"신뢰도: {result['confidence']:.4f}")
    logger.info(f"추천: {result['recommendation']}")
    logger.info("=" * 60)

    return result


def predict_all_stocks(model_path='src/ml/models/005930_lstm_final.pth', db_type='sqlite'):
    """
    전체 종목의 매매 신호 예측

    Args:
        model_path: 모델 경로
        db_type: 데이터베이스 타입

    Returns:
        예측 결과 DataFrame
    """
    logger.info("=" * 60)
    logger.info("전체 종목 매매 신호 예측")
    logger.info("=" * 60)

    # 예측기 생성
    predictor = StockPredictor(model_path)

    # 데이터베이스에서 종목 목록 조회
    session = get_session(db_type=db_type)
    tickers = session.query(KRStock.ticker, KRStock.ticker_name).distinct().all()

    results = []

    for ticker, ticker_name in tickers:
        logger.info(f"\n예측 중: {ticker} ({ticker_name})")

        # 데이터 로드
        stocks = session.query(KRStock).filter_by(ticker=ticker).order_by(KRStock.date).all()

        if not stocks:
            logger.warning(f"데이터 없음: {ticker}")
            continue

        # 데이터프레임 변환
        data = {
            'date': [s.date for s in stocks],
            'open': [s.open for s in stocks],
            'high': [s.high for s in stocks],
            'low': [s.low for s in stocks],
            'close': [s.close for s in stocks],
            'volume': [s.volume for s in stocks]
        }
        df = pd.DataFrame(data)

        try:
            # 예측
            result = predictor.predict_with_confidence(df)

            results.append({
                'ticker': ticker,
                'ticker_name': ticker_name,
                'latest_price': df['close'].iloc[-1],
                'latest_date': df['date'].iloc[-1],
                'signal': result['signal'],
                'signal_name': result['signal_name'],
                'probability': result['probability'],
                'confidence': result['confidence'],
                'recommendation': result['recommendation']
            })

            logger.info(f"  신호: {result['signal_name']} (확률: {result['probability']:.4f})")

        except Exception as e:
            logger.error(f"예측 실패: {e}")

    session.close()

    # DataFrame 변환
    df_results = pd.DataFrame(results)

    logger.info("\n" + "=" * 60)
    logger.info("전체 예측 완료")
    logger.info("=" * 60)
    logger.info(f"\n{df_results.to_string()}")

    return df_results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='주식 매매 신호 예측')
    parser.add_argument('--ticker', type=str, help='종목 코드 (지정하지 않으면 전체 종목)')
    parser.add_argument('--model', type=str, default='src/ml/models/005930_lstm_final.pth', help='모델 경로')

    args = parser.parse_args()

    if args.ticker:
        # 단일 종목 예측
        result = predict_stock(ticker=args.ticker, model_path=args.model)
    else:
        # 전체 종목 예측
        df_results = predict_all_stocks(model_path=args.model)

        # 결과 저장
        output_path = 'src/ml/predictions/latest_predictions.csv'
        os.makedirs('src/ml/predictions', exist_ok=True)
        df_results.to_csv(output_path, index=False, encoding='utf-8-sig')
        logger.info(f"\n예측 결과 저장: {output_path}")
