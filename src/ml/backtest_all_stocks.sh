#!/bin/bash

# 전체 종목 백테스팅 스크립트
# models_final 디렉토리의 모델로 백테스팅 실행

source venv/bin/activate

TICKERS=("005930" "000660" "042700" "039030" "000990" "011070" "403870")
TICKER_NAMES=("삼성전자" "SK하이닉스" "한미반도체" "이오테크닉스" "DB하이텍" "LG이노텍" "HPSP")

echo "=========================================="
echo "전체 종목 백테스팅 시작 (7개 종목)"
echo "=========================================="

# 백테스트 결과 저장 디렉토리 생성
mkdir -p src/ml/backtests

for i in "${!TICKERS[@]}"; do
    ticker="${TICKERS[$i]}"
    name="${TICKER_NAMES[$i]}"

    echo ""
    echo "=========================================="
    echo "[$((i+1))/7] $name ($ticker) 백테스팅 시작"
    echo "=========================================="

    python src/ml/backtest.py \
        --ticker "$ticker" \
        --model "src/ml/models_final/${ticker}_lstm_final.pth" \
        --capital 10000000

    if [ $? -eq 0 ]; then
        echo "✓ $name 백테스팅 완료"
    else
        echo "✗ $name 백테스팅 실패"
    fi
done

echo ""
echo "=========================================="
echo "전체 종목 백테스팅 완료!"
echo "=========================================="
