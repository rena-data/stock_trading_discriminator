"""
시장 상태 확인 유틸리티
"""

from datetime import datetime, time


def get_market_status():
    """
    현재 시각 기준 장 상태 확인

    Returns:
        dict: 장 상태 정보
            - is_open (bool): 장 개장 여부
            - status (str): 장 상태 ("정규장 진행 중", "장 마감", "장 시작 전")
            - message (str): 상세 메시지
            - next_open (str): 다음 개장 시간
    """
    now = datetime.now()
    current_time = now.time()
    weekday = now.weekday()  # 0=월요일, 6=일요일

    # 주말 체크
    if weekday >= 5:  # 토요일, 일요일
        return {
            "is_open": False,
            "status": "장 마감",
            "message": "주말에는 거래가 없습니다",
            "next_open": "다음 월요일 09:00 개장"
        }

    # 장 시간 (09:00 ~ 15:30)
    market_open = time(9, 0)
    market_close = time(15, 30)

    if current_time < market_open:
        return {
            "is_open": False,
            "status": "장 시작 전",
            "message": f"오늘 {market_open.strftime('%H:%M')} 개장 예정",
            "next_open": f"오늘 {market_open.strftime('%H:%M')}"
        }
    elif current_time > market_close:
        return {
            "is_open": False,
            "status": "장 마감",
            "message": "오늘 거래가 종료되었습니다",
            "next_open": "내일 09:00 개장"
        }
    else:
        # 마감까지 남은 시간
        close_datetime = datetime.combine(now.date(), market_close)
        time_left = close_datetime - now
        minutes_left = int(time_left.total_seconds() / 60)

        return {
            "is_open": True,
            "status": "정규장 진행 중",
            "message": f"마감까지 {minutes_left}분 남음",
            "next_open": ""
        }
