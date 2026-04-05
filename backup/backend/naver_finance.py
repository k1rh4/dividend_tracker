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

if __name__ == "__main__":
    test_fetcher()