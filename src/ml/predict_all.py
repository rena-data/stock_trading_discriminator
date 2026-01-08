"""
전체 종목 예측 스크립트

models_final 디렉토리의 모델을 사용하여 전체 종목 예측 생성
"""

import os
import sys
import pandas as pd
from pathlib import Path

# 프로젝트 루트 경로 추가
sys.path.append(os.path.dirname(__file__))

from src.ml.predict import StockPredictor, predict_stock
from src.database.db_setup import get_session
from src.database.models import KRStock
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 종목 리스트
TICKERS = {
    '005930': '삼성전자',
    '000660': 'SK하이닉스',
    '042700': '한미반도체',
    '039030': '이오테크닉스',
    '000990': 'DB하이텍',
    '011070': 'LG이노텍',
    '403870': 'HPSP',
}

def main():
    """전체 종목 예측"""
    logger.info("=" * 80)
    logger.info("전체 종목 예측 시작")
    logger.info("=" * 80)

    results = []

    for ticker, name in TICKERS.items():
        logger.info(f"\n{name} ({ticker}) 예측 중...")

        model_path = f'src/ml/models_final/{ticker}_lstm_final.pth'

        # 모델 파일 확인
        if not Path(model_path).exists():
            logger.warning(f"모델 파일 없음: {model_path}")
            continue

        try:
            # 데이터 로드
            session = get_session(db_type='sqlite')
            stocks = session.query(KRStock).filter_by(ticker=ticker).order_by(KRStock.date).all()
            session.close()

            if not stocks:
                logger.warning(f"데이터 없음: {ticker}")
                continue

            # 데이터프레임 변환
            df = pd.DataFrame({
                'date': [s.date for s in stocks],
                'open': [s.open for s in stocks],
                'high': [s.high for s in stocks],
                'low': [s.low for s in stocks],
                'close': [s.close for s in stocks],
                'volume': [s.volume for s in stocks]
            })

            # 예측
            predictor = StockPredictor(model_path)
            result = predictor.predict_with_confidence(df)

            results.append({
                'ticker': ticker,
                'ticker_name': name,
                'latest_price': df['close'].iloc[-1],
                'latest_date': df['date'].iloc[-1],
                'signal': result['signal'],
                'signal_name': result['signal_name'],
                'probability': result['probability'],
                'confidence': result['confidence'],
                'recommendation': result['recommendation']
            })

            logger.info(f"  신호: {result['signal_name']} (확률: {result['probability']:.4f}, 신뢰도: {result['confidence']:.4f})")

        except Exception as e:
            logger.error(f"  예측 실패: {str(e)}")
            continue

    # 결과 저장
    df_results = pd.DataFrame(results)

    output_path = 'src/ml/predictions/latest_predictions.csv'
    os.makedirs('src/ml/predictions', exist_ok=True)
    df_results.to_csv(output_path, index=False, encoding='utf-8-sig')

    logger.info("\n" + "=" * 80)
    logger.info("전체 예측 완료")
    logger.info("=" * 80)
    logger.info(f"\n{df_results.to_string()}")
    logger.info(f"\n예측 결과 저장: {output_path}")

if __name__ == "__main__":
    main()
