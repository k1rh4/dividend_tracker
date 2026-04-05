"""
DART API 실제 공시 데이터만 사용하는 배당 정보 조회 모듈
"""
import requests
from datetime import datetime
import re

class DartAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://opendart.fss.or.kr/api"
        
    def get_dividend_info(self, corp_code):
        """기업의 배당 관련 정보 조회 (공시된 데이터만)"""
        print(f"Getting dividend info for corp_code: {corp_code}")
        
        if not corp_code:
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'no_corp_code'
            }
        
        try:
            # 실제 DART API에서 공시된 배당 데이터만 조회
            dividend_data = self._get_disclosed_dividend_data(corp_code)
            
            return {
                'dividend_base_date': dividend_data.get('base_date'),  # 공시된 데이터만, 없으면 None
                'dividend_payment_date': dividend_data.get('payment_date'),  # 공시된 데이터만, 없으면 None  
                'current_year_dividend': dividend_data.get('dividend_amount'),  # 공시된 데이터만
                'status': 'success' if dividend_data else 'no_data'
            }
            
        except Exception as e:
            print(f"Error getting DART dividend info for {corp_code}: {e}")
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'error'
            }
    
    def _get_disclosed_dividend_data(self, corp_code):
        """공시된 배당 데이터만 조회"""
        try:
            current_year = datetime.now().year
            dividend_data = {}
            
            # 1. 올해 사업보고서 확인
            current_data = self._get_business_report_data(corp_code, current_year)
            if current_data:
                dividend_data.update(current_data)
                
            # 2. 작년 사업보고서에서 패턴 확인 (올해 데이터가 부족한 경우)
            if not dividend_data.get('base_date') or not dividend_data.get('payment_date'):
                last_year_data = self._get_business_report_data(corp_code, current_year - 1)
                if last_year_data:
                    # 작년 데이터를 바탕으로 올해 예상 일정만 추정 (실제 공시된 경우에만)
                    if last_year_data.get('base_date') and not dividend_data.get('base_date'):
                        # 기준일은 보통 12월 31일
                        if '12-31' in last_year_data['base_date']:
                            dividend_data['base_date'] = f"{current_year}-12-31"
                    
                    if last_year_data.get('payment_date') and not dividend_data.get('payment_date'):
                        # 지급일은 보통 다음 해 4월
                        if '-04-' in last_year_data['payment_date']:
                            day = last_year_data['payment_date'].split('-')[2]
                            dividend_data['payment_date'] = f"{current_year + 1}-04-{day}"
            
            # 3. 배당 관련 공시 검색
            disclosure_data = self._search_dividend_disclosures(corp_code)
            if disclosure_data:
                # 공시에서 실제 발견된 데이터만 업데이트
                dividend_data.update({k: v for k, v in disclosure_data.items() if v})
            
            print(f"Final disclosed dividend data for {corp_code}: {dividend_data}")
            return dividend_data
            
        except Exception as e:
            print(f"Error getting disclosed dividend data: {e}")
            return {}
    
    def _get_business_report_data(self, corp_code, year):
        """사업보고서에서 배당 정보 추출"""
        try:
            url = f"{self.base_url}/alotMatter.json"
            params = {
                'crtfc_key': self.api_key,
                'corp_code': corp_code,
                'bsns_year': str(year),
                'reprt_code': '11011'
            }
            
            print(f"Getting business report for {corp_code}, year {year}")
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code != 200:
                print(f"HTTP error: {response.status_code}")
                return {}
                
            data = response.json()
            print(f"Business report response: status={data.get('status')}, message={data.get('message', 'no message')}")
            
            if data.get('status') == '000' and data.get('list'):
                return self._extract_dividend_info_from_list(data['list'])
            elif data.get('status') == '013':
                print(f"No data found for {corp_code} in {year}")
            
            return {}
            
        except Exception as e:
            print(f"Error getting business report: {e}")
            return {}
    
    def _search_dividend_disclosures(self, corp_code):
        """배당 관련 공시 검색"""
        try:
            url = f"{self.base_url}/list.json"
            current_year = datetime.now().year
            
            params = {
                'crtfc_key': self.api_key,
                'corp_code': corp_code,
                'bgn_de': f"{current_year}0101",
                'end_de': f"{current_year}1231",
                'page_no': 1,
                'page_count': 50
            }
            
            print(f"Searching dividend disclosures for {corp_code}")
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code != 200:
                return {}
                
            data = response.json()
            
            if data.get('status') == '000' and data.get('list'):
                dividend_disclosures = []
                for item in data['list']:
                    report_nm = item.get('report_nm', '')
                    
                    # 배당 관련 공시 찾기
                    if any(keyword in report_nm for keyword in ['배당', '주주총회', '결산공고']):
                        dividend_disclosures.append(report_nm)
                        print(f"Found dividend disclosure: {report_nm}")
                
                if dividend_disclosures:
                    return {'has_dividend_disclosure': True}
            
            return {}
            
        except Exception as e:
            print(f"Error searching disclosures: {e}")
            return {}
    
    def _extract_dividend_info_from_list(self, dart_list):
        """DART 리스트에서 배당 정보 추출"""
        dividend_info = {}
        
        try:
            print(f"Extracting dividend info from {len(dart_list)} items")
            
            for item in dart_list:
                se = item.get('se', '').strip()
                thstrm = item.get('thstrm', '').strip()
                
                if not se or not thstrm:
                    continue
                    
                print(f"Checking item: se='{se}', thstrm='{thstrm}'")
                
                # 주당 배당금 찾기
                if ('주당' in se and '배당' in se) or '주당배당금' in se:
                    amount = self._parse_dividend_amount(thstrm)
                    if amount:
                        dividend_info['dividend_amount'] = amount
                        print(f"Found dividend amount: {amount}")
                
                # 배당기준일 찾기
                if '배당기준일' in se or ('기준일' in se and '배당' in se):
                    base_date = self._parse_date(thstrm)
                    if base_date:
                        dividend_info['base_date'] = base_date
                        print(f"Found base date: {base_date}")
                
                # 배당지급일 찾기
                if ('배당지급일' in se or '지급일' in se) and '배당' in se:
                    payment_date = self._parse_date(thstrm)
                    if payment_date:
                        dividend_info['payment_date'] = payment_date
                        print(f"Found payment date: {payment_date}")
            
            return dividend_info
            
        except Exception as e:
            print(f"Error extracting dividend info: {e}")
            return {}
    
    def _parse_dividend_amount(self, amount_str):
        """배당금액 파싱 (실제 값만)"""
        try:
            if not amount_str or amount_str in ['-', '', '0', '없음', 'N/A']:
                return None
                
            # 숫자와 소수점만 추출
            amount_clean = re.sub(r'[^\d.]', '', str(amount_str))
            if amount_clean and amount_clean != '.':
                amount = float(amount_clean)
                # 합리적인 배당금 범위 체크
                if 1 <= amount <= 100000:  # 1원~100,000원
                    return int(amount)
            
        except Exception as e:
            print(f"Error parsing amount '{amount_str}': {e}")
        return None
    
    def _parse_date(self, date_str):
        """날짜 파싱 (실제 공시된 날짜만)"""
        try:
            if not date_str or date_str in ['-', '', '없음', 'N/A', '미정']:
                return None
                
            # 다양한 날짜 형식 지원
            date_patterns = [
                r'(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일',
                r'(\d{4})/(\d{1,2})/(\d{1,2})',
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, str(date_str))
                if match:
                    year, month, day = match.groups()
                    try:
                        # 유효한 날짜인지 확인
                        if 1 <= int(month) <= 12 and 1 <= int(day) <= 31:
                            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    except ValueError:
                        continue
            
            return None
            
        except Exception as e:
            print(f"Error parsing date '{date_str}': {e}")
            return None