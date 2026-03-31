# Image Filter Service 🖼️

FastAPI 기반 이미지 필터 서비스입니다. 이미지를 업로드하면 다양한 필터를 적용하여 반환합니다.  
모든 이미지 처리는 **메모리 기반**으로 수행되며, 파일이 서버에 저장되지 않습니다.

## 지원 필터

| 필터 | 파라미터 | 설명 |
|------|----------|------|
| 흑백 변환 | `grayscale` | BGR → GRAY 변환 |
| 가우시안 블러 | `blur` | 이미지 부드럽게 흐리기 |
| 엣지 검출 | `edge` | Canny 알고리즘으로 경계선 추출 |
| 샤프닝 | `sharpen` | 언샤프 마스킹으로 선명도 향상 |
| 세피아 | `sepia` | 빈티지 갈색 톤 변환 |

---

## 프로젝트 구조

```
.
├── app/
│   ├── main.py                   # FastAPI 앱 진입점, 미들웨어, 라우터 등록
│   ├── core/
│   │   ├── config.py             # pydantic-settings 기반 환경 변수 설정
│   │   └── logger.py             # 구조화된 로깅 설정
│   ├── routers/
│   │   └── filter.py             # POST /filter, GET /filter/types 엔드포인트
│   └── services/
│       └── image_processor.py    # OpenCV + Pillow 이미지 처리 로직
├── .github/
│   └── workflows/
│       ├── ci.yml                # CI: 린트 → 테스트 → Docker 빌드
│       └── cd.yml                # CD: Docker Push → SSH 배포
├── .env                          # 환경 변수 (Git 커밋 금지)
├── .env.example                  # 환경 변수 템플릿
├── .dockerignore
├── .gitignore
├── Dockerfile                    # 멀티 스테이지 빌드, 비권한 사용자 실행
├── docker-compose.yml
└── requirements.txt
```

---

## 빠른 시작

### 방법 1: Docker Compose 사용 (권장)

```bash
# 1. 환경 변수 파일 준비
cp .env.example .env

# 2. 이미지 빌드 및 컨테이너 실행 (백그라운드)
docker-compose up -d --build

# 3. 서비스 상태 확인
docker-compose ps
docker-compose logs -f

# 4. 헬스체크
curl http://localhost:8000/health
```

### 방법 2: Docker 직접 실행

```bash
# 이미지 빌드
docker build -t image-filter-service .

# 컨테이너 실행
docker run -d \
  --name image-filter-api \
  -p 8000:8000 \
  --env-file .env \
  image-filter-service

# 컨테이너 로그 확인
docker logs -f image-filter-api
```

### 방법 3: 로컬 Python 환경

```bash
# 가상환경 생성 및 활성화
python3 -m venv .venv
source .venv/bin/activate       # macOS/Linux
# .venv\Scripts\activate        # Windows

# 의존성 설치
pip install -r requirements.txt

# 서버 실행 (프로젝트 루트에서 실행)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## API 사용 예시

### 1. 헬스체크

```bash
curl http://localhost:8000/health
```
```json
{"status": "ok", "service": "Image Filter Service", "version": "1.0.0"}
```

### 2. 지원 필터 목록 조회

```bash
curl http://localhost:8000/filter/types
```

### 3. 이미지 필터 적용 (curl)

```bash
# 흑백 변환
curl -X POST "http://localhost:8000/filter?type=grayscale" \
  -F "file=@/path/to/image.jpg" \
  --output output_grayscale.jpg

# 블러
curl -X POST "http://localhost:8000/filter?type=blur" \
  -F "file=@/path/to/image.jpg" \
  --output output_blur.jpg

# 엣지 검출
curl -X POST "http://localhost:8000/filter?type=edge" \
  -F "file=@/path/to/image.jpg" \
  --output output_edge.jpg

# 샤프닝
curl -X POST "http://localhost:8000/filter?type=sharpen" \
  -F "file=@/path/to/image.jpg" \
  --output output_sharpen.jpg

# 세피아
curl -X POST "http://localhost:8000/filter?type=sepia" \
  -F "file=@/path/to/image.jpg" \
  --output output_sepia.jpg
```

### 4. Swagger UI (대화형 API 문서)

브라우저에서 [http://localhost:8000/docs](http://localhost:8000/docs) 접속 후  
`POST /filter` 엔드포인트에서 이미지 업로드 및 필터 선택 가능

---

## 환경 변수 설정

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `APP_NAME` | `Image Filter Service` | 서비스 이름 |
| `APP_VERSION` | `1.0.0` | 버전 |
| `DEBUG` | `False` | 디버그 모드 (핫 리로드 활성화) |
| `HOST` | `0.0.0.0` | 서버 바인딩 주소 |
| `PORT` | `8000` | 서버 포트 |
| `MAX_IMAGE_SIZE_MB` | `10` | 최대 업로드 이미지 크기 (MB) |
| `BLUR_KERNEL_SIZE` | `15` | 블러 커널 크기 (홀수여야 함) |

---

## CI/CD 파이프라인

### CI (`.github/workflows/ci.yml`)
- **트리거**: `main`, `develop` 브랜치 push 및 PR
- **steps**: flake8 린트 → pytest 테스트 → Docker 이미지 빌드 검증

### CD (`.github/workflows/cd.yml`)
- **트리거**: `main` 브랜치 push (CI 통과 후)
- **steps**: Docker Hub 이미지 푸시 (SHA 태그 + latest) → SSH 원격 배포

#### 필요한 GitHub Secrets

| Secret | 설명 |
|--------|------|
| `DOCKER_USERNAME` | Docker Hub 계정명 |
| `DOCKER_PASSWORD` | Docker Hub 액세스 토큰 |
| `DEPLOY_HOST` | 배포 서버 IP/도메인 |
| `DEPLOY_USER` | SSH 유저 |
| `DEPLOY_SSH_KEY` | SSH 개인 키 (PEM) |

---

## 개발 및 확장

### 새 필터 추가 방법

1. `app/services/image_processor.py`에 `FilterType` enum 항목 추가
2. 처리 함수 구현 후 `FILTER_DISPATCH` 딕셔너리에 등록
3. `app/routers/filter.py`의 `get_filter_types()` 설명 업데이트

### 컨테이너 중지

```bash
docker-compose down          # 컨테이너 중지 및 제거
docker-compose down -v       # 볼륨까지 제거
```
