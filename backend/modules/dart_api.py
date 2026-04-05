"""
DART API를 사용한 배당 정보 조회 모듈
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
        if not corp_code:
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'no_corp_code'
            }
        
        try:
            # 1. 작년 데이터로 배당기준월/지급일 패턴 파악
            last_year_info = self._get_last_year_dividend_schedule(corp_code)
            
            # 2. 올해 고시 데이터에서 배당금/지급일 조회
            current_year_info = self._get_current_year_dividend(corp_code)
            
            return {
                'dividend_base_date': last_year_info.get('base_date'),
                'dividend_payment_date': current_year_info.get('payment_date') or last_year_info.get('payment_date'),
                'current_year_dividend': current_year_info.get('dividend_amount'),
                'dividend_schedule_pattern': last_year_info.get('schedule_pattern'),
                'status': 'success'
            }
            
        except Exception as e:
            print(f"Error getting DART dividend info for {corp_code}: {e}")
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'error'
            }
    
    def _get_last_year_dividend_schedule(self, corp_code):
        """작년 배당 일정 조회"""
        try:
            last_year = datetime.now().year - 1
            url = f"{self.base_url}/alotMatter.json"
            
            params = {
                'crtfc_key': self.api_key,
                'corp_code': corp_code,
                'bsns_year': str(last_year),
                'reprt_code': '11011'  # 사업보고서
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if data.get('status') == '000' and data.get('list'):
                # 배당 관련 정보 추출
                dividend_info = self._parse_dividend_schedule(data['list'])
                return dividend_info
            
            return {}
            
        except Exception as e:
            print(f"Error getting last year dividend schedule: {e}")
            return {}
    
    def _get_current_year_dividend(self, corp_code):
        """올해 배당 고시 정보 조회"""
        try:
            current_year = datetime.now().year
            
            # 1. 정기공시 조회
            dividend_info = self._search_current_dividend_disclosures(corp_code)
            
            # 2. 사업보고서가 있다면 조회
            if not dividend_info.get('dividend_amount'):
                url = f"{self.base_url}/alotMatter.json"
                params = {
                    'crtfc_key': self.api_key,
                    'corp_code': corp_code,
                    'bsns_year': str(current_year),
                    'reprt_code': '11011'
                }
                
                response = requests.get(url, params=params, timeout=10)
                data = response.json()
                
                if data.get('status') == '000' and data.get('list'):
                    current_info = self._parse_current_dividend(data['list'])
                    dividend_info.update(current_info)
            
            return dividend_info
            
        except Exception as e:
            print(f"Error getting current year dividend: {e}")
            return {}
    
    def _search_current_dividend_disclosures(self, corp_code):
        """올해 배당 관련 공시 검색"""
        try:
            url = f"{self.base_url}/list.json"
            current_year = datetime.now().year
            
            params = {
                'crtfc_key': self.api_key,
                'corp_code': corp_code,
                'bgn_de': f"{current_year}0101",
                'end_de': f"{current_year}1231",
                'pblntf_ty': 'A',  # 정기공시
                'page_no': 1,
                'page_count': 100
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            dividend_info = {}
            
            if data.get('status') == '000' and data.get('list'):
                for item in data['list']:
                    report_nm = item.get('report_nm', '')
                    
                    # 배당 관련 공시 찾기
                    if any(keyword in report_nm for keyword in ['배당', '주주총회', '결산']):
                        # 상세 내용 조회해서 배당금 정보 추출
                        detail_info = self._get_disclosure_detail(item.get('rcept_no'))
                        if detail_info:
                            dividend_info.update(detail_info)
                            break
            
            return dividend_info
            
        except Exception as e:
            print(f"Error searching current dividend disclosures: {e}")
            return {}
    
    def _get_disclosure_detail(self, rcept_no):
        """공시 상세 내용 조회"""
        try:
            url = f"{self.base_url}/document.json"
            params = {
                'crtfc_key': self.api_key,
                'rcept_no': rcept_no
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if data.get('status') == '000':
                # 공시 내용에서 배당 정보 추출
                return self._extract_dividend_from_disclosure(data)
            
            return {}
            
        except Exception as e:
            print(f"Error getting disclosure detail: {e}")
            return {}
    
    def _parse_dividend_schedule(self, dart_list):
        """DART 배당 데이터에서 일정 정보 파싱"""
        schedule_info = {}
        
        try:
            for item in dart_list:
                se = item.get('se', '')
                
                # 배당기준일 찾기
                if '배당기준일' in se or '기준일' in se:
                    # 날짜 정보 추출 로직
                    pass
                
                # 배당지급일 찾기
                if '배당지급일' in se or '지급일' in se:
                    # 날짜 정보 추출 로직
                    pass
            
            return schedule_info
            
        except Exception as e:
            print(f"Error parsing dividend schedule: {e}")
            return {}
    
    def _parse_current_dividend(self, dart_list):
        """현재년도 배당 정보 파싱"""
        dividend_info = {}
        
        try:
            for item in dart_list:
                se = item.get('se', '')
                thstrm = item.get('thstrm', '')
                
                # 주당 현금배당금 찾기
                if '주당 현금배당금' in se and 'thstrm' in item:
                    dividend_amount = self._parse_dividend_amount(thstrm)
                    if dividend_amount:
                        dividend_info['dividend_amount'] = dividend_amount
                
                # 배당지급일 찾기
                if '지급일' in se:
                    payment_date = self._parse_date(thstrm)
                    if payment_date:
                        dividend_info['payment_date'] = payment_date
            
            return dividend_info
            
        except Exception as e:
            print(f"Error parsing current dividend: {e}")
            return {}
    
    def _extract_dividend_from_disclosure(self, disclosure_data):
        """공시 내용에서 배당 정보 추출"""
        # 공시 HTML 내용을 파싱해서 배당금, 지급일 등 추출
        # 구현 필요
        return {}
    
    def _parse_dividend_amount(self, amount_str):
        """배당금액 파싱"""
        try:
            # 숫자만 추출
            amount_clean = re.sub(r'[^\d]', '', str(amount_str))
            if amount_clean:
                return int(amount_clean)
        except:
            pass
        return None
    
    def _parse_date(self, date_str):
        """날짜 파싱"""
        try:
            # 날짜 형식 파싱 (YYYY-MM-DD, YYYY.MM.DD 등)
            date_patterns = [
                r'(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일'
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, str(date_str))
                if match:
                    year, month, day = match.groups()
                    return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
            
        except:
            pass
        return None