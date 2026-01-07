"""
LSTM 모델 아키텍처

PyTorch를 사용한 시계열 예측 LSTM 모델
Buy/Sell 신호 예측을 위한 이진 분류 모델
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LSTMClassifier(nn.Module):
    """
    LSTM 기반 주식 매매 신호 분류 모델

    아키텍처:
    - Input Layer: (batch_size, sequence_length, n_features)
    - LSTM Layers: 다층 LSTM (configurable)
    - Dropout: 과적합 방지
    - Fully Connected: 최종 분류층
    - Output: 이진 분류 (Buy/Sell)
    """

    def __init__(
        self,
        input_size: int,
        hidden_size: int = 128,
        num_layers: int = 2,
        dropout: float = 0.3,
        bidirectional: bool = False
    ):
        """
        Args:
            input_size: 입력 피처 개수 (기술적 지표 개수)
            hidden_size: LSTM 히든 레이어 크기
            num_layers: LSTM 레이어 개수
            dropout: 드롭아웃 비율
            bidirectional: 양방향 LSTM 사용 여부
        """
        super(LSTMClassifier, self).__init__()

        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.bidirectional = bidirectional

        # LSTM Layer
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=bidirectional
        )

        # Dropout
        self.dropout = nn.Dropout(dropout)

        # Fully Connected Layers
        fc_input_size = hidden_size * 2 if bidirectional else hidden_size

        self.fc1 = nn.Linear(fc_input_size, 64)
        self.fc2 = nn.Linear(64, 32)
        self.fc3 = nn.Linear(32, 1)

        # Activation Functions
        self.relu = nn.ReLU()
        self.sigmoid = nn.Sigmoid()

        logger.info(f"LSTM 모델 초기화: input_size={input_size}, hidden_size={hidden_size}, "
                   f"num_layers={num_layers}, bidirectional={bidirectional}")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        순전파

        Args:
            x: 입력 텐서 (batch_size, sequence_length, input_size)

        Returns:
            출력 텐서 (batch_size, 1) - 확률값 (0~1)
        """
        # LSTM
        # h_0, c_0: (num_layers * num_directions, batch_size, hidden_size)
        lstm_out, (h_n, c_n) = self.lstm(x)

        # 마지막 타임스텝의 출력 사용
        # lstm_out[:, -1, :] = (batch_size, hidden_size * num_directions)
        last_output = lstm_out[:, -1, :]

        # Dropout
        out = self.dropout(last_output)

        # Fully Connected Layers
        out = self.fc1(out)
        out = self.relu(out)
        out = self.dropout(out)

        out = self.fc2(out)
        out = self.relu(out)
        out = self.dropout(out)

        out = self.fc3(out)
        out = self.sigmoid(out)  # 0~1 확률값

        return out

    def predict(self, x: torch.Tensor, threshold: float = 0.5) -> np.ndarray:
        """
        예측 수행

        Args:
            x: 입력 텐서
            threshold: 분류 임계값 (기본: 0.5)

        Returns:
            예측 레이블 (0 또는 1)
        """
        self.eval()
        with torch.no_grad():
            probabilities = self.forward(x)
            predictions = (probabilities >= threshold).int().cpu().numpy()
        return predictions.flatten()

    def predict_proba(self, x: torch.Tensor) -> np.ndarray:
        """
        확률 예측

        Args:
            x: 입력 텐서

        Returns:
            확률값 (0~1)
        """
        self.eval()
        with torch.no_grad():
            probabilities = self.forward(x)
        return probabilities.cpu().numpy().flatten()


