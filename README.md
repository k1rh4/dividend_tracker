# 배당주 포트폴리오 분석기

국내 주식의 배당 정보와 재무 지표를 분석하는 웹 애플리케이션입니다.

## 주요 기능

- 텍스트 파일 또는 직접 입력으로 종목 리스트 관리
- 각 종목별 수량을 개별적으로 입력 (여러 사용자가 같은 종목 리스트 공유 가능)
- 최근 3년간 배당 히스토리 조회
- 1주당 배당금, 배당수익률, PER, PBR 등 주요 지표 확인
- 입력한 수량에 따른 실시간 배당금 계산
- 연도별 총 배당금 요약 및 포트폴리오 전체 통계

## 설치 방법

### 방법 1: Docker 사용 (권장) 🐳

#### 1. 필수 요구사항
- Docker & Docker Compose

#### 2. DART API 키 발급
1. [Open DART](https://opendart.fss.or.kr) 접속
2. 회원가입 및 로그인
3. 메뉴에서 "인증키 신청/관리" 클릭
4. 이메일 인증 후 API KEY 발급

#### 3. 환경 설정
`.env` 파일을 열고 API 키 입력:
```bash
DART_API_KEY=발급받은_API_KEY
```

#### 4. Docker로 실행
```bash
cd dividend_tracker
docker-compose up -d
```

브라우저에서 http://localhost 접속

#### 5. 중지
```bash
docker-compose down
```

### 방법 2: 로컬 실행

#### 1. 필수 요구사항
- Python 3.8 이상
- 웹 브라우저

#### 2. 백엔드 설정
```bash
cd dividend_tracker/backend
pip install -r requirements.txt
export DART_API_KEY=발급받은_API_KEY
python app.py
```

#### 3. 프론트엔드 실행
```bash
cd dividend_tracker/frontend
python -m http.server 8080
```

브라우저에서 http://localhost:8080 접속

## 사용 방법

### 종목 리스트 파일 형식

`data/sample_portfolio.txt` 참고:
```
기업은행
삼성카드
LG유플러스
SK텔레콤
현대차
```

파일에는 종목명만 포함되며, 수량은 웹 인터페이스에서 개별 입력합니다.

### 새 종목 추가 방법

`data/stock_codes.json` 파일에 종목 정보를 추가하면 자동으로 인식됩니다:

```json
"새종목명": {
  "code": "종목코드",
  "corp_code": "기업코드"
}
```

예시:
```json
"SK바이오팜": {
  "code": "326030",
  "corp_code": "01185019"
}
```

### 지원 종목

현재 지원되는 주요 종목:
- 금융: 기업은행, 삼성카드, 삼성증권, NH투자증권, 대신증권, 대신증권2우B
- 통신: SK텔레콤, LG유플러스, KT
- 자동차: 현대차, 현대차우선주, 기아
- IT: 삼성전자, SK하이닉스, NAVER, 카카오
- 화학/에너지: LG화학, 한국쉘석유, LG에너지솔루션
- 기타: KB금융, 신한지주, 하나금융지주, POSCO홀딩스 등

## 주의사항

1. **실제 DART API 키가 필요합니다** - 키 없이는 제한된 기능만 사용 가능
2. Yahoo Finance 데이터를 보조로 사용하므로 실시간 정보가 아닐 수 있음
3. 배당 정보는 과거 데이터 기반이며, 미래 배당을 보장하지 않음

## 문제 해결

### CORS 오류 발생 시
백엔드 서버가 실행 중인지 확인하세요.

### API 키 오류
- API 키가 올바르게 설정되었는지 확인
- Open DART에서 키가 활성화되어 있는지 확인

### 종목을 찾을 수 없음
지원 종목 목록을 확인하거나 `backend/app.py`의 `STOCK_CODE_MAP`에 종목 추가

## 라이선스

개인 사용 목적으로 자유롭게 사용 가능합니다.