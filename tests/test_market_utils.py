"""시장 상태 및 마감 카운트다운 포맷팅 단위 테스트."""

from datetime import datetime

from frontend.utils.market_utils import format_remaining_time, get_market_status


def test_format_remaining_time_hours_and_minutes():
    assert format_remaining_time(229) == "3시간 49분 남음"
    assert format_remaining_time(120) == "2시간 남음"
    assert format_remaining_time(61) == "1시간 1분 남음"
    assert format_remaining_time(45) == "45분 남음"
    assert format_remaining_time(0) == "1분 미만 남음"
    assert format_remaining_time(-5) == "1분 미만 남음"


def test_get_market_status_during_regular_hours():
    # 월요일 11:41 -> 15:30까지 3시간 49분(229분) 남음
    dt = datetime(2026, 12, 28, 11, 41, 0)
    status = get_market_status(now=dt)
    assert status["is_open"] is True
    assert status["status"] == "정규장 진행 중"
    assert status["message"] == "마감까지 3시간 49분 남음"


def test_get_market_status_under_one_hour():
    # 월요일 14:55 -> 15:30까지 35분 남음
    dt = datetime(2026, 12, 28, 14, 55, 0)
    status = get_market_status(now=dt)
    assert status["is_open"] is True
    assert status["message"] == "마감까지 35분 남음"


def test_get_market_status_weekend():
    dt = datetime(2026, 12, 27, 11, 0, 0)  # 일요일
    status = get_market_status(now=dt)
    assert status["is_open"] is False
    assert status["status"] == "장 마감"
