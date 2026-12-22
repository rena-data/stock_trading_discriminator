"""
주식 매매 전략 백테스팅 시스템

학습된 LSTM 모델의 매매 신호를 기반으로 과거 데이터에서 백테스팅 수행
- 수익률 계산
- 샤프 비율 (Sharpe Ratio)
- 최대 낙폭 (Maximum Drawdown, MDD)
- 거래 비용 고려
"""

import os
import sys
import numpy as np
import pandas as pd
import torch
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import datetime
import logging

# 프로젝트 루트 경로 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.database.db_setup import get_session
from src.database.models import KRStock
from src.evaluation import (
    BacktestConfig,
    compute_performance_metrics,
    run_realistic_backtest,
)
from src.ml.predict import StockPredictor

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 한글 폰트 설정
plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False


class Backtester:
    """백테스팅 시스템"""

    def __init__(self, predictor, initial_capital=10000000, transaction_cost=None,
                 stop_loss=-0.05, take_profit=0.10, trailing_stop=0.20,
                 buy_threshold=0.5, sell_threshold=0.4,
                 commission_rate=0.00015, sell_tax_rate=0.0018,
                 slippage_rate=0.0005):
        """
        Args:
            predictor: StockPredictor 인스턴스
            initial_capital: 초기 자본금 (기본: 1000만원)
            transaction_cost: 하위 호환용 단일 거래 비용 (지정 시 commission_rate로 적용)
            stop_loss: 손절 비율 (기본: -5%)
            take_profit: 익절 비율 (기본: +10%)
            trailing_stop: 트레일링 스톱 비율 (기본: -20% from peak)
            buy_threshold: 매수 확률 임계값 (기본: 0.5)
            sell_threshold: 매도 확률 임계값 (기본: 0.4, 히스테리시스)
            commission_rate: 매매 수수료율 (기본: 0.015%)
            sell_tax_rate: 매도 증권거래세율 (기본: 0.18%)
            slippage_rate: 체결 슬리피지율 (기본: 0.05%)
        """
        self.predictor = predictor
        self.initial_capital = initial_capital
        if transaction_cost is not None:
            self.commission_rate = transaction_cost
            self.sell_tax_rate = 0.0
            self.transaction_cost = transaction_cost
        else:
            self.commission_rate = commission_rate
            self.sell_tax_rate = sell_tax_rate
            self.transaction_cost = commission_rate + sell_tax_rate
        self.slippage_rate = slippage_rate
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.trailing_stop = trailing_stop
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold
        self.reset()

    def reset(self):
        """백테스트 상태 초기화"""
        self.cash = self.initial_capital
        self.holdings = 0  # 보유 주식 수
        self.portfolio_value = []
        self.trades = []  # 거래 기록
        self.current_position = None  # 현재 포지션 (buy_price, buy_date, shares)
        self.highest_price = 0  # 트레일링 스톱을 위한 고점 추적

    def calculate_metrics(self, df_results):
        """
        백테스팅 성과 지표 계산 (Buy & Hold 벤치마크 비교 포함)

        Args:
            df_results: 백테스팅 결과 DataFrame

        Returns:
            딕셔너리 형태의 성과 지표
        """
        if len(df_results) == 0:
            return None

        benchmark_prices = df_results['price'] if 'price' in df_results.columns else None
        eval_metrics = compute_performance_metrics(
            equity_curve=df_results['portfolio_value'],
            benchmark_prices=benchmark_prices,
            trades=self.trades,
            initial_capital=self.initial_capital,
        )

        # 기존 키 호환 유지 + Phase 2 확장 지표 병합
        metrics = {
            'initial_capital': eval_metrics['initial_capital'],
            'final_value': eval_metrics['final_value'],
            'total_return': eval_metrics['total_return_pct'],
            'cagr_pct': eval_metrics['cagr_pct'],
            'sharpe_ratio': eval_metrics['sharpe_ratio'],
            'max_drawdown': eval_metrics['max_drawdown_pct'],
            'total_trades': eval_metrics['total_trades'],
            'win_rate': eval_metrics['win_rate_pct'],
            'profit_factor': eval_metrics['profit_factor'],
            'avg_profit': eval_metrics['avg_trade_profit'],
            'avg_win': eval_metrics['avg_win'],
            'avg_loss': eval_metrics['avg_loss'],
            'total_transaction_costs': eval_metrics['total_transaction_costs'],
        }
        for key in (
            'benchmark_total_return_pct',
            'benchmark_cagr_pct',
            'benchmark_sharpe_ratio',
            'benchmark_max_drawdown_pct',
            'excess_return_pct',
            'mdd_delta_pct',
        ):
            if key in eval_metrics:
                metrics[key] = eval_metrics[key]

        return metrics

    def run_backtest(self, df, ticker):
        """
        백테스팅 실행 (수수료, 증권거래세, 슬리피지 및 리스크 관리 규칙 반영)

        Args:
            df: 주가 데이터프레임 (date, open, high, low, close, volume)
            ticker: 종목 코드

        Returns:
            백테스팅 결과 DataFrame
        """
        logger.info(f"백테스팅 시작: {ticker}")
        logger.info(f"초기 자본금: {self.initial_capital:,}원")
        logger.info(
            f"거래 비용: 수수료 {self.commission_rate * 100:.3f}% | "
            f"매도세 {self.sell_tax_rate * 100:.2f}% | "
            f"슬리피지 {self.slippage_rate * 100:.2f}%"
        )
        logger.info(f"데이터 기간: {df['date'].min()} ~ {df['date'].max()}")
        logger.info(f"데이터 개수: {len(df)}개\n")

        self.reset()

        # 시퀀스 길이만큼은 예측 불가능
        min_data_length = self.predictor.sequence_length + 60  # 기술적 지표 계산을 위한 여유
        if len(df) <= min_data_length:
            return pd.DataFrame()

        eval_slice = df.iloc[min_data_length:].reset_index(drop=True)
        probabilities = []

        for i in range(min_data_length, len(df)):
            current_data = df.iloc[:i + 1].copy()
            current_date = current_data['date'].iloc[-1]
            try:
                prediction = self.predictor.predict_with_confidence(current_data)
                probability = float(prediction['probability'])
            except Exception as e:
                logger.warning(f"예측 실패 ({current_date}): {e}")
                probability = 0.5
            probabilities.append(probability)

        config = BacktestConfig(
            initial_capital=float(self.initial_capital),
            commission_rate=float(self.commission_rate),
            sell_tax_rate=float(self.sell_tax_rate),
            slippage_rate=float(self.slippage_rate),
            stop_loss=self.stop_loss,
            take_profit=self.take_profit,
            trailing_stop=self.trailing_stop,
            buy_threshold=float(self.buy_threshold),
            sell_threshold=float(self.sell_threshold),
        )
        bt_result = run_realistic_backtest(
            prices=eval_slice,
            probabilities=probabilities,
            config=config,
        )

        self.trades = bt_result.trades
        self.portfolio_value = bt_result.equity_curve['portfolio_value'].tolist()
        self.cash = float(bt_result.equity_curve['cash'].iloc[-1])
        self.holdings = float(bt_result.equity_curve['holdings'].iloc[-1])

        logger.info("\n백테스팅 완료")
        logger.info(f"총 거래 횟수: {len(self.trades)}회")

        return bt_result.equity_curve

    def plot_results(self, df_results, ticker, save_path=None):
        """
        백테스팅 결과 시각화

        Args:
            df_results: 백테스팅 결과 DataFrame
            ticker: 종목 코드
            save_path: 저장 경로 (None이면 저장 안 함)
        """
        fig, axes = plt.subplots(3, 1, figsize=(14, 10))

        # 1. 포트폴리오 가치 추이
        axes[0].plot(df_results['date'], df_results['portfolio_value'], label='포트폴리오 가치', linewidth=2)
        axes[0].axhline(y=self.initial_capital, color='r', linestyle='--', label='초기 자본금')
        axes[0].set_title(f'{ticker} 백테스팅 결과 - 포트폴리오 가치 추이')
        axes[0].set_ylabel('포트폴리오 가치 (원)')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        # 2. 주가 및 매매 신호
        axes[1].plot(df_results['date'], df_results['price'], label='주가', linewidth=1.5, alpha=0.7)

        # 매수/매도 시점 표시
        buy_signals = df_results[df_results['signal'] == 1]
        sell_signals = df_results[df_results['signal'] == 0]
        axes[1].scatter(buy_signals['date'], buy_signals['price'], color='green', marker='^',
                       s=100, alpha=0.6, label='매수 신호')
        axes[1].scatter(sell_signals['date'], sell_signals['price'], color='red', marker='v',
                       s=100, alpha=0.6, label='매도 신호')

        axes[1].set_title('주가 및 매매 신호')
        axes[1].set_ylabel('주가 (원)')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        # 3. 거래별 수익률
        if len(self.trades) > 0:
            trades_df = pd.DataFrame(self.trades)
            colors = ['green' if p > 0 else 'red' for p in trades_df['profit_rate']]
            axes[2].bar(range(len(trades_df)), trades_df['profit_rate'], color=colors, alpha=0.7)
            axes[2].axhline(y=0, color='black', linestyle='-', linewidth=0.8)
            axes[2].set_title('거래별 수익률')
            axes[2].set_xlabel('거래 번호')
            axes[2].set_ylabel('수익률 (%)')
            axes[2].grid(True, alpha=0.3, axis='y')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"차트 저장: {save_path}")

        plt.close()


