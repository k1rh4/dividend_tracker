"""
네이버 금융에서 한국 주식의 현재가를 가져오는 모듈
"""

import requests
from bs4 import BeautifulSoup
import re
import time
from urllib.parse import urlencode

class NaverStockPriceFetcher:
    def __init__(self):
        self.base_url = "https://finance.naver.com/item/main.naver"
        self.dividend_url = "https://finance.naver.com/item/fchart.naver"
        self.dividend_list_url = "https://finance.naver.com/sise/dividend_list.naver"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def get_stock_price(self, stock_code):
        """
        네이버 금융에서 주식 현재가를 가져옴
        
        Args:
            stock_code (str): 주식 코드 (예: '024110')
            
        Returns:
            dict: {'price': int, 'change': str, 'change_rate': str} 또는 None (실패시)
        """
        try:
            # 네이버 금융 URL 생성
            params = {'code': stock_code}
            url = f"{self.base_url}?{urlencode(params)}"
            
            print(f"Fetching price for {stock_code} from: {url}")
            
            # 요청 보내기
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            # HTML 파싱
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 현재가 찾기 - 네이버 금융 특정 선택자 사용
            price = None
            
            # 방법 1: 네이버 금융 메인 현재가 선택자
            price_elem = soup.select_one('.today .blind')
            if price_elem:
                price_text = price_elem.get_text().strip()
                price = self._parse_price(price_text)
                print(f"Method 1 - found price: {price_text} -> {price}")
            
            # 방법 2: 다른 현재가 선택자
            if not price:
                price_elem = soup.select_one('p.no_today em')
                if price_elem:
                    price_text = price_elem.get_text().strip()
                    price = self._parse_price(price_text)
                    print(f"Method 2 - found price: {price_text} -> {price}")
            
            # 방법 3: 텍스트에서 현재가 패턴 찾기 (단일 매치만)
            if not price:
                price_match = re.search(r'현재가\s*([0-9,]+)(?![0-9,])', response.text)
                if price_match:
                    price = self._parse_price(price_match.group(1))
                    print(f"Method 3 - found price: {price_match.group(1)} -> {price}")
            
            # 방법 4: strong 태그에서 찾기
            if not price:
                strong_elems = soup.find_all('strong')
                for elem in strong_elems:
                    text = elem.get_text().strip()
                    if re.match(r'^[0-9,]+$', text) and len(text) > 3:
                        price = self._parse_price(text)
                        print(f"Method 4 - found price: {text} -> {price}")
                        break
            
            # 등락률 정보 찾기
            change_info = self._get_change_info(soup)
            
            if price:
                return {
                    'price': price,
                    'change': change_info.get('change', ''),
                    'change_rate': change_info.get('change_rate', ''),
                    'status': 'success'
                }
            else:
                print(f"Could not find price for {stock_code}")
                return None
                
        except requests.RequestException as e:
            print(f"Network error fetching {stock_code}: {e}")
            return None
        except Exception as e:
            print(f"Error fetching price for {stock_code}: {e}")
            return None
    
    def _parse_price(self, price_text):
        """가격 텍스트에서 숫자만 추출"""
        try:
            # 쉼표 제거하고 숫자만 추출
            price_str = re.sub(r'[^0-9]', '', price_text)
            if price_str:
                return int(price_str)
        except:
            pass
        return None
    
    def _get_change_info(self, soup):
        """등락 정보 추출"""
        change_info = {'change': '', 'change_rate': ''}
        
        try:
            # 등락 금액 찾기
            change_elem = soup.find('p', class_='no_exday')
            if change_elem:
                change_span = change_elem.find('span', class_='blind')
                if change_span:
                    change_info['change'] = change_span.get_text().strip()
            
            # 등락률 찾기 (다양한 방법 시도)
            rate_patterns = [
                r'등락률\s*([+-]?[0-9.]+%)',
                r'(\+?-?[0-9.]+%)',
            ]
            
            for pattern in rate_patterns:
                match = re.search(pattern, soup.get_text())
                if match:
                    change_info['change_rate'] = match.group(1)
                    break
                    
        except Exception as e:
            print(f"Error parsing change info: {e}")
        
        return change_info
    
    def get_multiple_prices(self, stock_codes):
        """
        여러 주식의 현재가를 한번에 가져옴
        
        Args:
            stock_codes (list): 주식 코드 리스트
            
        Returns:
            dict: {stock_code: price_info, ...}
        """
        results = {}
        
        for code in stock_codes:
            price_info = self.get_stock_price(code)
            if price_info:
                results[code] = price_info
            
            # 요청 간격 (너무 빠르게 요청하면 차단될 수 있음)
            time.sleep(0.5)
        
        return results
    
    def get_dividend_history(self, stock_code):
        """
        네이버 금융에서 배당 히스토리를 가져옴
        
        Args:
            stock_code (str): 주식 코드 (예: '024110')
            
        Returns:
            dict: {year: dividend_per_share, ...} 또는 None (실패시)
        """
        try:
            # 네이버 금융 배당 페이지 URL
            params = {
                'code': stock_code,
                'type': 'c',  # 배당 차트
                'range': '10y'  # 10년치
            }
            url = f"{self.dividend_url}?{urlencode(params)}"
            
            print(f"Fetching dividend history for {stock_code} from: {url}")
            
            # 요청 보내기
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            # HTML 파싱
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 배당 데이터 찾기
            dividend_data = {}
            
            # 방법 1: 테이블에서 배당 정보 찾기
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 3:
                        # 연도와 배당금 정보 추출
                        for i, cell in enumerate(cells):
                            text = cell.get_text().strip()
                            # 연도 패턴 찾기 (2020, 2021, 2022 등)
                            year_match = re.search(r'(20[1-9][0-9])', text)
                            if year_match and i + 1 < len(cells):
                                year = int(year_match.group(1))
                                dividend_cell = cells[i + 1]
                                dividend_text = dividend_cell.get_text().strip()
                                dividend = self._parse_dividend(dividend_text)
                                if dividend is not None and dividend > 0:
                                    dividend_data[year] = dividend
            
            # 방법 2: JavaScript 데이터에서 찾기
            if not dividend_data:
                # 페이지 소스에서 배당 데이터 패턴 찾기
                patterns = [
                    r'배당금.*?([0-9,]+).*?원',
                    r'dividend.*?([0-9,]+)',
                    r'(\d{4}).*?배당.*?([0-9,]+)'
                ]
                
                for pattern in patterns:
                    matches = re.findall(pattern, response.text, re.IGNORECASE)
                    for match in matches:
                        if isinstance(match, tuple) and len(match) == 2:
                            try:
                                year = int(match[0])
                                dividend = self._parse_dividend(match[1])
                                if 2020 <= year <= 2026 and dividend and dividend > 0:
                                    dividend_data[year] = dividend
                            except:
                                continue
            
            # 방법 3: 다른 네이버 금융 페이지에서 배당 정보 가져오기
            if not dividend_data:
                dividend_data = self._get_dividend_from_main_page(stock_code)
            
            # 최근 3년간만 필터링
            current_year = 2026
            filtered_data = {}
            for year in range(current_year - 3, current_year):
                if year in dividend_data:
                    filtered_data[year] = dividend_data[year]
            
            print(f"Dividend history for {stock_code}: {filtered_data}")
            return filtered_data if filtered_data else None
            
        except Exception as e:
            print(f"Error fetching dividend history for {stock_code}: {e}")
            return None
    
    def _parse_dividend(self, dividend_text):
        """배당금 텍스트에서 숫자만 추출"""
        try:
            # 쉼표 제거하고 숫자만 추출
            dividend_str = re.sub(r'[^0-9]', '', str(dividend_text))
            if dividend_str:
                return int(dividend_str)
        except:
            pass
        return None
    
    def _get_dividend_from_main_page(self, stock_code):
        """메인 페이지에서 최근 배당 정보 추출"""
        try:
            params = {'code': stock_code}
            url = f"{self.base_url}?{urlencode(params)}"
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            dividend_data = {}
            
            # 배당 관련 텍스트 패턴 찾기
            text_content = soup.get_text()
            
            # 패턴들 시도
            patterns = [
                r'(\d{4})년.*?배당.*?([0-9,]+)원',
                r'배당.*?(\d{4}).*?([0-9,]+)',
                r'주당.*?배당.*?([0-9,]+)'
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, text_content)
                for match in matches:
                    if isinstance(match, tuple) and len(match) == 2:
                        try:
                            year = int(match[0])
                            dividend = self._parse_dividend(match[1])
                            if 2020 <= year <= 2026 and dividend:
                                dividend_data[year] = dividend
                        except:
                            continue
                    elif isinstance(match, str):
                        dividend = self._parse_dividend(match)
                        if dividend:
                            # 최근 연도로 가정
                            dividend_data[2025] = dividend
            
            return dividend_data
            
        except Exception as e:
            print(f"Error getting dividend from main page for {stock_code}: {e}")
            return {}
    
    def get_dividend_history_from_list(self, stock_code):
        """
        네이버 금융 배당 리스트에서 배당 히스토리를 가져옴
        
        Args:
            stock_code (str): 주식 코드 (예: '024110')
            
        Returns:
            dict: {year: dividend_per_share, ...} 최근 3년간 배당 데이터
        """
        try:
            dividend_data = {}
            current_year = 2026
            
            # 최근 3년간 각 연도별로 조회
            for year in range(current_year - 3, current_year):
                try:
                    print(f"Fetching dividend data for {stock_code} in {year}...")
                    
                    # 연도별 배당 리스트 페이지 조회
                    params = {
                        'year': str(year)
                    }
                    url = f"{self.dividend_list_url}?{urlencode(params)}"
                    
                    response = self.session.get(url, timeout=15)
                    response.raise_for_status()
                    
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # 테이블에서 해당 종목의 배당 정보 찾기
                    tables = soup.find_all('table')
                    
                    for table in tables:
                        rows = table.find_all('tr')
                        for row in rows:
                            cells = row.find_all(['td', 'th'])
                            if len(cells) >= 4:
                                # 종목코드나 종목명으로 매칭
                                for i, cell in enumerate(cells):
                                    cell_text = cell.get_text().strip()
                                    
                                    # 종목코드 매칭
                                    if stock_code in cell_text:
                                        # 배당금 정보 찾기 (보통 뒤쪽 셀에 있음)
                                        for j in range(i + 1, min(i + 4, len(cells))):
                                            dividend_text = cells[j].get_text().strip()
                                            dividend = self._parse_dividend(dividend_text)
                                            if dividend and dividend > 0:
                                                dividend_data[year] = dividend
                                                print(f"Found {year} dividend for {stock_code}: {dividend}")
                                                break
                                        break
                    
                    time.sleep(0.5)  # 요청 간격
                    
                except Exception as e:
                    print(f"Error fetching {year} dividend for {stock_code}: {e}")
                    continue
            
            # 결과가 없으면 다른 방법으로 시도
            if not dividend_data:
                dividend_data = self._get_dividend_from_search(stock_code)
            
            print(f"Final dividend history for {stock_code}: {dividend_data}")
            return dividend_data if dividend_data else None
            
        except Exception as e:
            print(f"Error in get_dividend_history_from_list for {stock_code}: {e}")
            return None
    
    def _get_dividend_from_search(self, stock_code):
        """검색을 통해 배당 정보 가져오기"""
        try:
            # 네이버 금융에서 해당 종목 검색 후 배당 정보 추출
            search_url = "https://finance.naver.com/search/searchList.naver"
            params = {
                'query': stock_code
            }
            
            response = self.session.get(search_url, params=params, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 검색 결과에서 해당 종목 링크 찾기
            links = soup.find_all('a', href=True)
            stock_link = None
            
            for link in links:
                href = link.get('href', '')
                if 'item/main.naver' in href and stock_code in href:
                    stock_link = href
                    break
            
            if stock_link:
                # 종목 상세 페이지에서 배당 정보 추출
                if not stock_link.startswith('http'):
                    stock_link = 'https://finance.naver.com' + stock_link
                
                response = self.session.get(stock_link, timeout=10)
                soup = BeautifulSoup(response.text, 'html.parser')
                
                return self._extract_dividend_from_page(soup)
            
            return {}
            
        except Exception as e:
            print(f"Error in _get_dividend_from_search for {stock_code}: {e}")
            return {}
    
    def _extract_dividend_from_page(self, soup):
        """페이지에서 배당 정보 추출"""
        dividend_data = {}
        
        try:
            # 배당 관련 텍스트 패턴들
            text_content = soup.get_text()
            
            patterns = [
                r'(\d{4})년\s*배당.*?([0-9,]+)원',
                r'배당.*?(\d{4}).*?([0-9,]+)',
                r'주당\s*배당.*?([0-9,]+)',
                r'배당금.*?([0-9,]+)'
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, text_content)
                for match in matches:
                    if isinstance(match, tuple) and len(match) == 2:
                        try:
                            year = int(match[0])
                            dividend = self._parse_dividend(match[1])
                            if 2020 <= year <= 2026 and dividend and dividend > 0:
                                dividend_data[year] = dividend
                        except:
                            continue
                    elif isinstance(match, str):
                        dividend = self._parse_dividend(match)
                        if dividend and dividend > 0:
                            # 가장 최근 연도로 가정
                            dividend_data[2025] = dividend
            
            # 최근 3년만 필터링
            current_year = 2026
            filtered_data = {}
            for year in range(current_year - 3, current_year):
                if year in dividend_data:
                    filtered_data[year] = dividend_data[year]
            
            return filtered_data
            
        except Exception as e:
            print(f"Error extracting dividend from page: {e}")
            return {}
    
    def get_stock_complete_info(self, stock_code):
        """
        네이버 금융 종목 페이지에서 현재가와 배당 히스토리를 모두 가져옴
        
        Args:
            stock_code (str): 주식 코드 (예: '024110')
            
        Returns:
            dict: {
                'price': int,
                'change': str,
                'change_rate': str,
                'dividend_history': {year: dividend_per_share, ...},
                'status': 'success'
            }
        """
        try:
            # 네이버 금융 종목 페이지 URL
            params = {'code': stock_code}
            url = f"{self.base_url}?{urlencode(params)}"
            
            print(f"Fetching complete info for {stock_code} from: {url}")
            
            # 요청 보내기
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            # HTML 파싱
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 1. 현재가 정보 추출
            price_info = self._extract_current_price(soup, stock_code)
            
            # 2. 배당 히스토리 추출
            dividend_history = self._extract_dividend_history_from_page(soup)
            
            if price_info and price_info.get('price'):
                result = {
                    'price': price_info['price'],
                    'change': price_info.get('change', ''),
                    'change_rate': price_info.get('change_rate', ''),
                    'dividend_history': dividend_history,
                    'status': 'success'
                }
                
                print(f"Complete info for {stock_code}:")
                print(f"  현재가: {result['price']:,}원")
                print(f"  배당 히스토리: {dividend_history}")
                
                return result
            else:
                print(f"Could not extract complete info for {stock_code}")
                return None
                
        except Exception as e:
            print(f"Error fetching complete info for {stock_code}: {e}")
            return None
    
    def _extract_current_price(self, soup, stock_code):
        """종목 페이지에서 현재가 추출"""
        try:
            # 현재가 추출 (기존 로직 재사용)
            price = None
            
            # 방법 1: 네이버 금융 메인 현재가 선택자
            price_elem = soup.select_one('.today .blind')
            if price_elem:
                price_text = price_elem.get_text().strip()
                price = self._parse_price(price_text)
            
            # 방법 2: 다른 현재가 선택자
            if not price:
                price_elem = soup.select_one('p.no_today em')
                if price_elem:
                    price_text = price_elem.get_text().strip()
                    price = self._parse_price(price_text)
            
            # 방법 3: strong 태그에서 찾기
            if not price:
                strong_elems = soup.find_all('strong')
                for elem in strong_elems:
                    text = elem.get_text().strip()
                    if re.match(r'^[0-9,]+$', text) and len(text) > 3:
                        price = self._parse_price(text)
                        break
            
            # 등락 정보 추출
            change_info = self._get_change_info(soup)
            
            if price:
                return {
                    'price': price,
                    'change': change_info.get('change', ''),
                    'change_rate': change_info.get('change_rate', '')
                }
            
            return None
            
        except Exception as e:
            print(f"Error extracting current price: {e}")
            return None
    
    def _extract_dividend_history_from_page(self, soup):
        """종목 페이지에서 배당 히스토리 추출"""
        try:
            dividend_data = {}
            
            # 페이지 전체 텍스트에서 배당 정보 찾기
            page_text = soup.get_text()
            
            # 다양한 배당 패턴들
            patterns = [
                # "2023년 배당 1,960원" 형태
                r'(\d{4})년\s*배당\s*([0-9,]+)\s*원',
                # "배당금 2023 1960" 형태
                r'배당금?\s*(\d{4})\s*([0-9,]+)',
                # "주당 배당금 1,960원 (2023)" 형태
                r'주당\s*배당금?\s*([0-9,]+)\s*원?\s*\((\d{4})\)',
                # "1,960원 배당 2023년" 형태
                r'([0-9,]+)\s*원\s*배당\s*(\d{4})년?',
                # 테이블 형태 "2023 1,960"
                r'(\d{4})\s+([0-9,]+)(?=\s|$)',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, page_text)
                for match in matches:
                    try:
                        if len(match) == 2:
                            # 연도와 배당금 순서 확인
                            if match[0].isdigit() and len(match[0]) == 4:
                                year = int(match[0])
                                dividend = self._parse_dividend(match[1])
                            elif match[1].isdigit() and len(match[1]) == 4:
                                year = int(match[1])
                                dividend = self._parse_dividend(match[0])
                            else:
                                continue
                                
                            # 유효한 연도와 배당금인지 확인
                            if 2020 <= year <= 2026 and dividend and dividend > 0:
                                dividend_data[year] = dividend
                                print(f"  Found dividend: {year}년 {dividend:,}원")
                    except:
                        continue
            
            # 테이블에서도 찾기
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        for i in range(len(cells) - 1):
                            cell1 = cells[i].get_text().strip()
                            cell2 = cells[i + 1].get_text().strip()
                            
                            # 연도와 배당금 패턴 매칭
                            year_match = re.search(r'(20[1-9][0-9])', cell1)
                            if year_match:
                                dividend = self._parse_dividend(cell2)
                                if dividend and dividend > 0:
                                    year = int(year_match.group(1))
                                    if 2020 <= year <= 2026:
                                        dividend_data[year] = dividend
                                        print(f"  Found table dividend: {year}년 {dividend:,}원")
            
            # 최근 3년간만 필터링
            current_year = 2026
            filtered_data = {}
            for year in range(current_year - 3, current_year):
                if year in dividend_data:
                    filtered_data[year] = dividend_data[year]
            
            return filtered_data
            
        except Exception as e:
            print(f"Error extracting dividend history: {e}")
            return {}

def test_fetcher():
    """테스트 함수"""
    fetcher = NaverStockPriceFetcher()
    
    # 테스트할 주식 코드들
    test_codes = [
        '024110',  # 기업은행
        '005930',  # 삼성전자
        '000660',  # SK하이닉스
    ]
    
    print("=== 네이버 금융 주가 테스트 ===")
    
    for code in test_codes:
        print(f"\n주식코드: {code}")
        result = fetcher.get_stock_price(code)
        
        if result:
            print(f"현재가: {result['price']:,}원")
            print(f"등락: {result['change']}")
            print(f"등락률: {result['change_rate']}")
        else:
            print("가격 정보를 가져올 수 없습니다.")
    
    # 다중 조회 테스트
    print(f"\n=== 다중 조회 테스트 ===")
    multiple_results = fetcher.get_multiple_prices(test_codes)
    
    for code, info in multiple_results.items():
        print(f"{code}: {info['price']:,}원")
    
    # 통합 정보 테스트 (현재가 + 배당 히스토리)
    print(f"\n=== 통합 정보 테스트 (현재가 + 배당 히스토리) ===")
    for code in test_codes:
        print(f"\n=== {code} 통합 정보 ===")
        complete_info = fetcher.get_stock_complete_info(code)
        
        if complete_info:
            print(f"현재가: {complete_info['price']:,}원")
            print(f"등락: {complete_info['change']}")
            print(f"등락률: {complete_info['change_rate']}")
            print("배당 히스토리:")
            
            dividend_history = complete_info['dividend_history']
            if dividend_history:
                for year, dividend in sorted(dividend_history.items()):
                    print(f"  {year}년: {dividend:,}원")
                    
                # 2025년 기준 연배당률 계산
                if 2025 in dividend_history:
                    dividend_yield = (dividend_history[2025] / complete_info['price']) * 100
                    print(f"연배당률 (2025년 기준): {dividend_yield:.2f}%")
            else:
                print("  배당 정보 없음")
        else:
            print("정보를 가져올 수 없습니다.")
        
        time.sleep(1)  # 요청 간격

if __name__ == "__main__":
    test_fetcher()