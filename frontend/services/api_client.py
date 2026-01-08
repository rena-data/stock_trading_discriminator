"""
FastAPI 백엔드 클라이언트
"""

import requests
import os
from typing import Dict, List, Optional


# API 베이스 URL (환경 변수 또는 기본값)
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


class APIClient:
    """FastAPI 백엔드와 통신하는 클라이언트"""

    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url

    def _make_request(self, endpoint: str, method: str = "GET", **kwargs) -> Optional[Dict]:
        """
        API 요청 헬퍼 함수

        Args:
            endpoint: API 엔드포인트 경로
            method: HTTP 메서드 (GET, POST 등)
            **kwargs: requests에 전달될 추가 인자

        Returns:
            API 응답 (JSON 파싱된 딕셔너리)
        """
        url = f"{self.base_url}{endpoint}"

        try:
            if method == "GET":
                response = requests.get(url, timeout=10, **kwargs)
            elif method == "POST":
                response = requests.post(url, timeout=10, **kwargs)
            else:
                raise ValueError(f"지원하지 않는 HTTP 메서드: {method}")

            response.raise_for_status()
            return response.json()

        except requests.exceptions.ConnectionError:
            print(f"API 서버에 연결할 수 없습니다: {url}")
            return None
        except requests.exceptions.Timeout:
            print(f"API 요청 시간 초과: {url}")
            return None
        except requests.exceptions.HTTPError as e:
            print(f"HTTP 오류 발생: {e}")
            return None
        except Exception as e:
            print(f"API 요청 중 오류 발생: {e}")
            return None

    def get_health(self) -> Optional[Dict]:
        """
        서버 상태 확인

        Returns:
            서버 상태 정보 (status, version, models_loaded 등)
        """
        return self._make_request("/api/health")

    def get_signals(self) -> Optional[Dict]:
        """
        최신 매매 신호 조회

        Returns:
            전체 종목의 최신 매매 신호 (signals 리스트 포함)
        """
        return self._make_request("/api/signals")

    def get_backtest(self, ticker: str) -> Optional[Dict]:
        """
        개별 종목 백테스팅 결과 조회

        Args:
            ticker: 종목 코드 (예: "005930")

        Returns:
            백테스팅 결과 (total_return, sharpe_ratio 등)
        """
        return self._make_request(f"/api/backtest/{ticker}")

    def get_backtest_summary(self) -> Optional[Dict]:
        """
        전체 백테스팅 요약 조회

        Returns:
            백테스팅 요약 통계 (avg_return, avg_sharpe 등)
        """
        return self._make_request("/api/backtest")

    def predict(self, tickers: List[str]) -> Optional[List[Dict]]:
        """
        실시간 예측 요청

        Args:
            tickers: 예측할 종목 코드 리스트

        Returns:
            예측 결과 리스트
        """
        return self._make_request(
            "/api/predict",
            method="POST",
            json={"tickers": tickers}
        )


# 싱글톤 인스턴스
api_client = APIClient()