def backtest_stock(ticker, model_path='src/ml/models_v2/005930_lstm_final.pth',
                   initial_capital=10000000, transaction_cost=None,
                   db_type='sqlite', save_dir='src/ml/backtests',
                   commission_rate=0.00015, sell_tax_rate=0.0018,
                   slippage_rate=0.0005):
    """
    특정 종목 백테스팅

    Args:
        ticker: 종목 코드
        model_path: 모델 경로
        initial_capital: 초기 자본금
        transaction_cost: 거래 비용
        db_type: 데이터베이스 타입
        save_dir: 결과 저장 디렉토리

    Returns:
        백테스팅 결과 딕셔너리
    """
    logger.info(f"=" * 80)
    logger.info(f"백테스팅: {ticker}")
    logger.info(f"=" * 80)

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

    # 종목명 조회
    ticker_name = stocks[0].ticker_name

    session.close()

    # 예측기 생성
    predictor = StockPredictor(model_path)

    # 백테스터 생성
    backtester = Backtester(
        predictor,
        initial_capital=initial_capital,
        transaction_cost=transaction_cost,
        commission_rate=commission_rate,
        sell_tax_rate=sell_tax_rate,
        slippage_rate=slippage_rate,
    )

    # 백테스팅 실행
    df_results = backtester.run_backtest(df, ticker)

    # 성과 지표 계산
    metrics = backtester.calculate_metrics(df_results)

    # 결과 출력
    logger.info(f"\n" + "=" * 80)
    logger.info(f"백테스팅 성과 지표")
    logger.info(f"=" * 80)
    logger.info(f"초기 자본금: {metrics['initial_capital']:,.0f}원")
    logger.info(f"최종 자산: {metrics['final_value']:,.0f}원")
    logger.info(f"총 수익률: {metrics['total_return']:.2f}% (CAGR: {metrics['cagr_pct']:.2f}%)")
    logger.info(f"샤프 비율: {metrics['sharpe_ratio']:.4f}")
    logger.info(f"최대 낙폭 (MDD): {metrics['max_drawdown']:.2f}%")
    if 'benchmark_total_return_pct' in metrics:
        logger.info(
            f"Buy & Hold 벤치마크: 수익률 {metrics['benchmark_total_return_pct']:.2f}% "
            f"(초과수익 {metrics['excess_return_pct']:+.2f}%p) | "
            f"MDD {metrics['benchmark_max_drawdown_pct']:.2f}% "
            f"(MDD 차이 {metrics['mdd_delta_pct']:+.2f}%p)"
        )
    logger.info(f"\n총 거래 횟수: {metrics['total_trades']}회")
    logger.info(f"승률: {metrics['win_rate']:.2f}% | Profit Factor: {metrics['profit_factor']:.2f}")
    logger.info(f"평균 거래 수익: {metrics['avg_profit']:,.0f}원")
    logger.info(f"평균 수익 거래: {metrics['avg_win']:,.0f}원")
    logger.info(f"평균 손실 거래: {metrics['avg_loss']:,.0f}원")
    logger.info(f"=" * 80)

    # 결과 저장
    os.makedirs(save_dir, exist_ok=True)

    # 차트 저장
    chart_path = os.path.join(save_dir, f'{ticker}_backtest_chart.png')
    backtester.plot_results(df_results, f"{ticker} ({ticker_name})", save_path=chart_path)

    # 거래 내역 저장
    if len(backtester.trades) > 0:
        trades_df = pd.DataFrame(backtester.trades)
        trades_path = os.path.join(save_dir, f'{ticker}_trades.csv')
        trades_df.to_csv(trades_path, index=False, encoding='utf-8-sig')
        logger.info(f"거래 내역 저장: {trades_path}")

    # 백테스팅 결과 저장
    results_path = os.path.join(save_dir, f'{ticker}_backtest_results.csv')
    df_results.to_csv(results_path, index=False, encoding='utf-8-sig')
    logger.info(f"백테스팅 결과 저장: {results_path}")

    return {
        'ticker': ticker,
        'ticker_name': ticker_name,
        'metrics': metrics,
        'results': df_results,
        'trades': backtester.trades
    }