class AttentionLSTM(nn.Module):
    """
    Attention 메커니즘이 적용된 LSTM 모델

    각 타임스텝의 중요도를 학습하여 더 정확한 예측 수행
    """

    def __init__(
        self,
        input_size: int,
        hidden_size: int = 128,
        num_layers: int = 2,
        dropout: float = 0.3
    ):
        """
        Args:
            input_size: 입력 피처 개수
            hidden_size: LSTM 히든 레이어 크기
            num_layers: LSTM 레이어 개수
            dropout: 드롭아웃 비율
        """
        super(AttentionLSTM, self).__init__()

        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers

        # LSTM Layer
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )

        # Attention Layer
        self.attention = nn.Linear(hidden_size, 1)

        # Dropout
        self.dropout = nn.Dropout(dropout)

        # Fully Connected Layers
        self.fc1 = nn.Linear(hidden_size, 64)
        self.fc2 = nn.Linear(64, 32)
        self.fc3 = nn.Linear(32, 1)

        # Activation Functions
        self.relu = nn.ReLU()
        self.sigmoid = nn.Sigmoid()
        self.softmax = nn.Softmax(dim=1)

        logger.info(f"Attention LSTM 모델 초기화: input_size={input_size}, "
                   f"hidden_size={hidden_size}, num_layers={num_layers}")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        순전파 (Attention 적용)

        Args:
            x: 입력 텐서 (batch_size, sequence_length, input_size)

        Returns:
            출력 텐서 (batch_size, 1)
        """
        # LSTM
        # lstm_out: (batch_size, sequence_length, hidden_size)
        lstm_out, (h_n, c_n) = self.lstm(x)

        # Attention Weights
        # attention_scores: (batch_size, sequence_length, 1)
        attention_scores = self.attention(lstm_out)

        # attention_weights: (batch_size, sequence_length, 1)
        attention_weights = self.softmax(attention_scores)

        # Weighted Sum
        # context_vector: (batch_size, hidden_size)
        context_vector = torch.sum(attention_weights * lstm_out, dim=1)

        # Dropout
        out = self.dropout(context_vector)

        # Fully Connected Layers
        out = self.fc1(out)
        out = self.relu(out)
        out = self.dropout(out)

        out = self.fc2(out)
        out = self.relu(out)
        out = self.dropout(out)

        out = self.fc3(out)
        out = self.sigmoid(out)

        return out

    def predict(self, x: torch.Tensor, threshold: float = 0.5) -> np.ndarray:
        """예측 수행"""
        self.eval()
        with torch.no_grad():
            probabilities = self.forward(x)
            predictions = (probabilities >= threshold).int().cpu().numpy()
        return predictions.flatten()

    def predict_proba(self, x: torch.Tensor) -> np.ndarray:
        """확률 예측"""
        self.eval()
        with torch.no_grad():
            probabilities = self.forward(x)
        return probabilities.cpu().numpy().flatten()


def get_model(
    model_type: str,
    input_size: int,
    hidden_size: int = 128,
    num_layers: int = 2,
    dropout: float = 0.3,
    bidirectional: bool = False
) -> nn.Module:
    """
    모델 팩토리 함수

    Args:
        model_type: 'lstm' 또는 'attention_lstm'
        input_size: 입력 피처 개수
        hidden_size: 히든 레이어 크기
        num_layers: 레이어 개수
        dropout: 드롭아웃 비율
        bidirectional: 양방향 LSTM 여부 (attention_lstm에서는 미지원)

    Returns:
        PyTorch 모델
    """
    if model_type == 'lstm':
        return LSTMClassifier(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout,
            bidirectional=bidirectional
        )
    elif model_type == 'attention_lstm':
        return AttentionLSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout
        )
    else:
        raise ValueError(f"지원하지 않는 모델 타입: {model_type}")


if __name__ == "__main__":
    # 테스트 코드
    print("=== LSTM 모델 테스트 ===\n")

    # 파라미터
    batch_size = 32
    sequence_length = 60
    input_size = 27  # 기술적 지표 개수

    # 더미 데이터 생성
    x = torch.randn(batch_size, sequence_length, input_size)

    # 1. 기본 LSTM 모델
    print("1. 기본 LSTM 모델")
    model_lstm = get_model('lstm', input_size=input_size)
    output_lstm = model_lstm(x)
    print(f"   입력 형태: {x.shape}")
    print(f"   출력 형태: {output_lstm.shape}")
    print(f"   출력 샘플: {output_lstm[:5].flatten()}")

    # 2. Bidirectional LSTM
    print("\n2. Bidirectional LSTM")
    model_bilstm = get_model('lstm', input_size=input_size, bidirectional=True)
    output_bilstm = model_bilstm(x)
    print(f"   출력 형태: {output_bilstm.shape}")

    # 3. Attention LSTM
    print("\n3. Attention LSTM")
    model_attention = get_model('attention_lstm', input_size=input_size)
    output_attention = model_attention(x)
    print(f"   출력 형태: {output_attention.shape}")

    # 4. 예측 테스트
    print("\n4. 예측 테스트")
    predictions = model_lstm.predict(x, threshold=0.5)
    probabilities = model_lstm.predict_proba(x)
    print(f"   예측 레이블: {predictions[:10]}")
    print(f"   확률값: {probabilities[:10]}")
    print(f"   Buy 비율: {predictions.sum() / len(predictions) * 100:.1f}%")

    # 5. 모델 파라미터 개수
    print("\n5. 모델 파라미터 개수")
    total_params = sum(p.numel() for p in model_lstm.parameters())
    trainable_params = sum(p.numel() for p in model_lstm.parameters() if p.requires_grad)
    print(f"   전체 파라미터: {total_params:,}개")
    print(f"   학습 가능 파라미터: {trainable_params:,}개")

    print("\n✅ 테스트 완료")
