let stockData = [];
let quantities = {};
let sortColumn = -1;
let sortDirection = 'asc';

// 페이지 로드 시 초기 데이터 로드
document.addEventListener('DOMContentLoaded', function() {
    loadStockData();
    loadPortfolioFileList(); // 포트폴리오 파일 목록 로드
});

async function loadStockData(forceRefresh = false) {
    const loading = document.getElementById('loading');
    const error = document.getElementById('error');
    const table = document.getElementById('stockTable');
    
    loading.style.display = 'block';
    error.style.display = 'none';
    table.style.display = 'none';
    
    try {
        console.log('Fetching stock data from API...');
        let url = forceRefresh ? 
            `${API_BASE_URL}/api/stocks?force_refresh=true` : 
            `${API_BASE_URL}/api/stocks`;
        
        // 강제 새로고침이고 PIN이 있으면 추가
        if (forceRefresh && sessionStorage.getItem('refreshPin')) {
            url += `&pin=${sessionStorage.getItem('refreshPin')}`;
        }
        
        console.log('API URL:', url);
        const response = await fetch(url);
        
        if (!response.ok) {
            if (response.status === 403) {
                const error = await response.json();
                alert('❌ PIN 번호가 올바르지 않습니다.');
                throw new Error('PIN verification failed');
            }
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const result = await response.json();
        
        if (result.status === 'success') {
            stockData = result.data;
            displayStockData(stockData);
            updateLastUpdated();
        } else {
            throw new Error(result.message || '데이터를 불러오는데 실패했습니다.');
        }
        
    } catch (err) {
        console.error('Error loading stock data:', err);
        error.textContent = `오류: ${err.message}`;
        error.style.display = 'block';
    } finally {
        loading.style.display = 'none';
    }
}

async function refreshData() {
    console.log('강제 새로고침 시작...');
    
    // PIN 입력 받기
    const pin = await showPinDialog();
    
    if (!pin) {
        alert('PIN 번호가 입력되지 않았습니다.');
        return;
    }
    
    // PIN을 localStorage에 임시 저장 (loadStockData에서 사용)
    sessionStorage.setItem('refreshPin', pin);
    
    // 기존 loadStockData 함수 호출 (force_refresh = true)
    await loadStockData(true);
    
    // PIN 제거
    sessionStorage.removeItem('refreshPin');
}

async function savePortfolio() {
    console.log('포트폴리오 저장 시작...');
    
    try {
        // quantities 객체를 서버로 전송
        const response = await fetch(`${API_BASE_URL}/api/portfolio/save`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                portfolio: quantities
            })
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            alert(`✅ 포트폴리오가 저장되었습니다!\n저장 시간: ${new Date(result.saved_at).toLocaleString('ko-KR')}`);
            
            // 저장 후 포트폴리오 목록 새로고침
            await loadPortfolioFileList();
        } else {
            alert(`❌ 저장 실패: ${result.message}`);
        }
    } catch (err) {
        console.error('Error saving portfolio:', err);
        alert('포트폴리오 저장 중 오류가 발생했습니다.');
    }
}

async function loadPortfolio() {
    const select = document.getElementById('portfolioSelect');
    const selectedFile = select.value;
    
    if (!selectedFile) {
        alert('먼저 포트폴리오를 선택해주세요.');
        return;
    }
    
    console.log('포트폴리오 불러오기 시작...');
    
    try {
        // PIN 입력 받기
        const pin = await showPinDialog();
        
        if (!pin) {
            alert('PIN 번호가 입력되지 않았습니다.');
            return;
        }
        
        const response = await fetch(`${API_BASE_URL}/api/portfolio/load`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                filename: selectedFile,
                pin: pin
            })
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            console.log('불러온 포트폴리오:', result.portfolio);
            
            // quantities 객체에 불러온 데이터 적용
            quantities = {...result.portfolio};
            
            // stockData가 있으면 테이블을 다시 그려서 수량 반영
            if (stockData && stockData.length > 0) {
                displayStockData(stockData);
            }
            
            // 배당금 자동 계산
            calculateDividends();
            
            alert(`✅ ${result.message}`);
        } else {
            alert(`❌ ${result.message}`);
        }
        
    } catch (error) {
        console.error('포트폴리오 불러오기 오류:', error);
        alert('포트폴리오 불러오기 중 오류가 발생했습니다.');
    }
}

