"""
모델 로딩 및 예측 서비스
"""

import torch
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
import sys

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

from src.ml.lstm_model import LSTMClassifier
from src.database.db_setup import get_session
from src.database.models import KRStock
from sqlalchemy import func


class ModelService:
    """모델 관리 및 예측 서비스"""

    def __init__(self):
        self.models: Dict[str, torch.nn.Module] = {}
        self.model_dir = project_root / "src" / "ml" / "models_final"
        self.sequence_length = 60
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # 지원하는 종목 목록
        self.tickers = [
            "005930",  # 삼성전자
            "000660",  # SK하이닉스
            "042700",  # 한미반도체
            "039030",  # 이오테크닉스
            "000990",  # DB하이텍
            "011070",  # LG이노텍
            "403870",  # HPSP
        ]

    def load_models(self):
        """모든 모델 로드"""
        for ticker in self.tickers:
            model_path = self.model_dir / f"{ticker}_lstm_final.pth"
            if model_path.exists():
                model = LSTMClassifier(
                    input_size=27,
                    hidden_size=128,
                    num_layers=2,
                    dropout=0.3
                ).to(self.device)

                checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)
                model.load_state_dict(checkpoint['model_state_dict'])
                model.eval()
                self.models[ticker] = model
                print(f"✓ 모델 로드 완료: {ticker}")
            else:
                print(f"⚠ 모델 파일 없음: {ticker}")

    def get_loaded_models_count(self) -> int:
        """로드된 모델 개수 반환"""
        return len(self.models)

    def predict_ticker(self, ticker: str) -> Optional[Dict]:
        """단일 종목 예측"""
        if ticker not in self.models:
            return None

        # 데이터 로드
        session = get_session(db_type='sqlite')
        try:
            # 최신 60일 데이터 조회
            records = session.query(KRStock).filter_by(ticker=ticker).order_by(
                KRStock.date.desc()
            ).limit(self.sequence_length).all()

            if len(records) < self.sequence_length:
                return None

            # 역순 정렬 (오래된 것부터)
            records = list(reversed(records))

            # 특징 추출
            features = []
            for record in records:
                feature_dict = {
                    'open': record.open,
                    'high': record.high,
                    'low': record.low,
                    'close': record.close,
                    'volume': record.volume,
                    'sma_5': record.sma_5,
                    'sma_20': record.sma_20,
                    'sma_60': record.sma_60,
                    'ema_12': record.ema_12,
                    'ema_26': record.ema_26,
                    'rsi': record.rsi,
                    'macd': record.macd,
                    'macd_signal': record.macd_signal,
                    'macd_hist': record.macd_hist,
                    'stoch_k': record.stoch_k,
                    'stoch_d': record.stoch_d,
                    'bb_upper': record.bb_upper,
                    'bb_middle': record.bb_middle,
                    'bb_lower': record.bb_lower,
                    'atr': record.atr,
                    'obv': record.obv,
                    'cci': record.cci,
                    'adx': record.adx,
                    'willr': record.willr,
                    'price_change': record.price_change,
                    'volume_change': record.volume_change,
                    'high_low_spread': record.high_low_spread,
                }
                features.append(list(feature_dict.values()))

            # NumPy 배열로 변환
            X = np.array(features, dtype=np.float32)

            # 정규화 (간단한 Min-Max)
            X_min = X.min(axis=0)
            X_max = X.max(axis=0)
            X_range = X_max - X_min
            X_range[X_range == 0] = 1  # division by zero 방지
            X = (X - X_min) / X_range

            # Tensor로 변환 (배치 차원 추가)
            X_tensor = torch.FloatTensor(X).unsqueeze(0).to(self.device)

            # 예측
            model = self.models[ticker]
            with torch.no_grad():
                output = model(X_tensor)
                probability = torch.sigmoid(output).item()

            # 신호 결정 (threshold=0.5)
            signal = 1 if probability >= 0.5 else 0

            # 신뢰도 계산 (확률이 0.5에서 얼마나 떨어져 있는지)
            confidence = abs(probability - 0.5) * 2

            # 최신 가격
            latest_price = records[-1].close

            return {
                "ticker": ticker,
                "name": records[-1].ticker_name,
                "signal": signal,
                "probability": probability,
                "confidence": confidence,
                "latest_price": latest_price
            }

        finally:
            session.close()

    def predict_all(self) -> List[Dict]:
        """전체 종목 예측"""
        results = []
        for ticker in self.tickers:
            prediction = self.predict_ticker(ticker)
            if prediction:
                results.append(prediction)
        return results


# 싱글톤 인스턴스
model_service = ModelService()
