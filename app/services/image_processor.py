"""
이미지 처리 서비스 모듈
Pillow(PIL)와 OpenCV를 사용하여 다양한 이미지 필터를 메모리 내에서 처리합니다.
파일 저장 없이 바이트 스트림으로 이미지를 반환합니다.
"""

import io
from enum import Enum
from typing import Tuple

import cv2
import numpy as np
from PIL import Image, ImageFilter

from app.core.config import get_settings
from app.core.logger import app_logger

settings = get_settings()
logger = app_logger


class FilterType(str, Enum):
    """지원하는 이미지 필터 타입"""
    GRAYSCALE = "grayscale"          # 흑백 변환
    BLUR = "blur"                    # 가우시안 블러
    EDGE = "edge"                    # 엣지 검출 (Canny)
    SHARPEN = "sharpen"              # 샤프닝
    SEPIA = "sepia"                  # 세피아 톤


def _read_image(image_bytes: bytes) -> Tuple[np.ndarray, str]:
    """
    바이트 데이터를 OpenCV 이미지(numpy array)로 변환합니다.
    Returns: (cv2_image, pillow_format)
    """
    pil_image = Image.open(io.BytesIO(image_bytes))
    fmt = pil_image.format or "JPEG"
    # RGBA/P 모드의 경우 RGB로 변환 (OpenCV 호환)
    if pil_image.mode in ("RGBA", "P", "LA"):
        pil_image = pil_image.convert("RGB")
    cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    return cv_image, fmt


def _encode_image(cv_image: np.ndarray, fmt: str) -> bytes:
    """
    OpenCV 이미지(numpy array)를 바이트 스트림으로 인코딩합니다.
    Returns: 인코딩된 이미지 바이트
    """
    # 포맷에 맞는 확장자 지정
    ext_map = {"JPEG": ".jpg", "JPG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
    ext = ext_map.get(fmt.upper(), ".jpg")

    success, buffer = cv2.imencode(ext, cv_image)
    if not success:
        raise ValueError(f"이미지 인코딩 실패 (format: {fmt})")
    return buffer.tobytes()


def _encode_image_pil(pil_image: Image.Image, fmt: str) -> bytes:
    """
    Pillow 이미지를 바이트 스트림으로 인코딩합니다. (Pillow 전용 필터용)
    """
    output = io.BytesIO()
    save_fmt = "JPEG" if fmt.upper() in ("JPG", "JPEG") else fmt.upper()
    pil_image.save(output, format=save_fmt)
    return output.getvalue()


# ──────────────────────────────────────────────
#  개별 필터 함수들
# ──────────────────────────────────────────────

def apply_grayscale(image_bytes: bytes) -> Tuple[bytes, str]:
    """
    [필터] 흑백 변환 (Grayscale)
    컬러 이미지를 흑백으로 변환합니다.
    OpenCV의 BGR → GRAY 변환을 사용합니다.
    """
    logger.debug("Applying grayscale filter")
    cv_image, fmt = _read_image(image_bytes)
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    # 3채널로 다시 변환 (JPEG 저장을 위해)
    gray_3ch = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    return _encode_image(gray_3ch, fmt), f"image/{fmt.lower()}"


def apply_blur(image_bytes: bytes) -> Tuple[bytes, str]:
    """
    [필터] 가우시안 블러 (Gaussian Blur)
    이미지를 부드럽게 흐리게 처리합니다.
    커널 크기는 설정값(BLUR_KERNEL_SIZE)을 따릅니다.
    """
    logger.debug("Applying blur filter")
    cv_image, fmt = _read_image(image_bytes)
    k = settings.BLUR_KERNEL_SIZE
    # 홀수 보정 (커널 크기는 반드시 홀수여야 함)
    if k % 2 == 0:
        k += 1
    blurred = cv2.GaussianBlur(cv_image, (k, k), 0)
    return _encode_image(blurred, fmt), f"image/{fmt.lower()}"


def apply_edge(image_bytes: bytes) -> Tuple[bytes, str]:
    """
    [필터] 엣지 검출 (Canny Edge Detection)
    이미지의 경계선(엣지)만 추출합니다.
    낮은 임계값: 50, 높은 임계값: 150
    """
    logger.debug("Applying edge detection filter")
    cv_image, fmt = _read_image(image_bytes)
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, threshold1=50, threshold2=150)
    # 3채널로 변환 후 저장
    edges_3ch = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    return _encode_image(edges_3ch, fmt), f"image/{fmt.lower()}"


def apply_sharpen(image_bytes: bytes) -> Tuple[bytes, str]:
    """
    [필터] 샤프닝 (Sharpen)
    이미지의 선명도를 높입니다.
    언샤프 마스킹(Unsharp Masking) 방법 사용
    """
    logger.debug("Applying sharpen filter")
    cv_image, fmt = _read_image(image_bytes)
    # 가우시안 블러로 부드러운 버전 생성 후 원본과 합산
    blurred = cv2.GaussianBlur(cv_image, (0, 0), 3)
    sharpened = cv2.addWeighted(cv_image, 2.0, blurred, -1.0, 0)
    return _encode_image(sharpened, fmt), f"image/{fmt.lower()}"


def apply_sepia(image_bytes: bytes) -> Tuple[bytes, str]:
    """
    [필터] 세피아 톤 (Sepia)
    이미지를 빈티지 갈색 톤으로 변환합니다.
    Pillow를 사용한 행렬 컬러 변환 적용
    """
    logger.debug("Applying sepia filter")
    pil_image = Image.open(io.BytesIO(image_bytes))
    fmt = pil_image.format or "JPEG"
    if pil_image.mode != "RGB":
        pil_image = pil_image.convert("RGB")

    # Numpy로 세피아 행렬 변환
    img_array = np.array(pil_image, dtype=np.float64)
    sepia_matrix = np.array([
        [0.393, 0.769, 0.189],
        [0.349, 0.686, 0.168],
        [0.272, 0.534, 0.131],
    ])
    sepia_img = img_array @ sepia_matrix.T  # 행렬 곱
    sepia_img = np.clip(sepia_img, 0, 255).astype(np.uint8)
    result = Image.fromarray(sepia_img)
    return _encode_image_pil(result, fmt), f"image/{fmt.lower()}"


# ──────────────────────────────────────────────
#  필터 디스패처
# ──────────────────────────────────────────────

# 필터 타입 → 처리 함수 매핑 딕셔너리
FILTER_DISPATCH = {
    FilterType.GRAYSCALE: apply_grayscale,
    FilterType.BLUR:      apply_blur,
    FilterType.EDGE:      apply_edge,
    FilterType.SHARPEN:   apply_sharpen,
    FilterType.SEPIA:     apply_sepia,
}


def process_image(image_bytes: bytes, filter_type: FilterType) -> Tuple[bytes, str]:
    """
    요청된 필터를 이미지에 적용합니다.

    Args:
        image_bytes: 원본 이미지 바이트 데이터
        filter_type: 적용할 필터 타입 (FilterType enum)

    Returns:
        (처리된 이미지 바이트, content_type 문자열)

    Raises:
        ValueError: 지원하지 않는 필터 타입인 경우
        Exception: 이미지 처리 중 오류 발생 시
    """
    handler = FILTER_DISPATCH.get(filter_type)
    if handler is None:
        raise ValueError(f"지원하지 않는 필터 타입: {filter_type}")

    logger.info(f"Processing image with filter: {filter_type.value}")
    result_bytes, content_type = handler(image_bytes)
    logger.info(
        f"Filter '{filter_type.value}' applied successfully | "
        f"output_size={len(result_bytes):,} bytes"
    )
    return result_bytes, content_type
