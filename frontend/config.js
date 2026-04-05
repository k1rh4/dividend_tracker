// API 설정 - nginx 프록시를 통한 상대 경로 사용
function getApiBaseUrl() {
    // nginx에서 /api/ 경로를 backend:5000으로 프록시하므로 상대 경로 사용
    return '';
}

const API_BASE_URL = getApiBaseUrl();
console.log('API Base URL:', API_BASE_URL);

// API 연결 테스트
fetch(`${API_BASE_URL}/api/health`)
    .then(response => {
        console.log('API health check:', response.ok ? 'OK' : 'Failed');
        return response.json();
    })
    .then(data => console.log('API health data:', data))
    .catch(error => console.error('API connection failed:', error));