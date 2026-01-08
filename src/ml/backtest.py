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
from src.ml.predict import StockPredictor
from src.utils.technical_indicators import add_all_technical_indicators

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 한글 폰트 설정
plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False


class Backtester:
    """백테스팅 시스템"""

    def __init__(self, predictor, initial_capital=10000000, transaction_cost=0.0015,
                 stop_loss=-0.05, take_profit=0.10, trailing_stop=0.20,
                 buy_threshold=0.5, sell_threshold=0.4):
        """
        Args:
            predictor: StockPredictor 인스턴스
            initial_capital: 초기 자본금 (기본: 1000만원)
            transaction_cost: 거래 비용 (기본: 0.15% - 증권사 수수료 + 세금)
            stop_loss: 손절 비율 (기본: -5%)
            take_profit: 익절 비율 (기본: +10%)
            trailing_stop: 트레일링 스톱 비율 (기본: -20% from peak)
            buy_threshold: 매수 확률 임계값 (기본: 0.5)
            sell_threshold: 매도 확률 임계값 (기본: 0.4, 히스테리시스)
        """
        self.predictor = predictor
        self.initial_capital = initial_capital
        self.transaction_cost = transaction_cost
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
        백테스팅 성과 지표 계산

        Args:
            df_results: 백테스팅 결과 DataFrame

        Returns:
            딕셔너리 형태의 성과 지표
        """
        if len(df_results) == 0:
            return None

        # 최종 포트폴리오 가치
        final_value = df_results['portfolio_value'].iloc[-1]

        # 총 수익률
        total_return = (final_value - self.initial_capital) / self.initial_capital * 100

        # 일별 수익률 계산
        df_results['daily_return'] = df_results['portfolio_value'].pct_change()

        # 샤프 비율 (연율화, 무위험 수익률 0% 가정)
        daily_returns = df_results['daily_return'].dropna()
        if len(daily_returns) > 0 and daily_returns.std() != 0:
            sharpe_ratio = np.sqrt(252) * (daily_returns.mean() / daily_returns.std())
        else:
            sharpe_ratio = 0

        # 최대 낙폭 (MDD) 계산
        cumulative_max = df_results['portfolio_value'].cummax()
        drawdown = (df_results['portfolio_value'] - cumulative_max) / cumulative_max * 100
        max_drawdown = drawdown.min()

        # 거래 통계
        trades_df = pd.DataFrame(self.trades)
        if len(trades_df) > 0:
            winning_trades = trades_df[trades_df['profit'] > 0]
            losing_trades = trades_df[trades_df['profit'] < 0]

            win_rate = len(winning_trades) / len(trades_df) * 100
            avg_profit = trades_df['profit'].mean()
            avg_win = winning_trades['profit'].mean() if len(winning_trades) > 0 else 0
            avg_loss = losing_trades['profit'].mean() if len(losing_trades) > 0 else 0
        else:
            win_rate = 0
            avg_profit = 0
            avg_win = 0
            avg_loss = 0

        return {
            'initial_capital': self.initial_capital,
            'final_value': final_value,
            'total_return': total_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'total_trades': len(self.trades),
            'win_rate': win_rate,
            'avg_profit': avg_profit,
            'avg_win': avg_win,
            'avg_loss': avg_loss
        }

    def run_backtest(self, df, ticker):
        """
        백테스팅 실행

        Args:
            df: 주가 데이터프레임 (date, open, high, low, close, volume)
            ticker: 종목 코드

        Returns:
            백테스팅 결과 DataFrame
        """
        logger.info(f"백테스팅 시작: {ticker}")
        logger.info(f"초기 자본금: {self.initial_capital:,}원")
        logger.info(f"거래 비용: {self.transaction_cost * 100:.2f}%")
        logger.info(f"데이터 기간: {df['date'].min()} ~ {df['date'].max()}")
        logger.info(f"데이터 개수: {len(df)}개\n")

        self.reset()

        # 시퀀스 길이만큼은 예측 불가능
        min_data_length = self.predictor.sequence_length + 60  # 기술적 지표 계산을 위한 여유

        results = []

        for i in range(min_data_length, len(df)):
            # 현재 시점까지의 데이터
            current_data = df.iloc[:i+1].copy()
            current_date = current_data['date'].iloc[-1]
            current_price = current_data['close'].iloc[-1]

            # 예측 수행
            try:
                prediction = self.predictor.predict_with_confidence(current_data)
                signal = prediction['signal']
                probability = prediction['probability']
            except Exception as e:
                logger.warning(f"예측 실패 ({current_date}): {e}")
                signal = 0
                probability = 0.5

            # === Phase 3: 리스크 관리 매매 로직 ===

            # 포지션이 있을 경우: 손절/익절/트레일링 스톱/히스테리시스 매도 신호 체크
            if self.current_position is not None:
                # 고점 업데이트 (트레일링 스톱용)
                if current_price > self.highest_price:
                    self.highest_price = current_price

                # 수익률 계산
                profit_rate_calc = (current_price - self.current_position['buy_price']) / self.current_position['buy_price']

                should_sell = False
                sell_reason = ""

                # 1. 손절 체크 (-5%)
                if profit_rate_calc <= self.stop_loss:
                    should_sell = True
                    sell_reason = "손절"

                # 2. 익절 체크 (+10%)
                elif profit_rate_calc >= self.take_profit:
                    should_sell = True
                    sell_reason = "익절"

                # 3. 트레일링 스톱 체크 (고점 대비 -20%)
                elif self.highest_price > 0 and current_price < self.highest_price * (1 - self.trailing_stop):
                    should_sell = True
                    sell_reason = "트레일링 스톱"

                # 4. 히스테리시스 매도 신호 (probability < 0.4)
                elif probability < self.sell_threshold:
                    should_sell = True
                    sell_reason = "매도 신호"

                # 매도 실행
                if should_sell:
                    revenue = self.holdings * current_price * (1 - self.transaction_cost)
                    self.cash += revenue

                    # 거래 기록
                    profit = revenue - self.current_position['cost']
                    profit_rate = (profit / self.current_position['cost']) * 100

                    self.trades.append({
                        'buy_date': self.current_position['buy_date'],
                        'sell_date': current_date,
                        'buy_price': self.current_position['buy_price'],
                        'sell_price': current_price,
                        'shares': self.holdings,
                        'cost': self.current_position['cost'],
                        'revenue': revenue,
                        'profit': profit,
                        'profit_rate': profit_rate,
                        'reason': sell_reason
                    })

                    logger.info(f"[매도-{sell_reason}] {current_date} | 가격: {current_price:,}원 | "
                               f"수량: {self.holdings}주 | 수익: {profit:,.0f}원 ({profit_rate:.2f}%)")

                    self.holdings = 0
                    self.current_position = None
                    self.highest_price = 0

            # 포지션이 없을 경우: 매수 신호 체크 (probability >= 0.5)
            elif self.current_position is None and probability >= self.buy_threshold:
                # 매수 신호 & 포지션 없음 → 매수
                shares_to_buy = int(self.cash / (current_price * (1 + self.transaction_cost)))
                if shares_to_buy > 0:
                    cost = shares_to_buy * current_price * (1 + self.transaction_cost)
                    self.cash -= cost
                    self.holdings = shares_to_buy
                    self.current_position = {
                        'buy_price': current_price,
                        'buy_date': current_date,
                        'shares': shares_to_buy,
                        'cost': cost
                    }
                    self.highest_price = current_price  # 고점 초기화
                    logger.info(f"[매수] {current_date} | 가격: {current_price:,}원 | 수량: {shares_to_buy}주 | "
                               f"비용: {cost:,.0f}원 | 확률: {probability:.3f}")

            # 포트폴리오 가치 계산
            if self.current_position is not None:
                portfolio_value = self.cash + self.holdings * current_price
            else:
                portfolio_value = self.cash

            self.portfolio_value.append(portfolio_value)

            results.append({
                'date': current_date,
                'price': current_price,
                'signal': signal,
                'probability': probability,
                'cash': self.cash,
                'holdings': self.holdings,
                'portfolio_value': portfolio_value
            })

        # 마지막 포지션 정리 (보유 중인 경우)
        if self.current_position is not None:
            last_price = df['close'].iloc[-1]
            last_date = df['date'].iloc[-1]
            revenue = self.holdings * last_price * (1 - self.transaction_cost)
            self.cash += revenue

            profit = revenue - self.current_position['cost']
            profit_rate = (profit / self.current_position['cost']) * 100

            self.trades.append({
                'buy_date': self.current_position['buy_date'],
                'sell_date': last_date,
                'buy_price': self.current_position['buy_price'],
                'sell_price': last_price,
                'shares': self.holdings,
                'cost': self.current_position['cost'],
                'revenue': revenue,
                'profit': profit,
                'profit_rate': profit_rate,
                'reason': '강제 매도'
            })

            logger.info(f"[강제 매도] {last_date} | 가격: {last_price:,}원 | 수익: {profit:,.0f}원 ({profit_rate:.2f}%)")

            self.holdings = 0
            self.current_position = None
            self.highest_price = 0

        df_results = pd.DataFrame(results)

        logger.info(f"\n백테스팅 완료")
        logger.info(f"총 거래 횟수: {len(self.trades)}회")

        return df_results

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
                   initial_capital=10000000, transaction_cost=0.0015,
                   db_type='sqlite', save_dir='src/ml/backtests'):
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
    backtester = Backtester(predictor, initial_capital, transaction_cost)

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
    logger.info(f"총 수익률: {metrics['total_return']:.2f}%")
    logger.info(f"샤프 비율: {metrics['sharpe_ratio']:.4f}")
    logger.info(f"최대 낙폭 (MDD): {metrics['max_drawdown']:.2f}%")
    logger.info(f"\n총 거래 횟수: {metrics['total_trades']}회")
    logger.info(f"승률: {metrics['win_rate']:.2f}%")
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
                       initial_capital=10000000, transaction_cost=0.0015,
                       db_type='sqlite', save_dir='src/ml/backtests'):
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
                save_dir=save_dir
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
    parser.add_argument('--cost', type=float, default=0.0015, help='거래 비용 (기본: 0.15%)')

    args = parser.parse_args()

    if args.ticker:
        # 단일 종목 백테스팅
        result = backtest_stock(
            ticker=args.ticker,
            model_path=args.model,
            initial_capital=args.capital,
            transaction_cost=args.cost
        )
    else:
        # 전체 종목 백테스팅
        df_summary = backtest_all_stocks(
            model_path=args.model,
            initial_capital=args.capital,
            transaction_cost=args.cost
        )
