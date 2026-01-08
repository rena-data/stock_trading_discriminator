"""
앙상블 모델

여러 모델의 예측을 결합하여 더 robust한 예측 수행:
- LSTM 모델
- Attention LSTM 모델
- 다양한 하이퍼파라미터 설정의 모델들
- Voting (Soft/Hard) 방식

Usage:
    # 앙상블 생성
    ensemble = StockEnsemble(model_paths=['model1.pth', 'model2.pth', 'model3.pth'])

    # 예측
    prediction = ensemble.predict(df, method='soft_voting')
"""

import os
import sys
import torch
import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional
import logging

# 프로젝트 루트 경로 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.ml.lstm_model import get_model
from src.utils.technical_indicators import add_all_technical_indicators
from src.utils.advanced_features import add_advanced_features

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StockEnsemble:
    """주식 예측 앙상블 모델"""

    def __init__(self, model_paths: List[str], device=None):
        """
        Args:
            model_paths: 모델 파일 경로 리스트
            device: 디바이스 (None이면 자동 감지)
        """
        self.model_paths = [Path(p) for p in model_paths]
        self.device = device if device else torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.models = []
        self.configs = []

        # 모델 로드
        self._load_models()

        logger.info(f"앙상블 초기화 완료: {len(self.models)}개 모델")
        logger.info(f"디바이스: {self.device}")

    def _load_models(self):
        """모델들을 로드"""
        for model_path in self.model_paths:
            try:
                logger.info(f"모델 로드 중: {model_path}")

                # 체크포인트 로드
                checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)

                # 설정 로드
                model_config = checkpoint['model_config']
                preprocessing_config = checkpoint['preprocessing_config']

                # 모델 생성 및 가중치 로드
                model = get_model(**model_config)
                model.load_state_dict(checkpoint['model_state_dict'])
                model.to(self.device)
                model.eval()

                self.models.append(model)
                self.configs.append({
                    'model_config': model_config,
                    'preprocessing_config': preprocessing_config,
                    'path': model_path
                })

                logger.info(f"  ✓ 로드 완료: {model_path.name}")

            except Exception as e:
                logger.error(f"  ✗ 로드 실패: {model_path} - {str(e)}")

        if len(self.models) == 0:
            raise ValueError("로드된 모델이 없습니다")

    def _prepare_data_for_model(self, df: pd.DataFrame, config: Dict) -> torch.Tensor:
        """
        특정 모델을 위한 데이터 준비

        Args:
            df: 주가 데이터프레임
            config: 모델 설정

        Returns:
            준비된 텐서
        """
        preprocessing_config = config['preprocessing_config']

        # 기술적 지표 추가
        df_with_indicators = add_all_technical_indicators(df)

        # 고급 피처 추가 (선택적)
        df_enhanced = add_advanced_features(df_with_indicators)

        # 피처 선택
        feature_columns = preprocessing_config['feature_columns']
        scaler = preprocessing_config['scaler']
        sequence_length = preprocessing_config['sequence_length']

        # 사용 가능한 피처만 선택
        available_features = [col for col in feature_columns if col in df_enhanced.columns]

        if len(available_features) < len(feature_columns):
            logger.warning(f"일부 피처 누락: {len(available_features)}/{len(feature_columns)}")

        # NaN 제거
        df_clean = df_enhanced[available_features].dropna()

        if len(df_clean) < sequence_length:
            raise ValueError(f"데이터 부족: {len(df_clean)} < {sequence_length}")

        # 정규화
        scaled_data = scaler.transform(df_clean)

        # 마지막 시퀀스 생성
        last_sequence = scaled_data[-sequence_length:]
        X = np.array([last_sequence])  # (1, sequence_length, n_features)

        return torch.FloatTensor(X)

    def predict(
        self,
        df: pd.DataFrame,
        method: str = 'soft_voting',
        return_details: bool = False
    ) -> Dict:
        """
        앙상블 예측

        Args:
            df: 주가 데이터프레임
            method: 앙상블 방법 ('soft_voting', 'hard_voting', 'weighted_voting')
            return_details: 개별 모델 예측 결과 반환 여부

        Returns:
            예측 결과 딕셔너리
        """
        predictions = []
        probabilities = []

        # 각 모델로 예측
        for idx, (model, config) in enumerate(zip(self.models, self.configs)):
            try:
                # 데이터 준비
                X = self._prepare_data_for_model(df, config).to(self.device)

                # 예측
                with torch.no_grad():
                    probability = model(X).item()

                predictions.append(1 if probability >= 0.5 else 0)
                probabilities.append(probability)

                logger.debug(f"모델 {idx+1}: prob={probability:.4f}, pred={predictions[-1]}")

            except Exception as e:
                logger.error(f"모델 {idx+1} 예측 실패: {str(e)}")
                continue

        if len(predictions) == 0:
            raise ValueError("예측에 성공한 모델이 없습니다")

        # 앙상블 방법에 따라 결합
        if method == 'soft_voting':
            # 확률의 평균
            ensemble_probability = np.mean(probabilities)
            ensemble_prediction = 1 if ensemble_probability >= 0.5 else 0

        elif method == 'hard_voting':
            # 다수결
            ensemble_prediction = 1 if np.sum(predictions) > len(predictions) / 2 else 0
            ensemble_probability = np.sum(predictions) / len(predictions)

        elif method == 'weighted_voting':
            # 성능 가중치 (간단한 예: 확률 절댓값 기반)
            weights = np.array([abs(p - 0.5) for p in probabilities])
            weights = weights / np.sum(weights)

            ensemble_probability = np.sum(np.array(probabilities) * weights)
            ensemble_prediction = 1 if ensemble_probability >= 0.5 else 0

        else:
            raise ValueError(f"Invalid method: {method}")

        # 신뢰도 계산
        confidence = abs(ensemble_probability - 0.5) * 2

        # 추천 메시지
        if ensemble_prediction == 1:
            if confidence >= 0.7:
                recommendation = "강한 매수 신호 (앙상블)"
            elif confidence >= 0.4:
                recommendation = "매수 신호 (앙상블)"
            else:
                recommendation = "약한 매수 신호 (앙상블)"
        else:
            if confidence >= 0.7:
                recommendation = "강한 매도 신호 (앙상블)"
            elif confidence >= 0.4:
                recommendation = "매도 신호 (앙상블)"
            else:
                recommendation = "약한 매도 신호 (앙상블)"

        result = {
            'signal': ensemble_prediction,
            'signal_name': '매수' if ensemble_prediction == 1 else '매도',
            'probability': ensemble_probability,
            'confidence': confidence,
            'recommendation': recommendation,
            'ensemble_method': method,
            'num_models': len(predictions)
        }

        # 개별 모델 결과 포함 (선택적)
        if return_details:
            result['individual_predictions'] = predictions
            result['individual_probabilities'] = probabilities

        return result


