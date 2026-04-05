"""
간단한 DART API 배당 정보 조회 모듈
"""
import requests
from datetime import datetime
import re

class DartAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://opendart.fss.or.kr/api"
        
    def get_dividend_info(self, corp_code):
        """기업의 배당 관련 정보 조회"""
        print(f"Getting dividend info for corp_code: {corp_code}")
        
        if not corp_code:
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'no_corp_code'
            }
        
        try:
            # 실제 DART API에서 배당 정보 조회
            dividend_data = self._get_actual_dividend_data(corp_code)
            
            return {
                'dividend_base_date': dividend_data.get('base_date'),  # 공시된 데이터만 
                'dividend_payment_date': dividend_data.get('payment_date'),  # 공시된 데이터만
                'current_year_dividend': dividend_data.get('dividend_amount'),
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
    
    def _get_actual_dividend_data(self, corp_code):
        """배당금 조회 시도"""
        try:
            # alotMatter API로 최근년도 데이터 조회
            url = f"{self.base_url}/alotMatter.json"
            current_year = datetime.now().year
            
            # 올해부터 작년까지 시도
            for year in [current_year, current_year - 1]:
                params = {
                    'crtfc_key': self.api_key,
                    'corp_code': corp_code,
                    'bsns_year': str(year),
                    'reprt_code': '11011'
                }
                
                print(f"Trying DART API for year {year}: {corp_code}")
                response = requests.get(url, params=params, timeout=10)
                
                if response.status_code != 200:
                    continue
                    
                data = response.json()
                print(f"DART response: status={data.get('status')}, message={data.get('message')}")
                
                if data.get('status') == '000' and data.get('list'):
                    dividend = self._extract_dividend_from_list(data['list'])
                    if dividend:
                        print(f"Found dividend: {dividend} for year {year}")
                        return dividend
            
            print("No dividend data found in DART")
            return None
            
        except Exception as e:
            print(f"Error getting dividend amount: {e}")
            return None
    
    def _extract_dividend_from_list(self, dart_list):
        """DART 리스트에서 배당금 추출"""
        try:
            for item in dart_list:
                se = item.get('se', '')
                thstrm = item.get('thstrm', '')
                
                # 주당 배당금 관련 항목 찾기
                if '주당' in se and ('배당' in se or '현금배당' in se):
                    amount = self._parse_dividend_amount(thstrm)
                    if amount and amount > 0:
                        return amount
            
            return None
            
        except Exception as e:
            print(f"Error extracting dividend: {e}")
            return None
    
    def _parse_dividend_amount(self, amount_str):
        """배당금액 파싱"""
        try:
            if not amount_str:
                return None
                
            # 숫자만 추출
            amount_clean = re.sub(r'[^\d]', '', str(amount_str))
            if amount_clean:
                amount = int(amount_clean)
                # 합리적인 배당금 범위 체크 (10원~50,000원)
                if 10 <= amount <= 50000:
                    return amount
            
        except:
            pass
        return None