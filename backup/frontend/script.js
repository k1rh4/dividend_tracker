let stockData = {};  // 서버에서 받은 각 종목의 데이터
let quantities = {};  // 사용자가 입력한 수량

// 페이지 로드 시 자동으로 기본 종목 데이터 불러오기
document.addEventListener('DOMContentLoaded', () => {
    loadDefaultStocks();
});

// 기본 종목 데이터 불러오기
async function loadDefaultStocks() {
    // 로딩 표시
    document.getElementById('loading').classList.add('active');
    
    try {
        const response = await fetch('/api/default_portfolio');
        const data = await response.json();
        
        if (data.status === 'success') {
            // 데이터 저장
            data.data.forEach(stock => {
                stockData[stock.name] = stock;
            });
            
            // 종목 입력 인터페이스 표시
            displayStockInputs();
            document.getElementById('portfolio-section').style.display = 'block';
        } else {
            alert('데이터를 불러올 수 없습니다: ' + data.message);
        }
    } catch (error) {
        alert('서버 연결 오류: ' + error.message);
    } finally {
        document.getElementById('loading').classList.remove('active');
    }
}

// 종목 입력 인터페이스 생성
function displayStockInputs() {
    const container = document.getElementById('stock-list');
    container.innerHTML = '';
    
    Object.keys(stockData).forEach(stockName => {
        const stock = stockData[stockName];
        if (stock && !stock.error) {
            const div = document.createElement('div');
            div.className = 'stock-input-row';
            
            // 배당 요약 데이터 가져오기
            const summary = stock.dividend_summary || {};
            const year3 = summary.year_3_ago || {dividend: 0, status: '미정'};
            const year2 = summary.year_2_ago || {dividend: 0, status: '미정'};
            const year1 = summary.year_1_ago || {dividend: 0, status: '미정'};
            const yearCurrent = summary.current_year || {dividend: 0, status: '미정'};
            
            // 2025년 배당금을 기준으로 연배당률 계산 (작년 배당금 기준)
            const year2025Dividend = year1.dividend; // year1이 2025년 배당 (작년)
            const dividendYield = (year2025Dividend && year2025Dividend > 0 && stock.current_price > 0) ? 
                ((year2025Dividend / stock.current_price) * 100).toFixed(2) + '%' : 
                '0.00%';
            
            // PER, PBR, ROE 표시 (안전한 toFixed 호출)
            const perValue = (stock.per !== 'N/A' && stock.per !== null && stock.per !== undefined) ? Number(stock.per).toFixed(1) : 'N/A';
            const pbrValue = (stock.pbr !== 'N/A' && stock.pbr !== null && stock.pbr !== undefined) ? Number(stock.pbr).toFixed(1) : 'N/A';
            const roeValue = (stock.roe !== 'N/A' && stock.roe !== null && stock.roe !== undefined) ? Number(stock.roe).toFixed(1) : 'N/A';
            
            // 배당 일정 정보
            const divDates = stock.dividend_dates || {};
            const exDate = divDates.ex === '공시전' ? '공시전' : (divDates.ex || '미정');
            const baseDate = divDates.base === '공시전' ? '공시전' : (divDates.base || '미정');
            const paymentDate = divDates.payment === '공시전' ? '공시전' : (divDates.payment || '미정');
            
            div.innerHTML = `
                <div class="stock-name">${stockName}</div>
                <div class="current-price">₩${stock.current_price.toLocaleString()}</div>
                <div>
                    <input type="number" 
                           class="quantity-input" 
                           id="qty-${stockName}" 
                           placeholder="0" 
                           min="0" 
                           value="${quantities[stockName] || ''}"
                           oninput="updateQuantity('${stockName}', this.value)"
                           style="width: 70px; text-align: center;">
                </div>
                <div class="dividend-info" title="${year3.status}">${year3.dividend ? '₩' + year3.dividend.toLocaleString() : '-'}</div>
                <div class="dividend-info" title="${year2.status}">${year2.dividend ? '₩' + year2.dividend.toLocaleString() : '-'}</div>
                <div class="dividend-info" title="${year1.status}">${year1.dividend ? '₩' + year1.dividend.toLocaleString() : '-'}</div>
                <div class="dividend-info" title="${yearCurrent.status}" style="color: ${yearCurrent.status === '공시완료' ? '#48bb78' : (yearCurrent.status === '고시전' ? '#ff6b6b' : '#999')};">
                    ${yearCurrent.dividend && yearCurrent.dividend > 0 ? '₩' + yearCurrent.dividend.toLocaleString() : yearCurrent.status}
                </div>
                <div class="dividend-info">${dividendYield}</div>
                <div class="dividend-info" style="font-size: 0.8em;">${perValue}</div>
                <div class="dividend-info" style="font-size: 0.8em;">${pbrValue}</div>
                <div class="dividend-info" style="font-size: 0.8em;">${roeValue}%</div>
                <div class="dividend-info" style="font-size: 0.8em;">${exDate === '공시전' || exDate === '미정' ? exDate : exDate.substring(5)}</div>
                <div class="dividend-info" style="font-size: 0.8em;">${baseDate === '공시전' || baseDate === '미정' ? baseDate : baseDate.substring(5)}</div>
                <div class="dividend-info" style="font-size: 0.8em;">${paymentDate === '공시전' || paymentDate === '미정' ? paymentDate : paymentDate.substring(5)}</div>
                <div>
                    <button class="refresh-btn" onclick="refreshStock('${stockName}')">새로고침</button>
                </div>
                <div class="calculated-dividend" id="dividend-${stockName}" style="text-align: right; font-weight: bold; color: #48bb78;">
                    ${quantities[stockName] ? '₩' + (year2026Dividend * quantities[stockName]).toLocaleString() : '₩0'}
                </div>
            `;
            container.appendChild(div);
        } else if (stock && stock.error) {
            const div = document.createElement('div');
            div.className = 'error-message';
            div.textContent = `${stockName}: ${stock.error}`;
            container.appendChild(div);
        }
    });
    
    updateTotals();
}

