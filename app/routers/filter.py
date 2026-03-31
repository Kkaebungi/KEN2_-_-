"""
이미지 필터 API 라우터
POST /filter 엔드포인트를 통해 이미지를 업로드하고 필터를 적용합니다.
"""

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.core.config import get_settings
from app.core.logger import app_logger
from app.services.image_processor import FilterType, process_image

router = APIRouter(prefix="/filter", tags=["Image Filter"])
settings = get_settings()
logger = app_logger


def _validate_image(file: UploadFile) -> None:
    """
    업로드된 파일의 유효성을 검사합니다.
    - 허용된 Content-Type 확인
    - 파일 크기 제한 확인 (MAX_IMAGE_SIZE_MB)
    """
    if file.content_type not in settings.ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=(
                f"지원하지 않는 이미지 형식입니다: {file.content_type}. "
                f"허용 형식: {', '.join(settings.ALLOWED_CONTENT_TYPES)}"
            ),
        )


@router.post(
    "",
    summary="이미지 필터 적용",
    description=(
        "이미지를 업로드하고 지정된 필터를 적용한 결과를 반환합니다.\n\n"
        "- **grayscale**: 흑백 변환\n"
        "- **blur**: 가우시안 블러\n"
        "- **edge**: 엣지 검출 (Canny)\n"
        "- **sharpen**: 샤프닝\n"
        "- **sepia**: 세피아 톤\n"
    ),
    response_class=Response,
    responses={
        200: {"content": {"image/jpeg": {}, "image/png": {}}, "description": "필터가 적용된 이미지"},
        400: {"description": "잘못된 요청"},
        413: {"description": "파일 크기 초과"},
        415: {"description": "지원하지 않는 이미지 형식"},
        500: {"description": "서버 내부 오류"},
    },
)
async def apply_filter(
    type: FilterType = Query(
        ...,
        description="적용할 필터 타입",
        example=FilterType.GRAYSCALE,
    ),
    file: UploadFile = File(..., description="처리할 이미지 파일"),
) -> Response:
    """
    이미지 필터를 적용하는 메인 엔드포인트.

    Args:
        type: 쿼리 파라미터로 전달되는 필터 타입 (FilterType enum)
        file: 멀티파트 폼 데이터로 업로드된 이미지 파일

    Returns:
        필터가 적용된 이미지를 바이너리 Response로 반환
    """
    # 1. 파일 형식 검증
    _validate_image(file)

    # 2. 파일 내용 읽기 (메모리 기반)
    image_bytes = await file.read()

    # 3. 파일 크기 검증 (바이트 단위)
    max_bytes = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
    if len(image_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"파일 크기가 허용 한도를 초과했습니다 (최대: {settings.MAX_IMAGE_SIZE_MB}MB)",
        )

    logger.info(
        f"Filter request | filter={type.value} | "
        f"filename={file.filename} | size={len(image_bytes):,} bytes"
    )

    # 4. 이미지 처리
    try:
        processed_bytes, content_type = process_image(image_bytes, type)
    except ValueError as e:
        logger.warning(f"Invalid filter request: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Image processing error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="이미지 처리 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.",
        )

    # 5. 처리된 이미지를 바이너리 응답으로 반환
    return Response(
        content=processed_bytes,
        media_type=content_type,
        headers={
            "X-Filter-Applied": type.value,
            "X-Original-Filename": file.filename or "unknown",
        },
    )


@router.get(
    "/types",
    summary="지원 필터 목록 조회",
    description="현재 서비스에서 지원하는 이미지 필터 목록을 반환합니다.",
)
async def get_filter_types() -> dict:
    """지원하는 필터 타입 목록을 반환합니다."""
    return {
        "filters": [
            {"type": f.value, "description": desc}
            for f, desc in {
                FilterType.GRAYSCALE: "흑백 변환 (Grayscale)",
                FilterType.BLUR:      "가우시안 블러 (Gaussian Blur)",
                FilterType.EDGE:      "엣지 검출 (Canny Edge Detection)",
                FilterType.SHARPEN:   "샤프닝 (Unsharp Masking)",
                FilterType.SEPIA:     "세피아 톤 (Sepia)",
            }.items()
        ]
    }
