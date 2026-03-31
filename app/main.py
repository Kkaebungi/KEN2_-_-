"""
FastAPI 애플리케이션 엔트리포인트
서버 설정, 미들웨어, 라우터를 초기화하고 앱을 구동합니다.
"""

import time
import uuid
from datetime import datetime, timezone

# 서버 시작 시각 기록 (uptime 계산에 사용)
_START_TIME: float = time.monotonic()

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logger import app_logger
from app.routers import filter as filter_router

settings = get_settings()
logger = app_logger

# ──────────────────────────────────────────────
#  FastAPI 앱 초기화
# ──────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "이미지 필터 서비스 API\n\n"
        "이미지를 업로드하면 다양한 필터(흑백, 블러, 엣지 검출 등)를 적용하여 반환합니다.\n"
        "모든 이미지 처리는 메모리 기반으로 수행되어 파일이 서버에 저장되지 않습니다."
    ),
    docs_url="/docs",          # Swagger UI 경로
    redoc_url="/redoc",        # ReDoc 경로
    openapi_url="/openapi.json",
)


# ──────────────────────────────────────────────
#  CORS 미들웨어 설정
# ──────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # 개발 환경: 전체 허용. 운영 시 도메인 제한 필요
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────
#  요청 로깅 미들웨어 (Request ID 포함)
# ──────────────────────────────────────────────
@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """
    모든 HTTP 요청에 고유 ID를 부여하고 처리 시간을 로깅합니다.
    Request ID는 응답 헤더(X-Request-ID)에도 포함됩니다.
    """
    request_id = str(uuid.uuid4())[:8]
    start_time = time.time()

    logger.info(
        f"[{request_id}] Incoming | {request.method} {request.url.path}"
        + (f"?{request.url.query}" if request.url.query else "")
    )

    response = await call_next(request)

    elapsed_ms = (time.time() - start_time) * 1000
    logger.info(
        f"[{request_id}] Completed | status={response.status_code} | "
        f"elapsed={elapsed_ms:.1f}ms"
    )

    response.headers["X-Request-ID"] = request_id
    return response


# ──────────────────────────────────────────────
#  전역 예외 핸들러
# ──────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """처리되지 않은 예외를 잡아 JSON 형식으로 응답합니다."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "서버 내부 오류가 발생했습니다. 관리자에게 문의하세요."},
    )


# ──────────────────────────────────────────────
#  라우터 등록
# ──────────────────────────────────────────────
app.include_router(filter_router.router)


# ──────────────────────────────────────────────
#  헬스체크 엔드포인트
# ──────────────────────────────────────────────
@app.get("/health", tags=["System"], summary="서버 상태 확인")
async def health_check() -> dict:
    """
    서버 상태를 확인합니다.
    - Docker HEALTHCHECK 및 k8s liveness probe 용도로 사용
    - 반환값: 상태, 서비스명, 버전, 가동 시간(초), UTC 타임스탬프, 실행 환경
    """
    uptime_seconds = round(time.monotonic() - _START_TIME, 1)
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "uptime_seconds": uptime_seconds,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": "debug" if settings.DEBUG else "production",
    }


@app.get("/", tags=["System"], summary="서비스 정보")
async def root() -> dict:
    """서비스 기본 정보를 반환합니다."""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
    }


# ──────────────────────────────────────────────
#  서버 직접 실행 (python app/main.py)
# ──────────────────────────────────────────────
if __name__ == "__main__":
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Server running at http://{settings.HOST}:{settings.PORT}")
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,       # DEBUG 모드일 때 핫 리로드 활성화
        log_level="debug" if settings.DEBUG else "info",
    )
