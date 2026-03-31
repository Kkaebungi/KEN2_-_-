"""
로깅 설정 모듈
structlog 또는 표준 logging 모듈을 사용해
JSON 형식의 구조화된 로그를 출력합니다.
"""

import logging
import sys
from app.core.config import get_settings

settings = get_settings()


def setup_logger(name: str) -> logging.Logger:
    """
    지정된 이름의 로거를 생성하고 반환합니다.
    - DEBUG 모드: DEBUG 레벨 로그 출력
    - 프로덕션 모드: INFO 레벨 로그 출력
    - 타임스탬프, 레벨, 모듈 이름 포함
    """
    logger = logging.getLogger(name)

    # 이미 핸들러가 설정된 경우 중복 추가 방지
    if logger.handlers:
        return logger

    log_level = logging.DEBUG if settings.DEBUG else logging.INFO
    logger.setLevel(log_level)

    # 콘솔(stdout) 핸들러 설정
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    # 로그 포맷: [시간] [레벨] [모듈명] - 메시지
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


# 루트 앱 로거 (전역에서 import해서 사용)
app_logger = setup_logger("image_filter_service")
