"""
헬스체크 관련 스키마
"""

from pydantic import BaseModel, Field
from typing import Dict


class HealthResponse(BaseModel):
    """헬스체크 응답 스키마"""
    status: str = Field(..., description="서비스 상태")
    version: str = Field(..., description="API 버전")
    model_version: str = Field(..., description="모델 버전")
    models_loaded: int = Field(..., description="로드된 모델 수")
    database_connected: bool = Field(..., description="DB 연결 상태")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "model_version": "v2.0",
                "models_loaded": 7,
                "database_connected": True
            }
        }