function displayStockData(data) {
    console.log('displayStockData called with', data.length, 'items');
    console.log('First item in display data:', data[0]?.name);
    
    const tbody = document.getElementById('stockTableBody');
    const table = document.getElementById('stockTable');
    
    tbody.innerHTML = '';
    
    data.forEach((stock, index) => {
        const row = document.createElement('tr');
        
        // 현재가 등락 표시 스타일
        let priceClass = 'price-neutral';
        let changeDisplay = stock.change || '';
        
        if (changeDisplay.includes('+') || changeDisplay.includes('상승')) {
            priceClass = 'price-positive';
        } else if (changeDisplay.includes('-') || changeDisplay.includes('하락')) {
            priceClass = 'price-negative';
        }
        
        // 배당 데이터 추출
        const dividend2026 = getDividendForYear(stock.dividend_history, 2026);
        const dividend2025 = getDividendForYear(stock.dividend_history, 2025);
        const dividend2024 = getDividendForYear(stock.dividend_history, 2024);
        const dividend2023 = getDividendForYear(stock.dividend_history, 2023);
        
        // DART 정보
        const dartInfo = stock.dart_info || {};
        const baseDate = dartInfo.dividend_base_date || '-';
        const paymentDate = dartInfo.dividend_payment_date || '-';
        const dartStatus = dartInfo.status || 'unknown';
        
        // 재무 정보
        const financials = stock.financials || {};
        const per = financials.per ? financials.per.toFixed(2) : '-';
        const pbr = financials.pbr ? financials.pbr.toFixed(2) : '-';
        const roe = financials.roe ? financials.roe.toFixed(1) + '%' : '-';
        
        // 상태 배지
        const statusBadge = getStatusBadge(dartStatus);
        
        row.innerHTML = `
            <td><strong>${stock.name}</strong></td>
            <td>${stock.code}</td>
            <td class="${priceClass}">${formatNumber(stock.current_price)}원</td>
            <td>
                <input type="number" 
                       class="quantity-input" 
                       value="${quantities[stock.code] || 0}"
                       onchange="updateQuantity('${stock.code}', this.value)"
                       min="0">
            </td>
            <td>${dividend2026 ? formatNumber(dividend2026) + '원' : '-'}</td>
            <td>${dividend2025 ? formatNumber(dividend2025) + '원' : '-'}</td>
            <td>${dividend2024 ? formatNumber(dividend2024) + '원' : '-'}</td>
            <td>${dividend2023 ? formatNumber(dividend2023) + '원' : '-'}</td>
            <td class="dividend-yield">${stock.dividend_yield || 0}%</td>
            <td class="financial-data">${per}</td>
            <td class="financial-data">${pbr}</td>
            <td class="financial-data">${roe}</td>
            <td>${baseDate}</td>
            <td>${paymentDate}</td>
            <td>${dividend2026 ? formatNumber(dividend2026) + '원' : '-'}</td>
        `;
        
        tbody.appendChild(row);
    });
    
    table.style.display = 'table';
}

function getDividendForYear(dividendHistory, year) {
    if (!dividendHistory || typeof dividendHistory !== 'object') {
        return 0;
    }
    return dividendHistory[year.toString()] || 0;
}

function getStatusBadge(status) {
    const badges = {
        'success': '<span class="status-badge status-success">정상</span>',
        'error': '<span class="status-badge status-error">오류</span>',
        'no_corp_code': '<span class="status-badge status-error">코드없음</span>'
    };
    return badges[status] || '<span class="status-badge status-error">알수없음</span>';
}

function updateQuantity(stockCode, quantity) {
    quantities[stockCode] = parseInt(quantity) || 0;
    // 실시간으로 배당금 계산 업데이트
    calculateDividends();
}

