"""
비교 테이블 컴포넌트
매수 신호 종목 비교 테이블
"""

import streamlit as st
import pandas as pd


def render_comparison_table(df: pd.DataFrame):
    """
    매수 신호 종목 비교 테이블 렌더링

    Args:
        df: 전체 신호 데이터프레임
    """
    st.markdown("### 📊 매수 신호 종목 비교")

    # 매수 신호가 있는 종목만 필터링
    df_buy_comp = df[df['signal'] == 'BUY'].sort_values('confidence', ascending=False)

    if len(df_buy_comp) > 0:
        comparison_data = []
        for idx, row in df_buy_comp.iterrows():
            comparison_data.append({
                "종목": row['name'],
                "업종": row['sector'],
                "신호": "🟢 매수",
                "신뢰도": f"{row['confidence']*100:.0f}%",
                "예상수익률": f"+{row['expected_return_max']:.1f}%",
                "리스크": f"{row['risk_score']}/10",
                "거래량": f"{row['volume_ratio']:.1f}x",
                "추천": "🔥" if row['confidence'] > 0.9 else ("⭐" if row['confidence'] > 0.85 else "")
            })

        if comparison_data:
            df_comp = pd.DataFrame(comparison_data)
            st.dataframe(df_comp, use_container_width=True, hide_index=True)
        else:
            st.info("현재 매수 추천 종목이 없습니다.")
    else:
        st.info("현재 매수 추천 종목이 없습니다.")

    st.markdown("<br>", unsafe_allow_html=True)
