"""
LSTM 모델 학습 스크립트

주식 매매 신호 예측을 위한 LSTM 모델 학습
- 데이터 로드 및 전처리
- 모델 학습 (PyTorch)
- 체크포인트 저장
- 학습 곡선 시각화
"""

import os
import sys
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import matplotlib.pyplot as plt
from datetime import datetime
import logging
import argparse
from pathlib import Path

# 프로젝트 루트 경로 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.database.db_setup import get_session
from src.database.models import KRStock
from src.utils.technical_indicators import add_all_technical_indicators, get_feature_columns
from src.utils.data_preprocessing import prepare_lstm_data, calculate_class_weights
from src.ml.lstm_model import get_model

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FocalLoss(nn.Module):
    """
    Focal Loss for Binary Classification

    클래스 불균형 문제를 해결하기 위한 손실 함수
    쉬운 샘플의 가중치를 낮추고 어려운 샘플에 집중

    FL(p_t) = -alpha_t * (1 - p_t)^gamma * log(p_t)
    """

    def __init__(self, alpha=0.25, gamma=2.0, reduction='mean'):
        """
        Args:
            alpha: 클래스 가중치 (기본: 0.25)
            gamma: 초점 파라미터 (기본: 2.0)
            reduction: 'mean' or 'sum'
        """
        super(FocalLoss, self).__init__()
        self.alpha = alpha
        self.gamma = gamma
        self.reduction = reduction

    def forward(self, inputs, targets):
        """
        Args:
            inputs: 모델 출력 (확률값, 0~1)
            targets: 타겟 레이블 (0 or 1)
        """
        # BCE loss 계산
        bce_loss = nn.functional.binary_cross_entropy(inputs, targets, reduction='none')

        # p_t 계산
        p_t = inputs * targets + (1 - inputs) * (1 - targets)

        # Focal Loss 계산
        focal_weight = (1 - p_t) ** self.gamma
        focal_loss = self.alpha * focal_weight * bce_loss

        if self.reduction == 'mean':
            return focal_loss.mean()
        elif self.reduction == 'sum':
            return focal_loss.sum()
        else:
            return focal_loss


class WeightedBCELoss(nn.Module):
    """
    클래스 가중치가 적용된 Binary Cross Entropy Loss
    """

    def __init__(self, pos_weight=1.0):
        """
        Args:
            pos_weight: 양성 클래스(매수)의 가중치
        """
        super(WeightedBCELoss, self).__init__()
        self.pos_weight = pos_weight

    def forward(self, inputs, targets):
        """
        Args:
            inputs: 모델 출력 (확률값)
            targets: 타겟 레이블
        """
        # 가중치 적용
        weight = targets * self.pos_weight + (1 - targets)

        # BCE loss
        bce = nn.functional.binary_cross_entropy(inputs, targets, reduction='none')

        # 가중치 적용 후 평균
        weighted_bce = (weight * bce).mean()

        return weighted_bce


class EarlyStopping:
    """조기 종료 클래스"""

    def __init__(self, patience=10, min_delta=0.001):
        """
        Args:
            patience: 개선이 없어도 기다릴 에폭 수
            min_delta: 개선으로 인정할 최소 변화량
        """
        self.patience = patience
        self.min_delta = min_delta
        self.counter = 0
        self.best_loss = None
        self.early_stop = False

    def __call__(self, val_loss):
        if self.best_loss is None:
            self.best_loss = val_loss
        elif val_loss > self.best_loss - self.min_delta:
            self.counter += 1
            logger.info(f'EarlyStopping counter: {self.counter}/{self.patience}')
            if self.counter >= self.patience:
                self.early_stop = True
        else:
            self.best_loss = val_loss
            self.counter = 0


def load_stock_data(ticker='005930', db_type='sqlite'):
    """
    데이터베이스에서 주식 데이터 로드

    Args:
        ticker: 종목 코드
        db_type: 데이터베이스 타입

    Returns:
        DataFrame
    """
    logger.info(f"데이터 로드 중: {ticker}")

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
    return df


def train_epoch(model, train_loader, criterion, optimizer, device):
    """
    1 에폭 학습

    Args:
        model: PyTorch 모델
        train_loader: 학습 데이터 로더
        criterion: 손실 함수
        optimizer: 옵티마이저
        device: 디바이스 (cpu/cuda)

    Returns:
        평균 손실
    """
    model.train()
    total_loss = 0.0

    for batch_idx, (inputs, targets) in enumerate(train_loader):
        inputs, targets = inputs.to(device), targets.to(device)

        # Forward
        optimizer.zero_grad()
        outputs = model(inputs)
        loss = criterion(outputs.squeeze(), targets.float())

        # Backward
        loss.backward()
        optimizer.step()

        total_loss += loss.item()

    return total_loss / len(train_loader)


