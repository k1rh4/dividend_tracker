"""
네이버 금융 배당 리스트 전체 크롤링 모듈
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re
from pathlib import Path
from datetime import datetime

class DividendListCrawler:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.base_url = "https://finance.naver.com/sise/dividend_list.naver"
        # 로컬 테스트와 Docker 환경 모두 지원
        if Path('/app/data').exists():
            self.data_dir = Path('/app/data')
        else:
            self.data_dir = Path(__file__).parent.parent / 'data'
        self.data_dir.mkdir(exist_ok=True, parents=True)
        
    def crawl_all_dividends(self, sosok='KOSPI'):
        """모든 페이지의 배당 정보 크롤링"""
        all_data = {}
        
        print(f"Starting {sosok} dividend data crawling...")
        
        # 첫 페이지에서 전체 페이지 수 확인
        total_pages = self._get_total_pages(sosok)
        print(f"Total pages to crawl: {total_pages}")
        
        # 각 페이지 크롤링
        for page in range(1, total_pages + 1):
            print(f"Crawling page {page}/{total_pages}...")
            page_data = self._crawl_page(sosok, page)
            all_data.update(page_data)
            
            # 서버 부하 방지를 위한 딜레이
            time.sleep(0.5)
        
        # JSON 파일로 저장
        filename = self.data_dir / f'dividend_data_{sosok.lower()}_{datetime.now().strftime("%Y%m%d")}.json'
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
        
        print(f"Saved {len(all_data)} stocks to {filename}")
        return all_data
    
    def _get_total_pages(self, sosok):
        """전체 페이지 수 확인"""
        try:
            params = {'sosok': sosok, 'page': 1}
            response = self.session.get(self.base_url, params=params, timeout=10)
            
            if response.status_code != 200:
                return 1
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 페이지 네비게이션에서 마지막 페이지 번호 찾기
            page_info = soup.find('td', {'class': 'pgRR'})
            if page_info:
                link = page_info.find('a')
                if link and 'href' in link.attrs:
                    match = re.search(r'page=(\d+)', link['href'])
                    if match:
                        return int(match.group(1))
            
            # 페이지 링크들에서 최대값 찾기
            page_links = soup.find_all('a', href=re.compile(r'page=\d+'))
            if page_links:
                pages = []
                for link in page_links:
                    match = re.search(r'page=(\d+)', link['href'])
                    if match:
                        pages.append(int(match.group(1)))
                if pages:
                    return max(pages)
            
            return 1
            
        except Exception as e:
            print(f"Error getting total pages: {e}")
            return 1
    
    def _crawl_page(self, sosok, page):
        """특정 페이지의 배당 정보 크롤링"""
        page_data = {}
        
        try:
            params = {'sosok': sosok, 'page': page}
            response = self.session.get(self.base_url, params=params, timeout=10)
            
            if response.status_code != 200:
                return page_data
                
            soup = BeautifulSoup(response.text, 'html.parser')
            table = soup.find('table', {'class': 'type_1'})
            
            if not table:
                return page_data
            
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all('td')
                
                # 데이터가 있는 행만 처리 (12개 셀)
                if len(cells) >= 12:
                    # 종목명과 코드 추출
                    name_cell = cells[0].find('a')
                    if not name_cell:
                        continue
                        
                    stock_name = name_cell.get_text().strip()
                    href = name_cell.get('href', '')
                    
                    # 종목 코드 추출
                    code_match = re.search(r'code=(\d+)', href)
                    if not code_match:
                        continue
                    
                    stock_code = code_match.group(1)
                    
                    # 배당 데이터 추출
                    try:
                        dividend_data = {
                            'name': stock_name,
                            'code': stock_code,
                            'current_price': self._parse_number(cells[1].get_text()),
                            'base_month': cells[2].get_text().strip(),
                            'dividend': self._parse_number(cells[3].get_text()),
                            'yield': self._parse_float(cells[4].get_text()),
                            'payout_ratio': self._parse_float(cells[5].get_text()),
                            'roe': self._parse_float(cells[6].get_text()),
                            'per': self._parse_float(cells[7].get_text()),
                            'pbr': self._parse_float(cells[8].get_text()),
                            'dividend_history': {
                                '1년전': self._parse_number(cells[9].get_text()) if len(cells) > 9 else None,
                                '2년전': self._parse_number(cells[10].get_text()) if len(cells) > 10 else None,
                                '3년전': self._parse_number(cells[11].get_text()) if len(cells) > 11 else None
                            }
                        }
                        
                        page_data[stock_code] = dividend_data
                        
                    except Exception as e:
                        print(f"Error parsing data for {stock_name}: {e}")
                        continue
            
        except Exception as e:
            print(f"Error crawling page {page}: {e}")
        
        return page_data
    
    def _parse_number(self, text):
        """숫자 파싱 (쉼표 제거)"""
        try:
            if not text or text.strip() in ['-', 'N/A', '']:
                return None
            clean_text = text.strip().replace(',', '')
            return int(float(clean_text))
        except:
            return None
    
    def _parse_float(self, text):
        """실수 파싱"""
        try:
            if not text or text.strip() in ['-', 'N/A', '']:
                return None
            clean_text = text.strip().replace(',', '').replace('%', '')
            return float(clean_text)
        except:
            return None
    
    def load_dividend_data(self, sosok='KOSPI'):
        """저장된 JSON 파일에서 배당 데이터 로드"""
        # 가장 최근 파일 찾기
        pattern = f'dividend_data_{sosok.lower()}_*.json'
        files = list(self.data_dir.glob(pattern))
        
        if not files:
            print(f"No saved dividend data found for {sosok}")
            return {}
        
        # 가장 최근 파일 선택
        latest_file = max(files, key=lambda f: f.stat().st_mtime)
        
        with open(latest_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_stock_dividend(self, stock_code, sosok='KOSPI'):
        """특정 종목의 배당 정보 조회"""
        data = self.load_dividend_data(sosok)
        return data.get(stock_code, None)
    
    def update_if_needed(self, sosok='KOSPI', force_refresh=False):
        """필요시 데이터 업데이트
        
        Args:
            sosok: 'KOSPI' 또는 'KOSDAQ'
            force_refresh: True일 경우 캐시 무시하고 새로 크롤링
        """
        pattern = f'dividend_data_{sosok.lower()}_*.json'
        files = list(self.data_dir.glob(pattern))
        
        # 강제 새로고침이거나 파일이 없는 경우 새로 크롤링
        if force_refresh or not files:
            if force_refresh:
                print(f"Force refresh requested. Re-crawling {sosok} data...")
            else:
                print(f"No cached data found. Crawling {sosok} data...")
            return self.crawl_all_dividends(sosok)
        
        # 캐시된 데이터 사용
        print(f"Using cached data for {sosok}")
        return self.load_dividend_data(sosok)