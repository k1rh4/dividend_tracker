FROM python:3.9-slim

WORKDIR /app

# 시스템 의존성 설치
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 애플리케이션 코드 복사
COPY . .

# 캐시 디렉토리 생성
RUN mkdir -p /app/cache

# 포트 노출
EXPOSE 5000

# 애플리케이션 실행
CMD ["python", "app.py"]