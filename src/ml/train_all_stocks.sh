#!/bin/bash

# 전체 종목 학습 스크립트
# 개선된 설정으로 7개 종목 모두 학습

source venv/bin/activate

TICKERS=("000660" "042700" "039030" "000990" "011070" "403870")
TICKER_NAMES=("SK하이닉스" "한미반도체" "이오테크닉스" "DB하이텍" "LG이노텍" "HPSP")

echo "=========================================="
echo "전체 종목 학습 시작 (6개 종목)"
echo "=========================================="

for i in "${!TICKERS[@]}"; do
    ticker="${TICKERS[$i]}"
    name="${TICKER_NAMES[$i]}"

    echo ""
    echo "=========================================="
    echo "[$((i+2))/7] $name ($ticker) 학습 시작"
    echo "=========================================="

    python src/ml/train.py \
        --ticker "$ticker" \
        --sequence_length 60 \
        --threshold 0.01 \
        --hidden_size 128 \
        --num_layers 2 \
        --dropout 0.3 \
        --batch_size 32 \
        --epochs 150 \
        --lr 0.001 \
        --patience 20 \
        --save_dir src/ml/models_final

    if [ $? -eq 0 ]; then
        echo "✓ $name 학습 완료"
    else
        echo "✗ $name 학습 실패"
    fi
done

echo ""
echo "=========================================="
echo "전체 종목 학습 완료!"
echo "=========================================="