function calculateDividends() {
    let total2026 = 0;
    let total2025 = 0;
    let total2024 = 0;
    let total2023 = 0;
    let totalStocks = 0;
    let totalAssets = 0; // 총 자산 추가
    
    stockData.forEach(stock => {
        const quantity = quantities[stock.code] || 0;
        
        if (quantity > 0) {
            const dividend2026 = getDividendForYear(stock.dividend_history, 2026);
            const dividend2025 = getDividendForYear(stock.dividend_history, 2025);
            const dividend2024 = getDividendForYear(stock.dividend_history, 2024);
            const dividend2023 = getDividendForYear(stock.dividend_history, 2023);
            
            total2026 += dividend2026 * quantity;
            total2025 += dividend2025 * quantity;
            total2024 += dividend2024 * quantity;
            total2023 += dividend2023 * quantity;
            totalStocks += quantity;
            
            // 현재가 × 수량으로 총 자산 계산
            const currentPrice = stock.current_price || 0;
            totalAssets += currentPrice * quantity;
        }
    });
    
    // 결과 표시  
    document.getElementById('dividend2026').textContent = formatNumber(total2026) + '원';
    document.getElementById('dividend2025').textContent = formatNumber(total2025) + '원';
    document.getElementById('dividend2024').textContent = formatNumber(total2024) + '원';
    document.getElementById('dividend2023').textContent = formatNumber(total2023) + '원';
    document.getElementById('totalStocks').textContent = formatNumber(totalStocks) + '주';
    document.getElementById('totalAssets').textContent = formatNumber(totalAssets) + '원';
    
    // 요약 패널 표시
    document.getElementById('summary').style.display = 'block';
}

function formatNumber(num) {
    if (typeof num !== 'number' || isNaN(num)) {
        return '0';
    }
    return num.toLocaleString('ko-KR');
}

