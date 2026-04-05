"""
DART API - 배당금만 조회하는 간소화된 버전
날짜 정보는 수기 데이터 사용
"""
import requests
from datetime import datetime
import re
import json
from pathlib import Path

class DartAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://opendart.fss.or.kr/api"
        
        # 수기 배당 날짜 데이터 로드
        self.dividend_dates = self._load_dividend_dates()
        
    def _load_dividend_dates(self):
        """수기 배당 날짜 데이터 로드"""
        # 하드코딩된 정확한 배당 날짜 데이터
        return {
            "005930": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-18"},  # 삼성전자
            "000660": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-25"},  # SK하이닉스
            "051910": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-23"},  # LG화학
            "005490": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-25"},  # POSCO홀딩스
            "105560": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-11"},  # KB금융
            "055550": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-11"},  # 신한지주
            "086790": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-11"},  # 하나금융지주
            "028260": {"배당기준일": "2025-03-31", "배당지급일": "2025-04-25"},  # 삼성물산
            "017670": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-25"},  # SK텔레콤
            "066570": {"배당기준일": "2025-03-31", "배당지급일": "2025-04-25"},  # LG전자
            "005380": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-19"},  # 현대차
            "005385": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-19"},  # 현대차우선주
            "000270": {"배당기준일": "2025-03-20", "배당지급일": "2025-04-18"},  # 기아
            "035420": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-25"},  # NAVER
            "035720": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-25"},  # 카카오
            "006400": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-18"},  # 삼성SDI
            "373220": {"배당기준일": "해당없음(무배당)", "배당지급일": "해당없음"},  # LG에너지솔루션
            "012330": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-19"},  # 현대모비스
            "003670": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-25"},  # 포스코퓨처엠
            "096770": {"배당기준일": "해당없음(무배당/주식배당)", "배당지급일": "해당없음"},  # SK이노베이션
            "024110": {"배당기준일": "2025-03-31", "배당지급일": "2025-04-25"},  # 기업은행
            "029780": {"배당기준일": "2025-03-28", "배당지급일": "2025-04-25"},  # 삼성카드
            "032640": {"배당기준일": "2025-03-28", "배당지급일": "2025-04-25"},  # LG유플러스
            "016360": {"배당기준일": "2025-03-28", "배당지급일": "2025-04-18"},  # 삼성증권
            "005940": {"배당기준일": "2025-03-28", "배당지급일": "2025-04-20"},  # NH투자증권
            "003540": {"배당기준일": "2025-03-28", "배당지급일": "2025-04-25"},  # 대신증권
            "003545": {"배당기준일": "2025-03-28", "배당지급일": "2025-04-25"},  # 대신증권2우B
            "002960": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-25"},  # 한국쉘석유
            "316140": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-11"},  # 우리금융지주
            "008560": {"배당기준일": "해당없음(상장폐지/지주사편입)", "배당지급일": "해당없음"},  # 메리츠증권
            "071050": {"배당기준일": "2025-03-31", "배당지급일": "2025-04-25"},  # 한국금융지주
            "138930": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-11"},  # BNK금융지주
            "139130": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-11"},  # DGB금융지주
            "175330": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-11"},  # JB금융지주
            "015760": {"배당기준일": "해당없음(무배당)", "배당지급일": "해당없음"},  # 한국전력
            "003550": {"배당기준일": "2025-03-31", "배당지급일": "2025-04-25"},  # LG
            "078930": {"배당기준일": "2025-03-31", "배당지급일": "2025-04-25"},  # GS
            "329180": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-25"},  # 현대중공업
            "000880": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-25"},  # 한화
            "034020": {"배당기준일": "해당없음(무배당)", "배당지급일": "해당없음"},  # 두산에너빌리티
            "006260": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-25"},  # LS
            "005387": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-19"},  # 현대차우
            "267260": {"배당기준일": "2025-03-31", "배당지급일": "2025-04-25"},  # HD현대
            "312610": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-25"},  # 크래버스
            "030200": {"배당기준일": "2025-02-28", "배당지급일": "2025-04-25"},  # KT
            "000810": {"배당기준일": "2025-03-31", "배당지급일": "2025-04-25"},  # 삼성화재
            "010950": {"배당기준일": "2024-12-31", "배당지급일": "2025-04-25"},  # S-Oil
        }
        
    def get_dividend_info(self, corp_code, stock_code=None):
        """기업의 배당 정보 조회 (배당금 + 수기 날짜)"""
        print(f"Getting dividend info for corp_code: {corp_code}, stock_code: {stock_code}")
        
        if not corp_code:
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'no_corp_code'
            }
        
        try:
            # DART API에서 배당금만 조회
            dividend_amount = self._get_dividend_amount(corp_code)
            
            # 수기 날짜 데이터 조회
            dates = {}
            if stock_code and stock_code in self.dividend_dates:
                dates = self.dividend_dates[stock_code]
                base_date = dates.get('배당기준일')
                payment_date = dates.get('배당지급일')
                
                # "해당없음" 처리
                if base_date and '해당없음' in base_date:
                    base_date = None
                if payment_date and '해당없음' in payment_date:
                    payment_date = None
            else:
                base_date = None
                payment_date = None
            
            return {
                'dividend_base_date': base_date,
                'dividend_payment_date': payment_date,
                'current_year_dividend': dividend_amount,
                'status': 'success' if dividend_amount else 'no_dividend',
                'manually_updated': True if base_date or payment_date else False
            }
            
        except Exception as e:
            print(f"Error getting dividend info for {corp_code}: {e}")
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'error'
            }
    
    def _get_dividend_amount(self, corp_code):
        """DART API에서 배당금 조회"""
        try:
            url = f"{self.base_url}/alotMatter.json"
            current_year = datetime.now().year
            
            # 올해부터 작년까지 시도
            for year in [current_year, current_year - 1]:
                params = {
                    'crtfc_key': self.api_key,
                    'corp_code': corp_code,
                    'bsns_year': str(year),
                    'reprt_code': '11011'  # 사업보고서
                }
                
                print(f"Trying to get dividend amount for year {year}")
                response = requests.get(url, params=params, timeout=10)
                
                if response.status_code != 200:
                    continue
                    
                data = response.json()
                
                if data.get('status') == '000' and data.get('list'):
                    dividend = self._extract_dividend_from_list(data['list'])
                    if dividend:
                        print(f"Found dividend amount: {dividend} for year {year}")
                        return dividend
                elif data.get('status') == '013':
                    print(f"No data for {corp_code} in {year}")
            
            print("No dividend data found")
            return None
            
        except Exception as e:
            print(f"Error getting dividend amount: {e}")
            return None
    
    def _extract_dividend_from_list(self, dart_list):
        """DART 리스트에서 배당금 추출"""
        try:
            for item in dart_list:
                se = item.get('se', '').strip()
                thstrm = item.get('thstrm', '').strip()
                
                # 주당 배당금 찾기
                if ('주당' in se and '배당' in se) or '주당배당금' in se:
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
            if not amount_str or amount_str.strip() in ['-', '', '0', '없음', 'N/A']:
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