// 개별 종목 데이터 새로고침
async function refreshStock(stockName) {
    try {
        const button = document.querySelector(`button[onclick="refreshStock('${stockName}')"]`);
        button.disabled = true;
        button.textContent = '새로고침중...';
        
        const response = await fetch('/api/refresh_stock', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                stock_name: stockName
            })
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            // 새 데이터로 stockData 업데이트
            stockData[stockName] = data.data;
            
            // UI 새로고침
            displayStockInputs();
            
            // 수량이 입력된 종목이 있으면 상세 결과도 업데이트
            if (Object.keys(quantities).length > 0) {
                updateDetailedResults();
            }
            
            alert(`${stockName} 데이터가 새로고침되었습니다.`);
        } else {
            alert(`${stockName} 새로고침 실패: ${data.message}`);
        }
    } catch (error) {
        alert(`새로고침 오류: ${error.message}`);
    } finally {
        const button = document.querySelector(`button[onclick="refreshStock('${stockName}')"]`);
        if (button) {
            button.disabled = false;
            button.textContent = '새로고침';
        }
    }
}

// 수량 업데이트 및 실시간 계산
function updateQuantity(stockName, value) {
    const qty = parseInt(value) || 0;
    
    if (qty > 0) {
        quantities[stockName] = qty;
    } else {
        delete quantities[stockName];
    }
    
    // 해당 종목의 배당금 업데이트
    const stock = stockData[stockName];
    if (stock && !stock.error) {
        // 2026년(올해) 배당금 기준으로 계산
        const summary = stock.dividend_summary || {};
        const currentYearData = summary.current_year || {dividend: 0, status: '미정'};
        const year2026Dividend = currentYearData.dividend;
        
        const dividendElement = document.getElementById(`dividend-${stockName}`);
        if (currentYearData.status === '고시전' || !year2026Dividend || year2026Dividend <= 0) {
            dividendElement.textContent = '고시전';
            dividendElement.style.color = '#ff6b6b';
        } else {
            const myDividend = qty * year2026Dividend;
            dividendElement.textContent = '₩' + myDividend.toLocaleString();
            dividendElement.style.color = '#48bb78';
        }
    }
    
    updateTotals();
    
    // 상세 결과 업데이트 (수량이 입력된 종목이 있을 때만)
    if (Object.keys(quantities).length > 0) {
        updateDetailedResults();
    } else {
        document.getElementById('results').style.display = 'none';
    }
}