function updateLastUpdated() {
    const now = new Date();
    const timeString = now.toLocaleString('ko-KR', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
    document.getElementById('lastUpdated').textContent = `마지막 업데이트: ${timeString}`;
}

// 개별 주식 새로고침 함수 (필요시 사용)
async function refreshStock(stockCode) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/refresh/${stockCode}`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            console.log(`${stockCode} refreshed successfully`);
            // 전체 데이터 다시 로드
            loadStockData();
        } else {
            console.error('Refresh failed:', result.message);
        }
    } catch (err) {
        console.error('Error refreshing stock:', err);
    }
}

// 키보드 단축키
document.addEventListener('keydown', function(e) {
    if (e.ctrlKey && e.key === 'r') {
        e.preventDefault();
        loadStockData();
    }
});

// 주기적 업데이트 (5분마다)
setInterval(() => {
    console.log('Auto-refreshing data...');
    loadStockData();
}, 300000); // 5분 = 300,000ms

// 테이블 정렬 기능
window.mainSortTable = function(columnIndex) {
    console.log('sortTable called with columnIndex:', columnIndex);
    console.log('current stockData length:', stockData.length);
    
    // 현재 컬럼과 같으면 방향 토글, 다르면 오름차순으로 시작
    if (sortColumn === columnIndex) {
        sortDirection = sortDirection === 'asc' ? 'desc' : 'asc';
    } else {
        sortColumn = columnIndex;
        sortDirection = 'asc';
    }
    
    console.log('Sort direction:', sortDirection, 'Column:', sortColumn);
    
    // 정렬 표시기 업데이트
    updateSortIndicators();
    
    // 데이터 정렬
    const sortedData = [...stockData].sort((a, b) => {
        let valueA, valueB;
        
        switch (columnIndex) {
            case 0: // 종목명
                valueA = a.name;
                valueB = b.name;
                break;
            case 1: // 코드
                valueA = a.code;
                valueB = b.code;
                break;
            case 2: // 현재가
                valueA = a.current_price || 0;
                valueB = b.current_price || 0;
                break;
            case 3: // 2026년 배당
                valueA = getDividendForYear(a.dividend_history, 2026);
                valueB = getDividendForYear(b.dividend_history, 2026);
                break;
            case 4: // 2025년 배당
                valueA = getDividendForYear(a.dividend_history, 2025);
                valueB = getDividendForYear(b.dividend_history, 2025);
                break;
            case 5: // 2024년 배당
                valueA = getDividendForYear(a.dividend_history, 2024);
                valueB = getDividendForYear(b.dividend_history, 2024);
                break;
            case 6: // 2023년 배당
                valueA = getDividendForYear(a.dividend_history, 2023);
                valueB = getDividendForYear(b.dividend_history, 2023);
                break;
            case 7: // 연배당률
                valueA = a.dividend_yield || 0;
                valueB = b.dividend_yield || 0;
                break;
            case 8: // PER
                valueA = (a.financials && a.financials.per) || 0;
                valueB = (b.financials && b.financials.per) || 0;
                break;
            case 9: // PBR
                valueA = (a.financials && a.financials.pbr) || 0;
                valueB = (b.financials && b.financials.pbr) || 0;
                break;
            case 10: // ROE
                valueA = (a.financials && a.financials.roe) || 0;
                valueB = (b.financials && b.financials.roe) || 0;
                break;
            case 11: // 배당 기준일
                valueA = (a.dart_info && a.dart_info.dividend_base_date) || '';
                valueB = (b.dart_info && b.dart_info.dividend_base_date) || '';
                break;
            case 12: // 배당 지급일
                valueA = (a.dart_info && a.dart_info.dividend_payment_date) || '';
                valueB = (b.dart_info && b.dart_info.dividend_payment_date) || '';
                break;
            case 13: // 올해 배당 (2026년 배당과 동일)
                valueA = getDividendForYear(a.dividend_history, 2026);
                valueB = getDividendForYear(b.dividend_history, 2026);
                break;
            default:
                return 0;
        }
        
        // 숫자형 데이터인 경우
        if (typeof valueA === 'number' && typeof valueB === 'number') {
            const result = sortDirection === 'asc' ? valueA - valueB : valueB - valueA;
            return result;
        }
        
        // 문자형 데이터인 경우
        const comparison = String(valueA).localeCompare(String(valueB), 'ko');
        return sortDirection === 'asc' ? comparison : -comparison;
    });
    
    console.log('Sorted data length:', sortedData.length);
    console.log('First 3 items after sort:', sortedData.slice(0, 3).map(item => item.name));
    console.log('Original first 3 items:', stockData.slice(0, 3).map(item => item.name));
    
    // 정렬된 데이터로 테이블 다시 표시
    displayStockData(sortedData);
};

function updateSortIndicators() {
    console.log('updateSortIndicators called, sortColumn:', sortColumn);
    
    // 모든 정렬 표시기 초기화
    document.querySelectorAll('.sort-indicator').forEach(indicator => {
        indicator.textContent = '▼';
        indicator.classList.remove('active');
    });
    
    // 현재 정렬 컬럼의 표시기 업데이트
    if (sortColumn >= 0) {
        const sortableHeaders = document.querySelectorAll('th.sortable');
        console.log('Total sortable headers found:', sortableHeaders.length);
        
        // onclick에서 전달된 인덱스로 직접 매핑
        const indexMapping = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13];
        const headerIndex = indexMapping.indexOf(sortColumn);
        
        console.log('Column:', sortColumn, 'Header index:', headerIndex);
        
        if (headerIndex >= 0 && sortableHeaders[headerIndex]) {
            const indicator = sortableHeaders[headerIndex].querySelector('.sort-indicator');
            if (indicator) {
                indicator.textContent = sortDirection === 'asc' ? '▲' : '▼';
                indicator.classList.add('active');
                console.log('Updated indicator to:', sortDirection === 'asc' ? '▲' : '▼');
            }
        }
    }
}

// 포트폴리오 파일 목록 로드
async function loadPortfolioFileList() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/portfolio/list`);
        const result = await response.json();
        
        const select = document.getElementById('portfolioSelect');
        select.innerHTML = '<option value="">포트폴리오 선택</option>';
        
        if (result.status === 'success' && result.portfolios.length > 0) {
            result.portfolios.forEach(portfolio => {
                const option = document.createElement('option');
                option.value = portfolio.filename;
                option.textContent = `${portfolio.name} (${portfolio.saved_at ? new Date(portfolio.saved_at).toLocaleDateString() : '날짜 없음'})`;
                select.appendChild(option);
            });
        } else {
            const option = document.createElement('option');
            option.value = '';
            option.textContent = '저장된 포트폴리오가 없습니다';
            option.disabled = true;
            select.appendChild(option);
        }
        
    } catch (error) {
        console.error('포트폴리오 목록 로드 오류:', error);
    }
}

// 포트폴리오 선택 변경 시
function loadPortfolioList() {
    const select = document.getElementById('portfolioSelect');
    const loadBtn = document.getElementById('loadBtn');
    
    if (select.value) {
        loadBtn.disabled = false;
    } else {
        loadBtn.disabled = true;
    }
}

// PIN 입력 팝업
function showPinDialog() {
    return new Promise((resolve) => {
        const pin = prompt('포트폴리오를 불러오려면 PIN 번호를 입력하세요:');
        resolve(pin);
    });
}