def evaluate(model, data_loader, criterion, device):
    """
    모델 평가

    Args:
        model: PyTorch 모델
        data_loader: 데이터 로더
        criterion: 손실 함수
        device: 디바이스

    Returns:
        (평균 손실, 정확도, 정밀도, 재현율, F1 스코어)
    """
    model.eval()
    total_loss = 0.0
    all_preds = []
    all_targets = []

    with torch.no_grad():
        for inputs, targets in data_loader:
            inputs, targets = inputs.to(device), targets.to(device)

            # Forward
            outputs = model(inputs)
            loss = criterion(outputs.squeeze(), targets.float())

            total_loss += loss.item()

            # 예측값 수집
            preds = (outputs.squeeze() >= 0.5).int().cpu().numpy()
            all_preds.extend(preds)
            all_targets.extend(targets.cpu().numpy())

    # 메트릭 계산
    avg_loss = total_loss / len(data_loader)
    accuracy = accuracy_score(all_targets, all_preds)
    precision = precision_score(all_targets, all_preds, zero_division=0)
    recall = recall_score(all_targets, all_preds, zero_division=0)
    f1 = f1_score(all_targets, all_preds, zero_division=0)

    return avg_loss, accuracy, precision, recall, f1


def plot_training_history(history, save_path):
    """
    학습 곡선 시각화

    Args:
        history: 학습 기록 딕셔너리
        save_path: 저장 경로
    """
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))

    # 손실
    axes[0, 0].plot(history['train_loss'], label='Train Loss', linewidth=2)
    axes[0, 0].plot(history['val_loss'], label='Val Loss', linewidth=2)
    axes[0, 0].set_title('Loss', fontsize=14, fontweight='bold')
    axes[0, 0].set_xlabel('Epoch')
    axes[0, 0].set_ylabel('Loss')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)

    # 정확도
    axes[0, 1].plot(history['train_acc'], label='Train Accuracy', linewidth=2)
    axes[0, 1].plot(history['val_acc'], label='Val Accuracy', linewidth=2)
    axes[0, 1].set_title('Accuracy', fontsize=14, fontweight='bold')
    axes[0, 1].set_xlabel('Epoch')
    axes[0, 1].set_ylabel('Accuracy')
    axes[0, 1].legend()
    axes[0, 1].grid(True, alpha=0.3)

    # 정밀도
    axes[1, 0].plot(history['val_precision'], label='Val Precision', linewidth=2, color='orange')
    axes[1, 0].plot(history['val_recall'], label='Val Recall', linewidth=2, color='green')
    axes[1, 0].set_title('Precision & Recall', fontsize=14, fontweight='bold')
    axes[1, 0].set_xlabel('Epoch')
    axes[1, 0].set_ylabel('Score')
    axes[1, 0].legend()
    axes[1, 0].grid(True, alpha=0.3)

    # F1 스코어
    axes[1, 1].plot(history['val_f1'], label='Val F1 Score', linewidth=2, color='purple')
    axes[1, 1].set_title('F1 Score', fontsize=14, fontweight='bold')
    axes[1, 1].set_xlabel('Epoch')
    axes[1, 1].set_ylabel('F1 Score')
    axes[1, 1].legend()
    axes[1, 1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(save_path, dpi=100, bbox_inches='tight')
    plt.close()

    logger.info(f"학습 곡선 저장: {save_path}")


def train_model(
    ticker='005930',
    model_type='lstm',
    sequence_length=60,
    threshold=0.02,
    hidden_size=128,
    num_layers=2,
    dropout=0.3,
    bidirectional=False,
    batch_size=32,
    epochs=100,
    learning_rate=0.001,
    patience=10,
    device=None,
    save_dir='models'
):
    """
    LSTM 모델 학습 메인 함수

    Args:
        ticker: 종목 코드
        model_type: 모델 타입 ('lstm' or 'attention_lstm')
        sequence_length: 시퀀스 길이
        threshold: 매수 판단 임계값
        hidden_size: LSTM 히든 사이즈
        num_layers: LSTM 레이어 수
        dropout: 드롭아웃 비율
        bidirectional: 양방향 LSTM 여부
        batch_size: 배치 사이즈
        epochs: 에폭 수
        learning_rate: 학습률
        patience: 조기 종료 patience
        device: 디바이스 (None이면 자동 감지)
        save_dir: 모델 저장 디렉토리

    Returns:
        학습된 모델, 학습 기록
    """
    # 디바이스 설정
    if device is None:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    logger.info(f"사용 디바이스: {device}")

    # 저장 디렉토리 생성
    save_dir = Path(save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)

    # 1. 데이터 로드
    logger.info("=" * 60)
    logger.info("1. 데이터 로드 및 전처리")
    logger.info("=" * 60)

    df = load_stock_data(ticker=ticker)

    # 기술적 지표 추가
    df_with_indicators = add_all_technical_indicators(df)

    # LSTM 데이터 준비
    feature_cols = get_feature_columns()
    preprocessed_data = prepare_lstm_data(
        df=df_with_indicators,
        feature_columns=feature_cols,
        sequence_length=sequence_length,
        threshold=threshold,
        scaler_type='minmax',
        train_ratio=0.7,
        val_ratio=0.15,
        test_ratio=0.15
    )

    # 2. PyTorch 데이터셋 생성
    logger.info("\n" + "=" * 60)
    logger.info("2. PyTorch 데이터셋 생성")
    logger.info("=" * 60)

    X_train = torch.FloatTensor(preprocessed_data['X_train'])
    y_train = torch.LongTensor(preprocessed_data['y_train'])
    X_val = torch.FloatTensor(preprocessed_data['X_val'])
    y_val = torch.LongTensor(preprocessed_data['y_val'])
    X_test = torch.FloatTensor(preprocessed_data['X_test'])
    y_test = torch.LongTensor(preprocessed_data['y_test'])

    train_dataset = TensorDataset(X_train, y_train)
    val_dataset = TensorDataset(X_val, y_val)
    test_dataset = TensorDataset(X_test, y_test)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)

    logger.info(f"학습 배치 수: {len(train_loader)}")
    logger.info(f"검증 배치 수: {len(val_loader)}")
    logger.info(f"테스트 배치 수: {len(test_loader)}")

    # 3. 모델 생성
    logger.info("\n" + "=" * 60)
    logger.info("3. 모델 생성")
    logger.info("=" * 60)

    input_size = len(feature_cols)
    model = get_model(
        model_type=model_type,
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        dropout=dropout,
        bidirectional=bidirectional
    )
    model = model.to(device)

    # 파라미터 개수
    total_params = sum(p.numel() for p in model.parameters())
    logger.info(f"전체 파라미터: {total_params:,}개")

    # 4. 손실 함수 및 옵티마이저
    logger.info("\n" + "=" * 60)
    logger.info("4. 손실 함수 및 옵티마이저 설정")
    logger.info("=" * 60)

    # 클래스 가중치 계산
    class_weights_dict = calculate_class_weights(y_train.numpy())
    pos_weight = class_weights_dict[1] / class_weights_dict[0]  # 매수 클래스 가중치

    # 손실 함수 선택 (WeightedBCELoss 사용)
    # 소수 클래스(매수)에 더 높은 가중치 적용
    criterion = WeightedBCELoss(pos_weight=pos_weight * 2.0)  # 가중치 2배 증폭

    # 대안1: Focal Loss
    # criterion = FocalLoss(alpha=0.75, gamma=2.0)

    # 대안2: 기본 BCELoss (비교용)
    # criterion = nn.BCELoss()

    optimizer = optim.Adam(model.parameters(), lr=learning_rate)

    logger.info(f"손실 함수: WeightedBCELoss (pos_weight={pos_weight * 2.0:.2f})")
    logger.info(f"옵티마이저: Adam (lr={learning_rate})")
    logger.info(f"클래스 가중치: {class_weights_dict}")
    logger.info(f"매수 클래스 상대 가중치: {pos_weight:.2f}")

    # 5. 학습
    logger.info("\n" + "=" * 60)
    logger.info("5. 모델 학습 시작")
    logger.info("=" * 60)

    history = {
        'train_loss': [],
        'val_loss': [],
        'train_acc': [],
        'val_acc': [],
        'val_precision': [],
        'val_recall': [],
        'val_f1': []
    }

    best_val_loss = float('inf')
    best_model_path = save_dir / f'{ticker}_{model_type}_best.pth'

    early_stopping = EarlyStopping(patience=patience)

    for epoch in range(epochs):
        # 학습
        train_loss = train_epoch(model, train_loader, criterion, optimizer, device)

        # 평가
        train_loss_eval, train_acc, _, _, _ = evaluate(model, train_loader, criterion, device)
        val_loss, val_acc, val_precision, val_recall, val_f1 = evaluate(model, val_loader, criterion, device)

        # 기록
        history['train_loss'].append(train_loss)
        history['val_loss'].append(val_loss)
        history['train_acc'].append(train_acc)
        history['val_acc'].append(val_acc)
        history['val_precision'].append(val_precision)
        history['val_recall'].append(val_recall)
        history['val_f1'].append(val_f1)

        # 로그
        logger.info(f"Epoch [{epoch+1}/{epochs}] "
                   f"Train Loss: {train_loss:.4f} | "
                   f"Val Loss: {val_loss:.4f} | "
                   f"Val Acc: {val_acc:.4f} | "
                   f"Val F1: {val_f1:.4f}")

        # 베스트 모델 저장
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_loss,
                'val_acc': val_acc,
                'val_f1': val_f1,
                'model_config': {
                    'model_type': model_type,
                    'input_size': input_size,
                    'hidden_size': hidden_size,
                    'num_layers': num_layers,
                    'dropout': dropout,
                    'bidirectional': bidirectional
                },
                'preprocessing_config': {
                    'sequence_length': sequence_length,
                    'threshold': threshold,
                    'scaler': preprocessed_data['scaler'],
                    'feature_columns': feature_cols
                }
            }, best_model_path)
            logger.info(f"✓ 베스트 모델 저장: {best_model_path}")

        # 조기 종료 체크
        early_stopping(val_loss)
        if early_stopping.early_stop:
            logger.info(f"\n조기 종료: Epoch {epoch+1}")
            break

    # 6. 테스트 평가
    logger.info("\n" + "=" * 60)
    logger.info("6. 테스트 세트 평가")
    logger.info("=" * 60)

    # 베스트 모델 로드
    checkpoint = torch.load(best_model_path, weights_only=False)
    model.load_state_dict(checkpoint['model_state_dict'])

    test_loss, test_acc, test_precision, test_recall, test_f1 = evaluate(model, test_loader, criterion, device)

    logger.info(f"테스트 손실: {test_loss:.4f}")
    logger.info(f"테스트 정확도: {test_acc:.4f}")
    logger.info(f"테스트 정밀도: {test_precision:.4f}")
    logger.info(f"테스트 재현율: {test_recall:.4f}")
    logger.info(f"테스트 F1: {test_f1:.4f}")

    # 7. 학습 곡선 저장
    plot_path = save_dir / f'{ticker}_{model_type}_training_history.png'
    plot_training_history(history, plot_path)

    # 8. 최종 모델 저장
    final_model_path = save_dir / f'{ticker}_{model_type}_final.pth'
    torch.save({
        'model_state_dict': model.state_dict(),
        'test_metrics': {
            'loss': test_loss,
            'accuracy': test_acc,
            'precision': test_precision,
            'recall': test_recall,
            'f1': test_f1
        },
        'model_config': checkpoint['model_config'],
        'preprocessing_config': checkpoint['preprocessing_config']
    }, final_model_path)

    logger.info(f"\n최종 모델 저장: {final_model_path}")
    logger.info("\n" + "=" * 60)
    logger.info("학습 완료!")
    logger.info("=" * 60)

    return model, history


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='LSTM 모델 학습')
    parser.add_argument('--ticker', type=str, default='005930', help='종목 코드 (기본: 삼성전자)')
    parser.add_argument('--model_type', type=str, default='lstm', choices=['lstm', 'attention_lstm'], help='모델 타입')
    parser.add_argument('--sequence_length', type=int, default=60, help='시퀀스 길이')
    parser.add_argument('--threshold', type=float, default=0.02, help='매수 판단 임계값')
    parser.add_argument('--hidden_size', type=int, default=128, help='LSTM 히든 사이즈')
    parser.add_argument('--num_layers', type=int, default=2, help='LSTM 레이어 수')
    parser.add_argument('--dropout', type=float, default=0.3, help='드롭아웃 비율')
    parser.add_argument('--bidirectional', action='store_true', help='양방향 LSTM')
    parser.add_argument('--batch_size', type=int, default=32, help='배치 사이즈')
    parser.add_argument('--epochs', type=int, default=100, help='에폭 수')
    parser.add_argument('--lr', type=float, default=0.001, help='학습률')
    parser.add_argument('--patience', type=int, default=10, help='조기 종료 patience')
    parser.add_argument('--save_dir', type=str, default='src/ml/models', help='모델 저장 디렉토리')

    args = parser.parse_args()

    # 학습 실행
    model, history = train_model(
        ticker=args.ticker,
        model_type=args.model_type,
        sequence_length=args.sequence_length,
        threshold=args.threshold,
        hidden_size=args.hidden_size,
        num_layers=args.num_layers,
        dropout=args.dropout,
        bidirectional=args.bidirectional,
        batch_size=args.batch_size,
        epochs=args.epochs,
        learning_rate=args.lr,
        patience=args.patience,
        save_dir=args.save_dir
    )
