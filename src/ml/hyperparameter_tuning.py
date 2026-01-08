"""
하이퍼파라미터 튜닝 스크립트

LSTM 모델의 최적 하이퍼파라미터를 찾기 위한 Grid Search
- 모델 아키텍처 튜닝 (hidden_size, num_layers, dropout)
- 학습 파라미터 튜닝 (learning_rate, batch_size)
- 데이터 파라미터 튜닝 (sequence_length, threshold)
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime
from itertools import product
import pandas as pd

# 프로젝트 루트 경로 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.ml.train import train_model

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HyperparameterTuner:
    """하이퍼파라미터 튜닝 클래스"""

    def __init__(self, ticker='005930', save_dir='src/ml/tuning_results'):
        """
        Args:
            ticker: 종목 코드
            save_dir: 결과 저장 디렉토리
        """
        self.ticker = ticker
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.results = []

    def define_search_space(self, strategy='focused'):
        """
        탐색 공간 정의

        Args:
            strategy: 'focused' (빠른 탐색) 또는 'extensive' (넓은 탐색)

        Returns:
            하이퍼파라미터 조합 리스트
        """
        if strategy == 'focused':
            # 주요 파라미터만 집중 탐색 (약 18개 조합)
            param_grid = {
                'hidden_size': [128, 256],
                'num_layers': [2, 3],
                'dropout': [0.2, 0.3],
                'lr': [0.0005, 0.001],
                'sequence_length': [60],  # 고정
                'threshold': [0.02],  # 고정
                'batch_size': [32],  # 고정
            }
        elif strategy == 'extensive':
            # 광범위한 탐색 (약 324개 조합 - 시간 많이 소요)
            param_grid = {
                'hidden_size': [64, 128, 256],
                'num_layers': [1, 2, 3],
                'dropout': [0.2, 0.3, 0.4],
                'lr': [0.0005, 0.001, 0.002],
                'sequence_length': [30, 60, 90],
                'threshold': [0.01, 0.02, 0.03],
                'batch_size': [16, 32, 64],
            }
        else:
            raise ValueError(f"Invalid strategy: {strategy}")

        # 모든 조합 생성
        keys = list(param_grid.keys())
        values = list(param_grid.values())
        combinations = [dict(zip(keys, v)) for v in product(*values)]

        logger.info(f"탐색 전략: {strategy}")
        logger.info(f"총 조합 수: {len(combinations)}")

        return combinations

    def run_single_trial(self, trial_idx, params):
        """
        단일 trial 실행

        Args:
            trial_idx: trial 번호
            params: 하이퍼파라미터 딕셔너리

        Returns:
            결과 딕셔너리
        """
        logger.info("\n" + "=" * 80)
        logger.info(f"Trial {trial_idx + 1}")
        logger.info("=" * 80)
        logger.info(f"하이퍼파라미터: {json.dumps(params, indent=2)}")
        logger.info("=" * 80)

        try:
            # 모델 학습
            model, history = train_model(
                ticker=self.ticker,
                model_type='lstm',
                sequence_length=params['sequence_length'],
                threshold=params['threshold'],
                hidden_size=params['hidden_size'],
                num_layers=params['num_layers'],
                dropout=params['dropout'],
                bidirectional=False,
                batch_size=params['batch_size'],
                epochs=100,
                lr=params['lr'],
                patience=15,  # 조금 더 여유있게
                save_dir=f"{self.save_dir}/trial_{trial_idx}"
            )

            # 최종 결과 추출
            best_val_f1 = max([h['val_f1'] for h in history])
            best_val_acc = max([h['val_acc'] for h in history])
            best_epoch = [h['val_f1'] for h in history].index(best_val_f1) + 1

            result = {
                'trial': trial_idx + 1,
                'params': params,
                'best_val_f1': best_val_f1,
                'best_val_acc': best_val_acc,
                'best_epoch': best_epoch,
                'final_train_loss': history[-1]['train_loss'],
                'final_val_loss': history[-1]['val_loss'],
                'status': 'success'
            }

            logger.info(f"\n✓ Trial {trial_idx + 1} 완료")
            logger.info(f"  Best Val F1: {best_val_f1:.4f}")
            logger.info(f"  Best Val Acc: {best_val_acc:.4f}")
            logger.info(f"  Best Epoch: {best_epoch}")

        except Exception as e:
            logger.error(f"❌ Trial {trial_idx + 1} 실패: {str(e)}")
            result = {
                'trial': trial_idx + 1,
                'params': params,
                'best_val_f1': 0.0,
                'best_val_acc': 0.0,
                'best_epoch': 0,
                'final_train_loss': None,
                'final_val_loss': None,
                'status': 'failed',
                'error': str(e)
            }

        return result

    def run_tuning(self, strategy='focused', top_k=5):
        """
        하이퍼파라미터 튜닝 실행

        Args:
            strategy: 탐색 전략
            top_k: 상위 몇 개 결과를 출력할지

        Returns:
            결과 DataFrame
        """
        logger.info("\n" + "=" * 80)
        logger.info(f"하이퍼파라미터 튜닝 시작 - {self.ticker}")
        logger.info(f"탐색 전략: {strategy}")
        logger.info("=" * 80)

        # 탐색 공간 정의
        param_combinations = self.define_search_space(strategy)

        # 각 조합에 대해 trial 실행
        for idx, params in enumerate(param_combinations):
            result = self.run_single_trial(idx, params)
            self.results.append(result)

            # 중간 결과 저장
            self.save_results()

        # 최종 결과 분석
        self.analyze_results(top_k)

        return pd.DataFrame(self.results)

    def save_results(self):
        """결과를 파일로 저장"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_path = self.save_dir / f'tuning_results_{timestamp}.json'

        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        logger.info(f"결과 저장: {results_path}")

    def analyze_results(self, top_k=5):
        """결과 분석 및 출력"""
        if not self.results:
            logger.warning("분석할 결과가 없습니다")
            return

        # DataFrame 변환
        df = pd.DataFrame(self.results)

        # 성공한 trial만 필터링
        df_success = df[df['status'] == 'success']

        if len(df_success) == 0:
            logger.error("성공한 trial이 없습니다")
            return

        # F1 score 기준 정렬
        df_sorted = df_success.sort_values('best_val_f1', ascending=False)

        logger.info("\n" + "=" * 80)
        logger.info("튜닝 결과 분석")
        logger.info("=" * 80)
        logger.info(f"총 trial 수: {len(self.results)}")
        logger.info(f"성공: {len(df_success)}, 실패: {len(df) - len(df_success)}")
        logger.info("\n" + "=" * 80)
        logger.info(f"상위 {top_k}개 결과 (F1 score 기준)")
        logger.info("=" * 80)

        for idx, row in df_sorted.head(top_k).iterrows():
            logger.info(f"\n랭크 {list(df_sorted.index).index(idx) + 1}:")
            logger.info(f"  Trial: {row['trial']}")
            logger.info(f"  Best Val F1: {row['best_val_f1']:.4f}")
            logger.info(f"  Best Val Acc: {row['best_val_acc']:.4f}")
            logger.info(f"  Best Epoch: {row['best_epoch']}")
            logger.info(f"  하이퍼파라미터:")
            for key, value in row['params'].items():
                logger.info(f"    {key}: {value}")

        # 최적 파라미터 저장
        best_params = df_sorted.iloc[0]['params']
        best_params_path = self.save_dir / 'best_hyperparameters.json'

        with open(best_params_path, 'w', encoding='utf-8') as f:
            json.dump(best_params, f, indent=2, ensure_ascii=False)

        logger.info(f"\n최적 하이퍼파라미터 저장: {best_params_path}")

        # 결과 CSV 저장
        csv_path = self.save_dir / 'tuning_results_summary.csv'
        df_sorted.to_csv(csv_path, index=False, encoding='utf-8-sig')
        logger.info(f"결과 CSV 저장: {csv_path}")


def main():
    """메인 함수"""
    import argparse

    parser = argparse.ArgumentParser(description='하이퍼파라미터 튜닝')
    parser.add_argument('--ticker', type=str, default='005930', help='종목 코드')
    parser.add_argument('--strategy', type=str, default='focused',
                       choices=['focused', 'extensive'], help='탐색 전략')
    parser.add_argument('--save_dir', type=str, default='src/ml/tuning_results',
                       help='결과 저장 디렉토리')

    args = parser.parse_args()

    # 튜닝 실행
    tuner = HyperparameterTuner(ticker=args.ticker, save_dir=args.save_dir)
    results_df = tuner.run_tuning(strategy=args.strategy)

    logger.info("\n" + "=" * 80)
    logger.info("하이퍼파라미터 튜닝 완료!")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
