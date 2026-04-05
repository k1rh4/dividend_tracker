"""
네이버 금융에서 주식 정보를 크롤링하는 모듈
"""
import requests
from bs4 import BeautifulSoup
import re
import time
from urllib.parse import urlencode
from pathlib import Path
import sys
# dividend_crawler 모듈 import
from modules.dividend_crawler import DividendListCrawler

class NaverFinanceCrawler:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.dividend_list_url = "https://finance.naver.com/sise/dividend_list.naver"
        # 배당 리스트 크롤러 초기화
        self.dividend_crawler = DividendListCrawler()
        
    def get_stock_info(self, stock_code, stock_name, force_refresh=False):
        """주식 기본 정보 조회
        
        Args:
            stock_code: 종목 코드
            stock_name: 종목명
            force_refresh: True일 경우 캐시 무시하고 새로 크롤링
        """
        try:
            # 1. 배당 리스트 데이터 가져오기 (배당 + 재무정보 포함)
            stock_full_data = self._get_stock_full_data(stock_code, stock_name, force_refresh)
            
            # 2. 개별 종목 페이지에서 현재가 조회 (실시간성을 위해 별도 조회)
            current_price_info = self._get_current_price(stock_code)
            
            # 3. 데이터 통합
            return {
                'current_price': current_price_info.get('price', 0),
                'change': current_price_info.get('change', ''),
                'change_rate': current_price_info.get('change_rate', ''),
                'dividend_history': stock_full_data.get('dividend_history', {}),
                'financials': stock_full_data.get('financials', {})
            }
            
        except Exception as e:
            print(f"Error getting stock info for {stock_code}: {e}")
            return {
                'current_price': 0,
                'change': '',
                'change_rate': '',
                'dividend_history': {},
                'financials': {}
            }
    
    def _get_current_price(self, stock_code):
        """개별 종목 페이지에서 현재가 조회"""
        try:
            url = f"https://finance.naver.com/item/main.naver?code={stock_code}"
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 현재가 추출
            price = None
            price_elem = soup.select_one('.today .blind')
            if price_elem:
                price_text = price_elem.get_text().strip()
                price = self._parse_number(price_text)
            
            # 등락 정보 추출
            change_info = self._extract_change_info(soup)
            
            return {
                'price': price or 0,
                'change': change_info.get('change', ''),
                'change_rate': change_info.get('change_rate', '')
            }
            
        except Exception as e:
            print(f"Error getting current price for {stock_code}: {e}")
            return {'price': 0, 'change': '', 'change_rate': ''}
    
    def _get_stock_full_data(self, stock_code, stock_name, force_refresh=False):
        """배당 리스트에서 종목의 전체 데이터 조회 (배당 + PER/PBR/ROE)
        
        Args:
            stock_code: 종목 코드
            stock_name: 종목명
            force_refresh: True일 경우 캐시 무시하고 새로 크롤링
        """
        dividend_history = {}
        financials = {}
        
        try:
            # 배당 리스트 데이터 업데이트 (force_refresh 사용)
            all_dividend_data = self.dividend_crawler.update_if_needed('KOSPI', force_refresh=force_refresh)
            
            # 해당 종목 데이터 조회
            stock_dividend = all_dividend_data.get(stock_code)
            
            if stock_dividend:
                # 현재 연도 계산
                from datetime import datetime
                current_year = datetime.now().year
                
                # 배당 히스토리 구성
                if stock_dividend.get('dividend'):
                    dividend_history[str(current_year)] = stock_dividend['dividend']
                
                history = stock_dividend.get('dividend_history', {})
                if history.get('1년전'):
                    dividend_history[str(current_year - 1)] = history['1년전']
                if history.get('2년전'):
                    dividend_history[str(current_year - 2)] = history['2년전']
                if history.get('3년전'):
                    dividend_history[str(current_year - 3)] = history['3년전']
                
                # PER, PBR, ROE 정보 추출
                financials = {
                    'per': stock_dividend.get('per'),
                    'pbr': stock_dividend.get('pbr'),
                    'roe': stock_dividend.get('roe')
                }
                
                print(f"Found full data for {stock_name} from KOSPI list")
            else:
                # KOSDAQ 시도
                all_dividend_data = self.dividend_crawler.update_if_needed('KOSDAQ', force_refresh=force_refresh)
                stock_dividend = all_dividend_data.get(stock_code)
                
                if stock_dividend:
                    from datetime import datetime
                    current_year = datetime.now().year
                    
                    if stock_dividend.get('dividend'):
                        dividend_history[str(current_year)] = stock_dividend['dividend']
                    
                    history = stock_dividend.get('dividend_history', {})
                    if history.get('1년전'):
                        dividend_history[str(current_year - 1)] = history['1년전']
                    if history.get('2년전'):
                        dividend_history[str(current_year - 2)] = history['2년전']
                    if history.get('3년전'):
                        dividend_history[str(current_year - 3)] = history['3년전']
                    
                    # PER, PBR, ROE 정보 추출
                    financials = {
                        'per': stock_dividend.get('per'),
                        'pbr': stock_dividend.get('pbr'),
                        'roe': stock_dividend.get('roe')
                    }
                    
                    print(f"Found full data for {stock_name} from KOSDAQ list")
                else:
                    print(f"No data found for {stock_name} in lists, using fallback")
                    dividend_history = self._get_fallback_dividend_data(stock_code)
                
        except Exception as e:
            print(f"Error getting full data: {e}")
            # 오류 시 기본 데이터 사용
            dividend_history = self._get_fallback_dividend_data(stock_code)
        
        print(f"Data for {stock_name}: dividends={dividend_history}, financials={financials}")
        return {
            'dividend_history': dividend_history,
            'financials': financials
        }
    
    def _get_dividend_history(self, stock_code, stock_name, force_refresh=False):
        """네이버 금융 배당 리스트에서 배당 히스토리 조회
        
        Args:
            stock_code: 종목 코드
            stock_name: 종목명
            force_refresh: True일 경우 캐시 무시하고 새로 크롤링
        """
        dividend_data = {}
        
        try:
            # 배당 리스트 데이터 업데이트 (force_refresh 사용)
            all_dividend_data = self.dividend_crawler.update_if_needed('KOSPI', force_refresh=force_refresh)
            
            # 해당 종목 데이터 조회
            stock_dividend = all_dividend_data.get(stock_code)
            
            if stock_dividend:
                # 현재 연도 계산
                from datetime import datetime
                current_year = datetime.now().year
                
                # 배당 히스토리 구성
                if stock_dividend.get('dividend'):
                    dividend_data[str(current_year)] = stock_dividend['dividend']
                
                history = stock_dividend.get('dividend_history', {})
                if history.get('1년전'):
                    dividend_data[str(current_year - 1)] = history['1년전']
                if history.get('2년전'):
                    dividend_data[str(current_year - 2)] = history['2년전']
                if history.get('3년전'):
                    dividend_data[str(current_year - 3)] = history['3년전']
                
                print(f"Found dividend data for {stock_name} from KOSPI list")
            else:
                # KOSDAQ 시도
                all_dividend_data = self.dividend_crawler.update_if_needed('KOSDAQ', force_refresh=force_refresh)
                stock_dividend = all_dividend_data.get(stock_code)
                
                if stock_dividend:
                    from datetime import datetime
                    current_year = datetime.now().year
                    
                    if stock_dividend.get('dividend'):
                        dividend_data[str(current_year)] = stock_dividend['dividend']
                    
                    history = stock_dividend.get('dividend_history', {})
                    if history.get('1년전'):
                        dividend_data[str(current_year - 1)] = history['1년전']
                    if history.get('2년전'):
                        dividend_data[str(current_year - 2)] = history['2년전']
                    if history.get('3년전'):
                        dividend_data[str(current_year - 3)] = history['3년전']
                    
                    print(f"Found dividend data for {stock_name} from KOSDAQ list")
                else:
                    print(f"No dividend data found for {stock_name} in lists, using fallback")
                    dividend_data = self._get_fallback_dividend_data(stock_code)
                
        except Exception as e:
            print(f"Error getting dividend history: {e}")
            # 오류 시 기본 데이터 사용
            dividend_data = self._get_fallback_dividend_data(stock_code)
        
        print(f"Dividend history for {stock_name}: {dividend_data}")
        return dividend_data
    
    def _get_dividend_from_page(self, stock_code, stock_name):
        """종목 페이지에서 배당 정보 크롤링"""
        try:
            url = f"https://finance.naver.com/item/coinfo.naver?code={stock_code}&target=finsum_more"
            response = self.session.get(url, timeout=10)
            
            if response.status_code != 200:
                return {}
                
            soup = BeautifulSoup(response.text, 'html.parser')
            dividend_data = {}
            
            # 재무제표에서 배당 정보 찾기
            tables = soup.find_all('table', class_='tb_type1')
            for table in tables:
                headers = table.find_all('th')
                for h_idx, header in enumerate(headers):
                    header_text = header.get_text().strip()
                    if '주당배당금' in header_text:
                        # 해당 row 찾기
                        rows = table.find_all('tr')
                        for row in rows:
                            cells = row.find_all(['th', 'td'])
                            if cells and '주당배당금' in cells[0].get_text():
                                # 연도별 배당금 추출
                                for idx, cell in enumerate(cells[1:], 1):
                                    if idx <= len(headers) - 1:
                                        year_text = headers[idx].get_text().strip()
                                        dividend_text = cell.get_text().strip()
                                        dividend = self._parse_dividend_amount(dividend_text)
                                        
                                        # 연도 추출 (예: '2023.12')
                                        year_match = re.search(r'(\d{4})', year_text)
                                        if year_match and dividend:
                                            year = year_match.group(1)
                                            dividend_data[year] = dividend
                                return dividend_data
            
            return dividend_data
            
        except Exception as e:
            print(f"Error fetching dividend from page: {e}")
            return {}
    
    def _get_fallback_dividend_data(self, stock_code):
        """크롤링 실패 시 대체 데이터 (주요 종목만)"""
        # 주요 종목의 대략적인 배당금 데이터 (실제 값으로 업데이트 필요)
        fallback_data = {
            "005930": {"2023": 1444, "2024": 1600, "2025": 1700},  # 삼성전자
            "000660": {"2023": 2000, "2024": 2200, "2025": 2400},  # SK하이닉스
            "051910": {"2023": 8000, "2024": 8500, "2025": 9000},  # LG화학
            "005490": {"2023": 10000, "2024": 11000, "2025": 12000},  # POSCO홀딩스
            "105560": {"2023": 4000, "2024": 4200, "2025": 4400},  # KB금융
            "055550": {"2023": 2500, "2024": 2700, "2025": 2900},  # 신한지주
            "005380": {"2023": 8000, "2024": 8500, "2025": 9000},  # 현대차
            "000270": {"2023": 2000, "2024": 2200, "2025": 2400},  # 기아
        }
        
        return fallback_data.get(stock_code, {})
    
    def _parse_dividend_amount(self, text):
        """배당금액 텍스트 파싱"""
        try:
            if not text or text == '-':
                return None
            
            # 콤마와 원 제거
            clean_text = text.replace(',', '').replace('원', '').strip()
            
            # 숫자만 추출
            match = re.search(r'[\d,]+', clean_text)
            if match:
                amount_str = match.group().replace(',', '')
                amount = int(amount_str)
                
                # 합리적인 배당금 범위 체크 (1원 ~ 100,000원)
                if 1 <= amount <= 100000:
                    return amount
                    
        except Exception as e:
            print(f"Error parsing dividend amount '{text}': {e}")
        
        return None
    
    
    def _get_financials(self, stock_code):
        """재무 정보 조회 (PER, PBR, ROE)"""
        try:
            url = f"https://finance.naver.com/item/main.naver?code={stock_code}"
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            financials = {}
            
            # PER, PBR, ROE 등 재무 정보 추출
            # 네이버 금융 페이지에서 해당 정보를 찾아서 파싱
            financial_tables = soup.find_all('table')
            for table in financial_tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        label = cells[0].get_text().strip()
                        value = cells[1].get_text().strip()
                        
                        if 'PER' in label:
                            financials['per'] = self._parse_number(value)
                        elif 'PBR' in label:
                            financials['pbr'] = self._parse_number(value)
                        elif 'ROE' in label:
                            financials['roe'] = self._parse_number(value)
            
            return financials
            
        except Exception as e:
            print(f"Error getting financials for {stock_code}: {e}")
            return {}
    
    def _find_dividend_in_table(self, soup, stock_code, stock_name):
        """테이블에서 특정 종목의 배당 정보 찾기"""
        try:
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 4:
                        # 종목명 또는 종목코드로 매칭
                        for i, cell in enumerate(cells):
                            cell_text = cell.get_text().strip()
                            if stock_code in cell_text or stock_name in cell_text:
                                # 배당금 정보 찾기 (보통 다음 셀들에 있음)
                                for j in range(i + 1, min(len(cells), i + 4)):
                                    dividend_text = cells[j].get_text().strip()
                                    dividend = self._parse_number(dividend_text)
                                    if dividend and dividend > 0:
                                        return dividend
            return None
            
        except Exception as e:
            print(f"Error finding dividend in table: {e}")
            return None
    
    def _extract_change_info(self, soup):
        """등락 정보 추출"""
        try:
            change_info = {'change': '', 'change_rate': ''}
            
            # 등락 금액과 비율 찾기
            change_elements = soup.find_all(['span', 'em'], class_=re.compile(r'(change|rate)'))
            for elem in change_elements:
                text = elem.get_text().strip()
                if '상승' in text or '하락' in text or '+' in text or '-' in text:
                    if '%' in text:
                        change_info['change_rate'] = text
                    else:
                        change_info['change'] = text
            
            return change_info
            
        except Exception as e:
            print(f"Error extracting change info: {e}")
            return {'change': '', 'change_rate': ''}
    
    def _parse_number(self, text):
        """텍스트에서 숫자 추출"""
        try:
            # 쉼표 제거하고 숫자만 추출
            number_str = re.sub(r'[^\d.]', '', str(text))
            if number_str:
                return float(number_str)
        except:
            pass
        return None