def train_ensemble_models(
    ticker: str = '005930',
    n_models: int = 5,
    save_dir: str = 'src/ml/ensemble_models'
) -> List[str]:
    """
    앙상블용 여러 모델 학습

    다양한 설정으로 여러 모델을 학습하여 앙상블 구성

    Args:
        ticker: 종목 코드
        n_models: 학습할 모델 개수
        save_dir: 모델 저장 디렉토리

    Returns:
        학습된 모델 경로 리스트
    """
    from src.ml.train import train_model

    # 다양한 설정 정의
    configs = [
        {'hidden_size': 128, 'num_layers': 2, 'dropout': 0.3, 'sequence_length': 60, 'threshold': 0.015},
        {'hidden_size': 256, 'num_layers': 2, 'dropout': 0.3, 'sequence_length': 60, 'threshold': 0.015},
        {'hidden_size': 128, 'num_layers': 3, 'dropout': 0.4, 'sequence_length': 90, 'threshold': 0.01},
        {'hidden_size': 256, 'num_layers': 3, 'dropout': 0.3, 'sequence_length': 60, 'threshold': 0.02},
        {'hidden_size': 128, 'num_layers': 2, 'dropout': 0.2, 'sequence_length': 30, 'threshold': 0.015},
    ]

    model_paths = []

    for idx, config in enumerate(configs[:n_models]):
        logger.info(f"\n앙상블 모델 {idx+1}/{n_models} 학습 시작")
        logger.info(f"설정: {config}")

        try:
            model_save_dir = f"{save_dir}/model_{idx+1}"

            model, history = train_model(
                ticker=ticker,
                model_type='lstm',
                sequence_length=config['sequence_length'],
                threshold=config['threshold'],
                hidden_size=config['hidden_size'],
                num_layers=config['num_layers'],
                dropout=config['dropout'],
                bidirectional=False,
                batch_size=32,
                epochs=100,
                lr=0.001,
                patience=15,
                save_dir=model_save_dir
            )

            model_path = f"{model_save_dir}/{ticker}_lstm_final.pth"
            model_paths.append(model_path)

            logger.info(f"✓ 모델 {idx+1} 학습 완료: {model_path}")

        except Exception as e:
            logger.error(f"✗ 모델 {idx+1} 학습 실패: {str(e)}")
            continue

    logger.info(f"\n앙상블 모델 학습 완료: {len(model_paths)}개 모델")
    return model_paths