def backtest_all_stocks(model_path='src/ml/models_v2/005930_lstm_final.pth',
                       initial_capital=10000000, transaction_cost=None,
                       db_type='sqlite', save_dir='src/ml/backtests',
                       commission_rate=0.00015, sell_tax_rate=0.0018,
                       slippage_rate=0.0005):
    """
    전체 종목 백테스팅

    Args:
        model_path: 모델 경로
        initial_capital: 초기 자본금
        transaction_cost: 거래 비용
        db_type: 데이터베이스 타입
        save_dir: 결과 저장 디렉토리

    Returns:
        전체 백테스팅 결과 DataFrame
    """
    logger.info("=" * 80)
    logger.info("전체 종목 백테스팅")
    logger.info("=" * 80)

    # 데이터베이스에서 종목 목록 조회
    session = get_session(db_type=db_type)
    tickers = session.query(KRStock.ticker).distinct().all()
    session.close()

    all_metrics = []

    for (ticker,) in tickers:
        try:
            result = backtest_stock(
                ticker=ticker,
                model_path=model_path,
                initial_capital=initial_capital,
                transaction_cost=transaction_cost,
                db_type=db_type,
                save_dir=save_dir,
                commission_rate=commission_rate,
                sell_tax_rate=sell_tax_rate,
                slippage_rate=slippage_rate,
            )

            metrics = result['metrics']
            metrics['ticker'] = ticker
            metrics['ticker_name'] = result['ticker_name']
            all_metrics.append(metrics)

        except Exception as e:
            logger.error(f"백테스팅 실패 ({ticker}): {e}")

    # 전체 결과 요약
    df_summary = pd.DataFrame(all_metrics)

    if len(df_summary) > 0:
        logger.info(f"\n" + "=" * 80)
        logger.info(f"전체 종목 백테스팅 요약")
        logger.info(f"=" * 80)
        logger.info(f"\n{df_summary.to_string()}")

        # 요약 저장
        summary_path = os.path.join(save_dir, 'backtest_summary.csv')
        df_summary.to_csv(summary_path, index=False, encoding='utf-8-sig')
        logger.info(f"\n백테스팅 요약 저장: {summary_path}")

    return df_summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='주식 매매 전략 백테스팅')
    parser.add_argument('--ticker', type=str, help='종목 코드 (지정하지 않으면 전체 종목)')
    parser.add_argument('--model', type=str, default='src/ml/models_v2/005930_lstm_final.pth', help='모델 경로')
    parser.add_argument('--capital', type=int, default=10000000, help='초기 자본금 (기본: 1000만원)')
    parser.add_argument('--cost', type=float, default=None, help='단일 거래 비용 (미지정 시 수수료 0.015% + 매도세 0.18% 적용)')
    parser.add_argument('--slippage', type=float, default=0.0005, help='체결 슬리피지율 (기본: 0.05%)')

    args = parser.parse_args()

    if args.ticker:
        # 단일 종목 백테스팅
        result = backtest_stock(
            ticker=args.ticker,
            model_path=args.model,
            initial_capital=args.capital,
            transaction_cost=args.cost,
            slippage_rate=args.slippage,
        )
    else:
        # 전체 종목 백테스팅
        df_summary = backtest_all_stocks(
            model_path=args.model,
            initial_capital=args.capital,
            transaction_cost=args.cost,
            slippage_rate=args.slippage,
        )
