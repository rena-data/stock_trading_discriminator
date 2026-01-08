"""
빠른 하이퍼파라미터 튜닝 (핵심 설정만)

성능 개선을 위한 전략적 설정 테스트:
1. 더 작은 threshold (더 많은 positive samples)
2. 다른 hidden_size
3. 다른 learning rate
"""

import os
import sys
import logging
from pathlib import Path

# 프로젝트 루트 경로 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.ml.train import train_model

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """빠른 튜닝 실행 (5가지 전략적 설정)"""

    ticker = '005930'

    # 테스트할 설정 (가장 유망한 조합만)
    configs = [
        {
            'name': 'Config 1: 낮은 threshold (더 많은 매수 신호)',
            'threshold': 0.01,  # 더 낮은 threshold로 positive samples 증가
            'hidden_size': 128,
            'num_layers': 2,
            'dropout': 0.3,
            'lr': 0.001,
            'sequence_length': 60,
        },
        {
            'name': 'Config 2: 더 큰 모델',
            'threshold': 0.015,
            'hidden_size': 256,  # 더 큰 hidden size
            'num_layers': 3,  # 더 깊은 네트워크
            'dropout': 0.3,
            'lr': 0.001,
            'sequence_length': 60,
        },
        {
            'name': 'Config 3: 낮은 learning rate',
            'threshold': 0.015,
            'hidden_size': 128,
            'num_layers': 2,
            'dropout': 0.2,  # 적은 dropout
            'lr': 0.0005,  # 더 낮은 learning rate
            'sequence_length': 60,
        },
        {
            'name': 'Config 4: 짧은 sequence',
            'threshold': 0.015,
            'hidden_size': 128,
            'num_layers': 2,
            'dropout': 0.3,
            'lr': 0.001,
            'sequence_length': 30,  # 짧은 시퀀스
        },
        {
            'name': 'Config 5: 긴 sequence',
            'threshold': 0.015,
            'hidden_size': 256,
            'num_layers': 2,
            'dropout': 0.4,  # 높은 dropout (과적합 방지)
            'lr': 0.001,
            'sequence_length': 90,  # 긴 시퀀스
        },
    ]

    results = []

    for idx, config in enumerate(configs):
        logger.info("\n" + "=" * 80)
        logger.info(f"테스트 {idx + 1}/{len(configs)}: {config['name']}")
        logger.info("=" * 80)

        try:
            save_dir = f"src/ml/models_quick_tune/config_{idx + 1}"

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
                lr=config['lr'],
                patience=15,
                save_dir=save_dir
            )

            # 최종 결과 추출
            best_val_f1 = max([h['val_f1'] for h in history])
            best_val_acc = max([h['val_acc'] for h in history])

            result = {
                'config_name': config['name'],
                'best_val_f1': best_val_f1,
                'best_val_acc': best_val_acc,
                'params': config
            }
            results.append(result)

            logger.info(f"\n✓ {config['name']} 완료")
            logger.info(f"  Best Val F1: {best_val_f1:.4f}")
            logger.info(f"  Best Val Acc: {best_val_acc:.4f}")

        except Exception as e:
            logger.error(f"❌ {config['name']} 실패: {str(e)}")
            continue

    # 최종 비교
    logger.info("\n" + "=" * 80)
    logger.info("전체 결과 비교")
    logger.info("=" * 80)

    # F1 score 기준 정렬
    results_sorted = sorted(results, key=lambda x: x['best_val_f1'], reverse=True)

    for rank, result in enumerate(results_sorted, 1):
        logger.info(f"\n{rank}위: {result['config_name']}")
        logger.info(f"  Val F1: {result['best_val_f1']:.4f}")
        logger.info(f"  Val Acc: {result['best_val_acc']:.4f}")
        logger.info(f"  설정: {result['params']}")

    logger.info("\n" + "=" * 80)
    logger.info("빠른 튜닝 완료!")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
