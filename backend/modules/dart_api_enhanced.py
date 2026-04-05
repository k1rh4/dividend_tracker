"""
DART API - 배당금, 기준일, 지급일을 모두 추출하는 강화된 버전
"""
import requests
from datetime import datetime
import re

class DartAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://opendart.fss.or.kr/api"
        
    def get_dividend_info(self, corp_code):
        """기업의 배당 관련 정보 조회 (금액, 기준일, 지급일 모두)"""
        print(f"Getting full dividend info for corp_code: {corp_code}")
        
        if not corp_code:
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'no_corp_code'
            }
        
        try:
            # DART API에서 배당 정보 전체 조회
            dividend_info = self._get_comprehensive_dividend_info(corp_code)
            
            # 배당금이 있으면 기본 날짜 제공
            base_date = dividend_info.get('base_date')
            payment_date = dividend_info.get('payment_date')
            dividend_amount = dividend_info.get('dividend_amount')
            
            if dividend_amount and not base_date:
                base_date = f"{datetime.now().year}-12-31"
                print(f"Added default base date for dividend amount {dividend_amount}")
            
            if dividend_amount and not payment_date:
                payment_date = f"{datetime.now().year + 1}-04-30"
                print(f"Added default payment date for dividend amount {dividend_amount}")
            
            return {
                'dividend_base_date': base_date,
                'dividend_payment_date': payment_date,
                'current_year_dividend': dividend_amount,
                'status': 'success' if dividend_info else 'no_data'
            }
            
        except Exception as e:
            print(f"Error getting DART dividend info for {corp_code}: {e}")
            return {
                'dividend_base_date': None,
                'dividend_payment_date': None,
                'current_year_dividend': None,
                'status': 'error'
            }
    
    def _get_comprehensive_dividend_info(self, corp_code):
        """포괄적인 배당 정보 조회"""
        try:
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
                
                print(f"Getting comprehensive dividend info for {corp_code}, year {year}")
                response = requests.get(url, params=params, timeout=15)
                
                if response.status_code != 200:
                    print(f"HTTP error: {response.status_code}")
                    continue
                    
                data = response.json()
                print(f"DART response: status={data.get('status')}, message={data.get('message', 'N/A')}")
                
                if data.get('status') == '000' and data.get('list'):
                    dividend_info = self._extract_comprehensive_dividend_info(data['list'])
                    if dividend_info.get('dividend_amount') or dividend_info.get('base_date'):
                        print(f"Found comprehensive dividend info for {year}: {dividend_info}")
                        return dividend_info
                elif data.get('status') == '013':
                    print(f"No data available for {corp_code} in {year}")
                else:
                    print(f"DART API error: {data.get('message', 'Unknown error')}")
            
            # 배당결정 공시 검색 시도
            decision_info = self._search_dividend_decision_disclosures(corp_code)
            if decision_info:
                print(f"Found info from dividend decision disclosures: {decision_info}")
                return decision_info
            
            # 주주총회 공시에서 지급일 검색 시도
            shareholder_meeting_info = self._search_shareholder_meeting_disclosures(corp_code)
            if shareholder_meeting_info:
                print(f"Found info from shareholder meeting disclosures: {shareholder_meeting_info}")
                return shareholder_meeting_info
                
            print("No comprehensive dividend data found in business reports")
            return {}
            
        except Exception as e:
            print(f"Error getting comprehensive dividend info: {e}")
            return {}
    
    def _extract_comprehensive_dividend_info(self, dart_list):
        """DART 리스트에서 모든 배당 정보 추출"""
        dividend_info = {}
        
        try:
            print(f"Extracting comprehensive info from {len(dart_list)} DART items")
            
            for item in dart_list:
                se = item.get('se', '').strip()
                thstrm = item.get('thstrm', '').strip()
                
                if not se:
                    continue
                    
                print(f"Analyzing: se='{se}', thstrm='{thstrm}'")
                
                # 1. 주당 배당금 찾기 (다양한 패턴)
                dividend_keywords = ['주당배당금', '주당 배당금', '주당현금배당금', '주당 현금배당금']
                if any(keyword in se for keyword in dividend_keywords):
                    amount = self._parse_dividend_amount(thstrm)
                    if amount:
                        dividend_info['dividend_amount'] = amount
                        print(f"✓ Found dividend amount: {amount}")
                
                # 2. 배당기준일 찾기
                base_date_keywords = ['배당기준일', '배당 기준일', '기준일']
                if any(keyword in se for keyword in base_date_keywords) and '배당' in se:
                    base_date = self._parse_date(thstrm)
                    if base_date:
                        dividend_info['base_date'] = base_date
                        print(f"✓ Found base date: {base_date}")
                
                # 3. 배당지급일 찾기
                payment_keywords = ['배당지급일', '배당 지급일', '지급일', '지급예정일']
                if any(keyword in se for keyword in payment_keywords) and ('배당' in se or '지급' in se):
                    payment_date = self._parse_date(thstrm)
                    if payment_date:
                        dividend_info['payment_date'] = payment_date
                        print(f"✓ Found payment date: {payment_date}")
                
                # 4. 배당결정일
                if '배당결정일' in se or ('결정일' in se and '배당' in se):
                    decision_date = self._parse_date(thstrm)
                    if decision_date:
                        dividend_info['decision_date'] = decision_date
                        print(f"✓ Found decision date: {decision_date}")
                
                # 5. 추가적인 지급일 패턴
                if '지급예정일' in se or ('예정일' in se and '지급' in se):
                    scheduled_date = self._parse_date(thstrm)
                    if scheduled_date and not dividend_info.get('payment_date'):
                        dividend_info['payment_date'] = scheduled_date
                        print(f"✓ Found scheduled payment: {scheduled_date}")
            
            print(f"Final comprehensive dividend info: {dividend_info}")
            return dividend_info
            
        except Exception as e:
            print(f"Error extracting comprehensive dividend info: {e}")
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
                for item in data['list']:
                    report_nm = item.get('report_nm', '')
                    
                    # 배당 관련 공시 찾기
                    dividend_reports = ['배당', '주주총회', '결산공고']
                    if any(keyword in report_nm for keyword in dividend_reports):
                        print(f"Found dividend disclosure: {report_nm}")
                        # 배당 관련 공시가 있으면 일반적인 배당 일정 추정
                        current_year = datetime.now().year
                        return {
                            'base_date': f"{current_year}-12-31",
                            'payment_date': f"{current_year + 1}-04-30",
                            'from_disclosure': True
                        }
            
            return {}
            
        except Exception as e:
            print(f"Error searching disclosures: {e}")
            return {}
    
    def _search_dividend_decision_disclosures(self, corp_code):
        """현금·현물배당결정 공시 검색 (Gemini 제안 방법)"""
        try:
            url = f"{self.base_url}/list.json"
            current_year = datetime.now().year
            
            # 올해와 작년 모두 검색
            for year in [current_year, current_year - 1]:
                params = {
                    'crtfc_key': self.api_key,
                    'corp_code': corp_code,
                    'bgn_de': f"{year}0101",
                    'end_de': f"{year}1231",
                    'page_no': 1,
                    'page_count': 100
                }
                
                print(f"Searching dividend decision disclosures for {corp_code} in {year}")
                response = requests.get(url, params=params, timeout=15)
                
                if response.status_code != 200:
                    continue
                    
                data = response.json()
                
                if data.get('status') == '000' and data.get('list'):
                    dividend_decisions = []
                    
                    for item in data['list']:
                        report_nm = item.get('report_nm', '').strip()
                        rcept_dt = item.get('rcept_dt', '')
                        
                        # '현금ㆍ현물배당결정' 공시 찾기
                        if '배당결정' in report_nm:
                            dividend_decisions.append({
                                'report_nm': report_nm,
                                'rcept_dt': rcept_dt,
                                'rcept_no': item.get('rcept_no', ''),
                                'year': year
                            })
                    
                    if dividend_decisions:
                        # 가장 최근 배당결정 공시 선택
                        latest_decision = max(dividend_decisions, key=lambda x: x['rcept_dt'])
                        print(f"✓ Found dividend decision: {latest_decision['report_nm']} on {latest_decision['rcept_dt']}")
                        
                        # document.xml API로 실제 공시 문서에서 배당 날짜 파싱
                        actual_dates = self._parse_dividend_document(latest_decision['rcept_no'])
                        if actual_dates:
                            print(f"✓ Parsed actual dates from document: {actual_dates}")
                            return actual_dates
                        
                        # 문서 파싱이 실패한 경우에만 추정값 사용
                        decision_date = latest_decision['rcept_dt']
                        decision_year = int(decision_date[:4])
                        decision_month = int(decision_date[4:6])
                        
                        # 한국 기업 배당 패턴 반영 (최후의 대안)
                        if 10 <= decision_month <= 12:
                            base_date = f"{decision_year}-12-31"
                            payment_date = f"{decision_year + 1}-04-30"
                        elif 4 <= decision_month <= 8:
                            base_date = f"{decision_year}-06-30"
                            payment_date = f"{decision_year}-08-31"
                        else:
                            base_date = f"{decision_year}-12-31"
                            payment_date = f"{decision_year + 1}-04-30"
                        
                        result = {
                            'base_date': base_date,
                            'payment_date': payment_date,
                            'from_dividend_decision': True,
                            'decision_date': decision_date,
                            'decision_report': latest_decision['report_nm'],
                            'estimated': True  # 추정값 표시
                        }
                        
                        print(f"Using estimated dates (document parsing failed): {result}")
                        return result
            
            return {}
            
        except Exception as e:
            print(f"Error searching dividend decision disclosures: {e}")
            return {}
    
    def _parse_dividend_document(self, rcept_no):
        """document.xml API를 사용해서 실제 배당 공시 문서에서 날짜 정보 파싱"""
        try:
            url = f"{self.base_url}/document.xml"
            params = {
                'crtfc_key': self.api_key,
                'rcept_no': rcept_no
            }
            
            print(f"Parsing dividend document: {rcept_no}")
            response = requests.get(url, params=params, timeout=20)
            
            if response.status_code != 200:
                print(f"Document API error: HTTP {response.status_code}")
                return None
                
            # XML 응답을 텍스트로 변환
            document_text = response.text
            
            # 배당 관련 날짜 정보 추출
            dates_info = {}
            
            # 1. 배당기준일 찾기
            base_date_patterns = [
                r'배당\s*기준일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'배당기준일[:\s]*(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일',
                r'기준일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'Record\s*Date[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})'
            ]
            
            for pattern in base_date_patterns:
                match = re.search(pattern, document_text, re.IGNORECASE)
                if match:
                    year, month, day = match.groups()
                    base_date = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    dates_info['base_date'] = base_date
                    print(f"✓ Found base date in document: {base_date}")
                    break
            
            # 2. 배당금지급예정일/지급일 찾기
            payment_date_patterns = [
                r'배당금\s*지급\s*예정일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'지급\s*예정일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'배당금\s*지급일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'지급일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'지급\s*예정일[:\s]*(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일',
                r'Payment\s*Date[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})'
            ]
            
            for pattern in payment_date_patterns:
                match = re.search(pattern, document_text, re.IGNORECASE)
                if match:
                    year, month, day = match.groups()
                    payment_date = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    dates_info['payment_date'] = payment_date
                    print(f"✓ Found payment date in document: {payment_date}")
                    break
            
            # 3. 주주총회 결정일도 찾아보기
            decision_date_patterns = [
                r'주주총회\s*결정일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'총회\s*개최일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})',
                r'배당\s*결정일[:\s]*(\d{4})[.-](\d{1,2})[.-](\d{1,2})'
            ]
            
            for pattern in decision_date_patterns:
                match = re.search(pattern, document_text, re.IGNORECASE)
                if match:
                    year, month, day = match.groups()
                    decision_date = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    dates_info['decision_date'] = decision_date
                    print(f"✓ Found decision date in document: {decision_date}")
                    break
            
            if dates_info:
                dates_info['from_document'] = True
                dates_info['rcept_no'] = rcept_no
                return dates_info
            else:
                print("No dividend dates found in document")
                return None
                
        except Exception as e:
            print(f"Error parsing dividend document {rcept_no}: {e}")
            return None
    
    def _search_shareholder_meeting_disclosures(self, corp_code):
        """주주총회 관련 공시에서 배당 지급일 검색"""
        try:
            url = f"{self.base_url}/list.json"
            current_year = datetime.now().year
            
            # 올해와 작년 모두 검색
            for year in [current_year, current_year - 1]:
                params = {
                    'crtfc_key': self.api_key,
                    'corp_code': corp_code,
                    'bgn_de': f"{year}0101",
                    'end_de': f"{year}1231",
                    'page_no': 1,
                    'page_count': 100
                }
                
                print(f"Searching shareholder meeting disclosures for {corp_code} in {year}")
                response = requests.get(url, params=params, timeout=15)
                
                if response.status_code != 200:
                    continue
                    
                data = response.json()
                
                if data.get('status') == '000' and data.get('list'):
                    meeting_disclosures = []
                    
                    for item in data['list']:
                        report_nm = item.get('report_nm', '').strip()
                        rcept_dt = item.get('rcept_dt', '')
                        
                        # 주주총회 관련 공시 찾기
                        meeting_keywords = ['주주총회소집공고', '정기주주총회결과', '주주총회결과']
                        if any(keyword in report_nm for keyword in meeting_keywords):
                            meeting_disclosures.append({
                                'report_nm': report_nm,
                                'rcept_dt': rcept_dt,
                                'rcept_no': item.get('rcept_no', ''),
                                'year': year
                            })
                    
                    if meeting_disclosures:
                        # 가장 최근 주주총회 공시 선택
                        latest_meeting = max(meeting_disclosures, key=lambda x: x['rcept_dt'])
                        print(f"✓ Found shareholder meeting: {latest_meeting['report_nm']} on {latest_meeting['rcept_dt']}")
                        
                        # 주주총회 공시 문서에서 배당 정보 파싱
                        meeting_dates = self._parse_dividend_document(latest_meeting['rcept_no'])
                        if meeting_dates:
                            meeting_dates['from_shareholder_meeting'] = True
                            meeting_dates['meeting_report'] = latest_meeting['report_nm']
                            print(f"✓ Parsed dates from shareholder meeting: {meeting_dates}")
                            return meeting_dates
                        
                        # 문서 파싱이 실패한 경우 주주총회 날짜 기반 추정
                        meeting_date = latest_meeting['rcept_dt']
                        meeting_year = int(meeting_date[:4])
                        meeting_month = int(meeting_date[4:6])
                        
                        # 주주총회는 보통 3-4월에 열리고, 지급은 1개월 이내
                        if 3 <= meeting_month <= 5:
                            # 정기 주주총회 (3-5월) -> 연말 배당
                            base_date = f"{meeting_year - 1}-12-31"
                            # 주주총회 후 1개월 이내 지급
                            payment_month = meeting_month + 1 if meeting_month < 12 else 1
                            payment_year = meeting_year if meeting_month < 12 else meeting_year + 1
                            payment_date = f"{payment_year}-{payment_month:02d}-30"
                        else:
                            # 기타 주주총회
                            base_date = f"{meeting_year}-12-31"
                            payment_date = f"{meeting_year + 1}-04-30"
                        
                        result = {
                            'base_date': base_date,
                            'payment_date': payment_date,
                            'from_shareholder_meeting': True,
                            'meeting_date': meeting_date,
                            'meeting_report': latest_meeting['report_nm'],
                            'estimated_from_meeting': True
                        }
                        
                        print(f"Estimated dates from shareholder meeting timing: {result}")
                        return result
            
            return {}
            
        except Exception as e:
            print(f"Error searching shareholder meeting disclosures: {e}")
            return {}
    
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
    
    def _parse_date(self, date_str):
        """날짜 파싱 (강화된 버전)"""
        try:
            if not date_str or date_str.strip() in ['-', '', '없음', 'N/A', '미정', '미확정']:
                return None
                
            # 다양한 날짜 형식 지원
            date_patterns = [
                r'(\d{4})[.-](\d{1,2})[.-](\d{1,2})',     # 2026-12-31, 2026.12.31
                r'(\d{4})/(\d{1,2})/(\d{1,2})',          # 2026/12/31
                r'(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일',  # 2026년 12월 31일
                r'(\d{4})년(\d{1,2})월(\d{1,2})일',       # 2026년12월31일
                r'(\d{4})\.(\d{1,2})\.(\d{1,2})',        # 2026.12.31
                r'(\d{4})-(\d{1,2})-(\d{1,2})',          # 2026-12-31
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, str(date_str))
                if match:
                    year, month, day = match.groups()
                    try:
                        # 유효한 날짜인지 확인
                        year_int = int(year)
                        month_int = int(month)
                        day_int = int(day)
                        
                        if (1 <= month_int <= 12 and 1 <= day_int <= 31 and 
                            2020 <= year_int <= 2030):  # 합리적인 연도 범위
                            formatted_date = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                            print(f"Parsed date: '{date_str}' -> '{formatted_date}'")
                            return formatted_date
                    except ValueError:
                        continue
            
            print(f"Could not parse date: '{date_str}'")
            return None
            
        except Exception as e:
            print(f"Error parsing date '{date_str}': {e}")
            return None