#!/usr/bin/env python3
"""
백테스팅 결과 집계 스크립트

개별 종목의 백테스팅 결과를 읽어서 backtest_summary.csv 생성
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.evaluation import compute_performance_metrics

# 종목 정보
TICKERS = {
    '005930': '삼성전자',
    '000660': 'SK하이닉스',
    '042700': '한미반도체',
    '039030': '이오테크닉스',
    '000990': 'DB하이텍',
    '011070': 'LG이노텍',
    '403870': 'HPSP'
}

def aggregate_backtest_results():
    """개별 백테스팅 결과를 집계하여 요약 파일 생성"""

    backtest_dir = Path("src/ml/backtests")
    results = []

    print("=" * 80)
    print("백테스팅 결과 집계 시작")
    print("=" * 80)

    for ticker, name in TICKERS.items():
        trades_file = backtest_dir / f"{ticker}_trades.csv"

        if not trades_file.exists():
            print(f"⚠️  {name}({ticker}): 거래 내역 파일 없음")
            continue

        # 거래 내역 로드
        trades_df = pd.read_csv(trades_file)

        if len(trades_df) == 0:
            print(f"⚠️  {name}({ticker}): 거래 없음")
            continue

        # 통계 계산
        initial_capital = 10_000_000  # 초기 자본금

        # 마지막 거래의 최종 자산 계산
        # 마지막 거래의 cost는 마지막 매수 비용, revenue는 매도 수익
        final_trade = trades_df.iloc[-1]

        # 전체 수익 계산 (모든 거래의 profit 합산)
        total_profit = trades_df['profit'].sum()
        final_value = initial_capital + total_profit

        total_return = (final_value / initial_capital - 1) * 100

        # 거래 통계
        total_trades = len(trades_df)

        # 승/패 계산
        winning_trades = trades_df[trades_df['profit'] > 0]
        losing_trades = trades_df[trades_df['profit'] < 0]

        win_count = len(winning_trades)
        loss_count = len(losing_trades)
        win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0

        # 평균 수익/손실
        avg_profit = trades_df['profit'].mean()
        avg_win = winning_trades['profit'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['profit'].mean() if len(losing_trades) > 0 else 0

        # 개별 백테스팅 결과 파일이 존재하면 실제 샤프 비율, MDD, 벤치마크 대비 성과 계산
        results_file = backtest_dir / f"{ticker}_backtest_results.csv"
        if results_file.exists():
            results_df = pd.read_csv(results_file)
            benchmark_prices = results_df['price'] if 'price' in results_df.columns else None
            eval_metrics = compute_performance_metrics(
                equity_curve=results_df['portfolio_value'],
                benchmark_prices=benchmark_prices,
                trades=trades_df.to_dict(orient='records'),
                initial_capital=initial_capital,
            )
            max_drawdown = eval_metrics['max_drawdown_pct']
            sharpe_ratio = eval_metrics['sharpe_ratio']
            cagr_pct = eval_metrics['cagr_pct']
            profit_factor = eval_metrics['profit_factor']
            benchmark_return = eval_metrics.get('benchmark_total_return_pct')
            excess_return = eval_metrics.get('excess_return_pct')
        else:
            max_drawdown = None
            sharpe_ratio = None
            cagr_pct = None
            gross_profit = winning_trades['profit'].sum() if len(winning_trades) > 0 else 0.0
            gross_loss = abs(losing_trades['profit'].sum()) if len(losing_trades) > 0 else 0.0
            profit_factor = (
                gross_profit / gross_loss
                if gross_loss > 0
                else (float('inf') if gross_profit > 0 else 0.0)
            )
            benchmark_return = None
            excess_return = None

        results.append({
            'initial_capital': initial_capital,
            'final_value': final_value,
            'total_return': total_return,
            'cagr_pct': cagr_pct,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'total_trades': total_trades,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_profit': avg_profit,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'benchmark_total_return_pct': benchmark_return,
            'excess_return_pct': excess_return,
            'ticker': ticker,
            'ticker_name': name
        })

        print(f"✓ {name}({ticker}): {total_trades}회 거래, 수익률 {total_return:.2f}%, 승률 {win_rate:.1f}%")

    # DataFrame 생성 및 저장
    summary_df = pd.DataFrame(results)
    output_file = backtest_dir / "backtest_summary.csv"
    summary_df.to_csv(output_file, index=False, encoding='utf-8-sig')

    print()
    print("=" * 80)
    print(f"요약 파일 생성 완료: {output_file}")
    print("=" * 80)
    print()
    print("Phase 3 백테스팅 요약:")
    print("-" * 80)
    print(f"평균 수익률: {summary_df['total_return'].mean():.2f}%")
    print(f"평균 거래 횟수: {summary_df['total_trades'].mean():.1f}회")
    print(f"평균 승률: {summary_df['win_rate'].mean():.1f}%")
    print("-" * 80)

if __name__ == "__main__":
    aggregate_backtest_results()
