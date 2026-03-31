"""
애플리케이션 설정 모듈
환경 변수를 읽어 전역 설정값을 관리합니다.
pydantic-settings를 사용해 .env 파일을 자동으로 로드합니다.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """애플리케이션 전역 설정 클래스"""

    # 서버 설정
    APP_NAME: str = "Image Filter Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # 이미지 처리 설정
    MAX_IMAGE_SIZE_MB: int = 10          # 최대 업로드 파일 크기 (MB)
    ALLOWED_CONTENT_TYPES: list[str] = [
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/gif",
    ]

    # 블러 필터 강도 (홀수 값이어야 함)
    BLUR_KERNEL_SIZE: int = 15

    class Config:
        env_file = ".env"           # .env 파일에서 환경 변수 로드
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    설정 객체를 싱글턴으로 반환합니다.
    lru_cache를 사용해 반복 생성을 방지합니다.
    """
    return Settings()