// 합계 업데이트
function updateTotals() {
    let totalValue = 0;
    let totalDividend = 0;
    let validStocks = 0;
    
    // 연도별 배당금 합산
    let total2023 = 0;
    let total2024 = 0;
    let total2025 = 0;
    let total2026 = 0;
    
    Object.keys(quantities).forEach(stockName => {
        const stock = stockData[stockName];
        const quantity = quantities[stockName];
        
        if (stock && !stock.error && quantity > 0) {
            totalValue += stock.current_price * quantity;
            
            // 연도별 배당금 계산
            const summary = stock.dividend_summary || {};
            const year3Dividend = summary.year_3_ago ? summary.year_3_ago.dividend : 0; // 2023년
            const year2Dividend = summary.year_2_ago ? summary.year_2_ago.dividend : 0; // 2024년
            const year1Dividend = summary.year_1_ago ? summary.year_1_ago.dividend : 0; // 2025년
            const currentYearData = summary.current_year || {dividend: 0, status: '미정'}; // 2026년
            const year0Dividend = (currentYearData.status === '고시전') ? 0 : (currentYearData.dividend || 0);
            
            total2023 += year3Dividend * quantity;
            total2024 += year2Dividend * quantity;
            total2025 += year1Dividend * quantity;
            
            // 2026년 배당금 - 고시전인 경우 합계에서 제외
            if (currentYearData.status !== '고시전') {
                total2026 += year0Dividend * quantity;
                totalDividend += year0Dividend * quantity;
            }
            validStocks++;
        }
    });
    
    if (validStocks > 0) {
        document.getElementById('totals-row').style.display = 'block';
        document.getElementById('total-value').textContent = '₩' + totalValue.toLocaleString();
        document.getElementById('total-dividend').textContent = '₩' + totalDividend.toLocaleString();
        
        // 연도별 배당금 합산 표시
        document.getElementById('total-2023').textContent = total2023 > 0 ? '₩' + total2023.toLocaleString() : '-';
        document.getElementById('total-2024').textContent = total2024 > 0 ? '₩' + total2024.toLocaleString() : '-';
        document.getElementById('total-2025').textContent = total2025 > 0 ? '₩' + total2025.toLocaleString() : '-';
        
        // 2026년은 고시전인 종목이 있는지 확인
        let hasUnannouncedStock = false;
        Object.keys(quantities).forEach(stockName => {
            const stock = stockData[stockName];
            if (stock && !stock.error) {
                const summary = stock.dividend_summary || {};
                const currentYearData = summary.current_year || {dividend: 0, status: '미정'};
                if (currentYearData.status === '고시전') {
                    hasUnannouncedStock = true;
                }
            }
        });
        
        if (hasUnannouncedStock && total2026 === 0) {
            document.getElementById('total-2026').textContent = '고시전';
            document.getElementById('total-2026').style.color = '#ff6b6b';
        } else {
            document.getElementById('total-2026').textContent = total2026 > 0 ? '₩' + total2026.toLocaleString() : '-';
            document.getElementById('total-2026').style.color = '#90cdf4';
        }
        
        const avgYield = totalValue > 0 ? ((totalDividend / totalValue) * 100).toFixed(2) : 0;
        document.getElementById('avg-yield').textContent = avgYield + '%';
    } else {
        document.getElementById('totals-row').style.display = 'none';
    }
}