def main():
    """메인 함수"""
    import argparse

    parser = argparse.ArgumentParser(description='앙상블 모델')
    parser.add_argument('--mode', type=str, default='predict',
                       choices=['train', 'predict'], help='모드')
    parser.add_argument('--ticker', type=str, default='005930', help='종목 코드')
    parser.add_argument('--model_paths', nargs='+',
                       help='앙상블에 사용할 모델 경로 리스트')
    parser.add_argument('--n_models', type=int, default=5,
                       help='학습할 모델 개수 (train 모드)')
    parser.add_argument('--method', type=str, default='soft_voting',
                       choices=['soft_voting', 'hard_voting', 'weighted_voting'],
                       help='앙상블 방법')

    args = parser.parse_args()

    if args.mode == 'train':
        logger.info("앙상블 모델 학습 모드")
        model_paths = train_ensemble_models(
            ticker=args.ticker,
            n_models=args.n_models
        )
        logger.info(f"학습된 모델: {model_paths}")

    elif args.mode == 'predict':
        if not args.model_paths:
            logger.error("--model_paths를 지정해주세요")
            return

        logger.info("앙상블 예측 모드")

        # 데이터 로드
        from src.database.db_setup import get_session
        from src.database.models import KRStock

        session = get_session(db_type='sqlite')
        stocks = session.query(KRStock).filter_by(ticker=args.ticker).order_by(KRStock.date).all()
        session.close()

        if not stocks:
            logger.error(f"데이터 없음: {args.ticker}")
            return

        df = pd.DataFrame({
            'date': [s.date for s in stocks],
            'open': [s.open for s in stocks],
            'high': [s.high for s in stocks],
            'low': [s.low for s in stocks],
            'close': [s.close for s in stocks],
            'volume': [s.volume for s in stocks]
        })

        # 앙상블 예측
        ensemble = StockEnsemble(model_paths=args.model_paths)
        result = ensemble.predict(df, method=args.method, return_details=True)

        logger.info("\n=== 앙상블 예측 결과 ===")
        logger.info(f"신호: {result['signal_name']} ({result['signal']})")
        logger.info(f"확률: {result['probability']:.4f}")
        logger.info(f"신뢰도: {result['confidence']:.4f}")
        logger.info(f"추천: {result['recommendation']}")
        logger.info(f"방법: {result['ensemble_method']}")
        logger.info(f"모델 수: {result['num_models']}")

        if 'individual_predictions' in result:
            logger.info("\n개별 모델 예측:")
            for idx, (pred, prob) in enumerate(zip(result['individual_predictions'],
                                                     result['individual_probabilities'])):
                logger.info(f"  모델 {idx+1}: {pred} (prob={prob:.4f})")


if __name__ == "__main__":
    main()
