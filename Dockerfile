# syntax=docker/dockerfile:1
# ──────────────────────────────────────────────────────────────────────────────
# Dockerfile  ―  이미지 필터 서비스 컨테이너 빌드 파일 (최적화 버전)
#
# [개선 사항]
# 1. BuildKit pip 캐시 마운트: 패키지 재다운로드 없이 레이어 캐시 재활용
# 2. .env를 이미지에 굽지 않음: 런타임 --env-file 또는 -e 옵션으로 주입
# 3. curl 기반 헬스체크: 표준 도구로 컨테이너 상태를 명확하게 확인
# 4. 비권한(non-root) 사용자 실행으로 보안 강화
#
# 빌드:  DOCKER_BUILDKIT=1 docker build -t image-filter-service .
# 실행:  docker run -p 8000:8000 --env-file .env image-filter-service
# ──────────────────────────────────────────────────────────────────────────────

# ── Stage 1: 의존성 빌드 스테이지 ─────────────────────────────────────────────
FROM python:3.11-slim AS builder

# 빌드 도구 + OpenCV 런타임 의존 라이브러리 설치
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY requirements.txt .

# [핵심 최적화] BuildKit 캐시 마운트:
#   --mount=type=cache,target=/root/.cache/pip
#   → requirements.txt가 바뀌지 않으면 pip 다운로드를 완전히 건너뜀
#   → 재빌드 시간 대폭 단축 (CI/CD 파이프라인 속도 향상)
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip \
    && pip install --prefix=/install -r requirements.txt


# ── Stage 2: 런타임 스테이지 (최소 이미지) ────────────────────────────────────
FROM python:3.11-slim AS runtime

# 런타임 라이브러리 + curl (헬스체크용)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 보안: 전용 비권한 사용자 생성
RUN useradd --no-create-home --shell /bin/false appuser

# 빌더 스테이지의 Python 패키지만 복사 (소스는 별도 레이어)
COPY --from=builder /install /usr/local

WORKDIR /app

# 소스 코드 복사 (app 패키지)
# ※ .env는 이미지에 포함하지 않음 → 런타임 시 --env-file .env 로 주입
COPY app/ ./app/

RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# [헬스체크] curl로 /health 엔드포인트를 호출해 컨테이너 상태 확인
#   - Docker: docker ps 의 STATUS 컬럼에 (healthy)/(unhealthy) 표시
#   - docker-compose: depends_on의 condition: service_healthy 조건으로 활용 가능
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -sf http://localhost:8000/health || exit 1

# 기본 실행 명령 (워커 수는 운영 환경에 맞게 조정)
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2", \
     "--access-log"]
