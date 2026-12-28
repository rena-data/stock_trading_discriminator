"""
시장 상태 확인 유틸리티
"""

from datetime import datetime, time


def format_remaining_time(minutes_left: int) -> str:
    """남은 분(minutes)을 한국어 'N시간 M분 남음' 형식으로 포맷팅."""
    total_minutes = max(0, int(minutes_left))
    if total_minutes == 0:
        return "1분 미만 남음"
    hours, mins = divmod(total_minutes, 60)
    if hours > 0 and mins > 0:
        return f"{hours}시간 {mins}분 남음"
    if hours > 0:
        return f"{hours}시간 남음"
    return f"{mins}분 남음"


def get_market_status(now: datetime | None = None) -> dict:
    """
    현재 시각 기준 장 상태 확인

    Args:
        now: 기준 시각 (테스트 주입용, 기본값은 현재 시각)

    Returns:
        dict: 장 상태 정보
            - is_open (bool): 장 개장 여부
            - status (str): 장 상태 ("정규장 진행 중", "장 마감", "장 시작 전")
            - message (str): 상세 메시지
            - next_open (str): 다음 개장 시간
    """
    now = now or datetime.now()
    current_time = now.time()
    weekday = now.weekday()  # 0=월요일, 6=일요일

    # 주말 체크
    if weekday >= 5:  # 토요일, 일요일
        return {
            "is_open": False,
            "status": "장 마감",
            "message": "주말에는 거래가 없습니다",
            "next_open": "다음 월요일 09:00 개장",
        }

    # 장 시간 (09:00 ~ 15:30)
    market_open = time(9, 0)
    market_close = time(15, 30)

    if current_time < market_open:
        return {
            "is_open": False,
            "status": "장 시작 전",
            "message": f"오늘 {market_open.strftime('%H:%M')} 개장 예정",
            "next_open": f"오늘 {market_open.strftime('%H:%M')}",
        }
    elif current_time > market_close:
        return {
            "is_open": False,
            "status": "장 마감",
            "message": "오늘 거래가 종료되었습니다",
            "next_open": "내일 09:00 개장",
        }
    else:
        # 마감까지 남은 시간
        close_datetime = datetime.combine(now.date(), market_close)
        time_left = close_datetime - now
        minutes_left = int(time_left.total_seconds() // 60)

        return {
            "is_open": True,
            "status": "정규장 진행 중",
            "message": f"마감까지 {format_remaining_time(minutes_left)}",
            "next_open": "",
        }