// 상세 결과 업데이트
function updateDetailedResults() {
    const container = document.getElementById('results-container');
    container.innerHTML = '';
    
    // 연도별 총합 계산용
    let yearlyTotals = {};
    let totalCurrentValue = 0;
    
    // 각 종목별 카드 생성 (수량이 입력된 종목만)
    Object.keys(quantities).forEach(stockName => {
        const stock = stockData[stockName];
        const quantity = quantities[stockName];
        
        if (!stock || stock.error || quantity <= 0) return;
        
        totalCurrentValue += stock.current_price * quantity;
        
        const stockCard = document.createElement('div');
        stockCard.className = 'stock-card';
        
        // 배당 히스토리를 연도별로 계산
        let dividendTableRows = '';
        if (stock.dividend_history && stock.dividend_history.length > 0) {
            stock.dividend_history.forEach(yearData => {
                const myDividend = yearData.dividend_per_share * quantity;
                const yieldPercent = ((yearData.dividend_per_share / stock.current_price) * 100).toFixed(2);
                
                // 연도별 총합에 추가
                if (!yearlyTotals[yearData.year]) {
                    yearlyTotals[yearData.year] = 0;
                }
                yearlyTotals[yearData.year] += myDividend;
                
                dividendTableRows += `
                    <tr>
                        <td>${yearData.year}</td>
                        <td>₩${yearData.dividend_per_share.toLocaleString()}</td>
                        <td>${yieldPercent}%</td>
                        <td style="font-weight: bold; color: #48bb78;">₩${myDividend.toLocaleString()}</td>
                        <td>${yearData.payment_dates.join(', ')}</td>
                    </tr>
                `;
            });
        } else {
            dividendTableRows = '<tr><td colspan="5" style="text-align: center; color: #999;">배당 정보가 없습니다</td></tr>';
        }
        
        stockCard.innerHTML = `
            <div class="stock-header">
                <div>
                    <span class="stock-name-header">${stockName}</span>
                    <span class="stock-code">(${stock.code})</span>
                </div>
                <div>
                    <span style="font-size: 1.2em; color: #666;">보유: ${quantity.toLocaleString()}주</span>
                </div>
            </div>
            
            <div class="stock-metrics">
                <div class="metric">
                    <div class="metric-label">현재가</div>
                    <div class="metric-value">₩${stock.current_price.toLocaleString()}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">평가금액</div>
                    <div class="metric-value">₩${(stock.current_price * quantity).toLocaleString()}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">연 배당수익률</div>
                    <div class="metric-value">${stock.dividend_yield}%</div>
                </div>
                <div class="metric">
                    <div class="metric-label">PER</div>
                    <div class="metric-value">${stock.per !== 'N/A' ? stock.per.toFixed(2) : 'N/A'}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">PBR</div>
                    <div class="metric-value">${stock.pbr !== 'N/A' ? stock.pbr.toFixed(2) : 'N/A'}</div>
                </div>
            </div>
            
            <div class="dividend-table">
                <h3 style="padding: 15px; background: #f7fafc; margin: 0;">연도별 배당 정보</h3>
                <table>
                    <thead>
                        <tr>
                            <th>연도</th>
                            <th>1주당 배당금</th>
                            <th>배당수익률</th>
                            <th>내 배당금</th>
                            <th>지급일</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${dividendTableRows}
                    </tbody>
                </table>
            </div>
            
            <div class="dividend-table" style="margin-top: 15px;">
                <h3 style="padding: 15px; background: #f7fafc; margin: 0;">작년 배당 주요일정</h3>
                <table>
                    <thead>
                        <tr>
                            <th>배당기준일</th>
                            <th>배당락일</th>
                            <th>배당지급일</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>${stock.dividend_dates ? stock.dividend_dates.base : '미정'}</td>
                            <td>${stock.dividend_dates ? stock.dividend_dates.ex : '미정'}</td>
                            <td>${stock.dividend_dates ? stock.dividend_dates.payment : '미정'}</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        `;
        
        container.appendChild(stockCard);
    });
    
    // 연도별 총합 카드 추가
    if (Object.keys(yearlyTotals).length > 0 && totalCurrentValue > 0) {
        const summaryCard = document.createElement('div');
        summaryCard.className = 'summary-card';
        
        // 연도별 총합 테이블 생성
        const years = Object.keys(yearlyTotals).sort();
        const yearlyTableRows = years.map(year => `
            <tr>
                <td style="color: white; font-weight: bold;">${year}년</td>
                <td style="color: white; font-weight: bold;">₩${yearlyTotals[year].toLocaleString()}</td>
                <td style="color: white;">${((yearlyTotals[year] / totalCurrentValue) * 100).toFixed(2)}%</td>
            </tr>
        `).join('');
        
        // 평균 계산
        const avgDividend = years.length > 0 ? 
            Object.values(yearlyTotals).reduce((a, b) => a + b, 0) / years.length : 0;
        
        summaryCard.innerHTML = `
            <h2 style="margin-bottom: 20px;">📊 포트폴리오 요약</h2>
            
            <div class="stock-metrics">
                <div class="metric" style="background: rgba(255,255,255,0.2);">
                    <div class="metric-label" style="color: rgba(255,255,255,0.9);">전체 평가금액</div>
                    <div class="metric-value" style="color: white;">₩${totalCurrentValue.toLocaleString()}</div>
                </div>
                <div class="metric" style="background: rgba(255,255,255,0.2);">
                    <div class="metric-label" style="color: rgba(255,255,255,0.9);">평균 연간 배당금</div>
                    <div class="metric-value" style="color: white;">₩${Math.round(avgDividend).toLocaleString()}</div>
                </div>
                <div class="metric" style="background: rgba(255,255,255,0.2);">
                    <div class="metric-label" style="color: rgba(255,255,255,0.9);">평균 배당수익률</div>
                    <div class="metric-value" style="color: white;">${((avgDividend / totalCurrentValue) * 100).toFixed(2)}%</div>
                </div>
            </div>
            
            <div class="dividend-table" style="margin-top: 20px;">
                <h3 style="padding: 15px; background: rgba(255,255,255,0.1); margin: 0; color: white;">연도별 총 배당금</h3>
                <table>
                    <thead>
                        <tr>
                            <th style="background: rgba(255,255,255,0.2);">연도</th>
                            <th style="background: rgba(255,255,255,0.2);">총 배당금</th>
                            <th style="background: rgba(255,255,255,0.2);">배당수익률</th>
                        </tr>
                    </thead>
                    <tbody style="background: rgba(255,255,255,0.1);">
                        ${yearlyTableRows}
                    </tbody>
                </table>
            </div>
        `;
        
        container.insertBefore(summaryCard, container.firstChild);
    }
    
    document.getElementById('results').style.display = 'block';
}