from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
from datetime import datetime, timedelta
import os
import json
from pathlib import Path
import re
from naver_finance import NaverStockPriceFetcher

app = Flask(__name__)
CORS(app)

# 네이버 금융 fetcher 인스턴스
price_fetcher = NaverStockPriceFetcher()

# ===== 설정 =====
DART_API_KEY = os.environ.get('DART_API_KEY', 'YOUR_API_KEY_HERE')
CACHE_DIR = Path('/app/cache')
CACHE_DIR.mkdir(exist_ok=True)

# ===== 데이터 로드 =====
# 기본 종목 리스트 로드
try:
    with open('data/default_stocks.json', 'r', encoding='utf-8') as f:
        DEFAULT_STOCKS = json.load(f)['stocks']
    print(f"Loaded {len(DEFAULT_STOCKS)} default stocks")
except Exception as e:
    print(f"Error loading default stocks: {e}")
    DEFAULT_STOCKS = []

# 종목코드 매핑 로드
try:
    with open('data/stock_codes.json', 'r', encoding='utf-8') as f:
        stock_data = json.load(f)['stocks']
        STOCK_CODE_MAP = {name: info['code'] for name, info in stock_data.items()}
        STOCK_INFO_MAP = {name: info for name, info in stock_data.items()}
    print(f"Loaded {len(STOCK_CODE_MAP)} stock codes")
except Exception as e:
    print(f"Error loading stock codes: {e}")
    STOCK_CODE_MAP = {}
    STOCK_INFO_MAP = {}

# 임시 주가/지표 데이터 (실제로는 DART API나 다른 소스에서 가져와야 함)
STOCK_PRICES = {
    '024110': {'price': 15000, 'per': 5.8, 'pbr': 0.4, 'roe': 7.2},  # 기업은행
    '029780': {'price': 32000, 'per': 6.5, 'pbr': 0.5, 'roe': 8.1},  # 삼성카드
    '032640': {'price': 9800, 'per': 10.2, 'pbr': 0.6, 'roe': 6.0},  # LG유플러스
    '005930': {'price': 72000, 'per': 12.5, 'pbr': 1.2, 'roe': 10.5},  # 삼성전자
    '017670': {'price': 50000, 'per': 8.9, 'pbr': 0.7, 'roe': 8.3},  # SK텔레콤
    '005380': {'price': 240000, 'per': 5.2, 'pbr': 0.8, 'roe': 15.2},  # 현대차
    '030200': {'price': 35000, 'per': 9.2, 'pbr': 0.5, 'roe': 5.8},  # KT
    '105560': {'price': 65000, 'per': 5.5, 'pbr': 0.5, 'roe': 9.2},  # KB금융
    '086790': {'price': 55000, 'per': 4.8, 'pbr': 0.4, 'roe': 8.9},  # 하나금융지주
}

# ===== 캐시 관련 함수 =====
def get_cache_file_path(stock_name):
    """캐시 파일 경로 생성"""
    return CACHE_DIR / f"{stock_name}.json"

def load_stock_from_cache(stock_name):
    """캐시에서 주식 데이터 로드"""
    try:
        cache_file = get_cache_file_path(stock_name)
        if not cache_file.exists():
            return None
            
        with open(cache_file, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
        
        # 캐시 만료 확인
        expires_at = datetime.fromisoformat(cache_data['expires_at'])
        if datetime.now() > expires_at:
            print(f"Cache expired for {stock_name}")
            return None
            
        print(f"Loaded cache for {stock_name}")
        return cache_data['data']
        
    except Exception as e:
        print(f"Error loading cache for {stock_name}: {e}")
        return None

def save_stock_to_cache(stock_name, stock_data):
    """주식 데이터를 캐시에 저장"""
    try:
        cache_file = get_cache_file_path(stock_name)
        cache_data = {
            'stock_name': stock_name,
            'data': stock_data,
            'cached_at': datetime.now().isoformat(),
            'expires_at': (datetime.now() + timedelta(hours=24)).isoformat()
        }
        
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
        
        print(f"Saved cache for {stock_name}")
        return True
    except Exception as e:
        print(f"Error saving cache for {stock_name}: {e}")
        return False

def delete_stock_cache(stock_name):
    """특정 주식의 캐시 삭제"""
    try:
        cache_file = get_cache_file_path(stock_name)
        if cache_file.exists():
            cache_file.unlink()
            print(f"Deleted cache for {stock_name}")
            return True
        return False
    except Exception as e:
        print(f"Error deleting cache for {stock_name}: {e}")
        return False

# ===== 현재가 관련 함수 =====
def get_current_price(stock_code):
    """네이버 금융에서 실시간 현재가 조회"""
    try:
        print(f"Fetching current price for {stock_code} from Naver Finance...", flush=True)
        price_info = price_fetcher.get_stock_price(stock_code)
        
        if price_info and price_info.get('price'):
            print(f"Successfully fetched price for {stock_code}: {price_info['price']:,}원", flush=True)
            return price_info['price']
        else:
            print(f"Failed to fetch price for {stock_code}, using fallback", flush=True)
            # 네이버에서 가져오지 못한 경우 기존 하드코딩 값 사용
            fallback_price = STOCK_PRICES.get(stock_code, {}).get('price', 10000)
            return fallback_price
            
    except Exception as e:
        print(f"Error fetching current price for {stock_code}: {e}", flush=True)
        # 에러 발생 시 기존 하드코딩 값 사용
        fallback_price = STOCK_PRICES.get(stock_code, {}).get('price', 10000)
        return fallback_price

def get_current_price_cached(stock_code):
    """현재가를 캐시와 함께 조회 (5분 캐시)"""
    cache_key = f"price_{stock_code}"
    cache_file = CACHE_DIR / f"{cache_key}.json"
    
    try:
        # 캐시 확인
        if cache_file.exists():
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            # 5분 캐시 확인
            cached_at = datetime.fromisoformat(cache_data['cached_at'])
            if datetime.now() - cached_at < timedelta(minutes=5):
                print(f"Using cached price for {stock_code}: {cache_data['price']:,}원", flush=True)
                return cache_data['price']
        
        # 캐시가 없거나 만료된 경우 새로 조회
        current_price = get_current_price(stock_code)
        
        # 캐시에 저장
        cache_data = {
            'stock_code': stock_code,
            'price': current_price,
            'cached_at': datetime.now().isoformat()
        }
        
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
        
        return current_price
        
    except Exception as e:
        print(f"Error in get_current_price_cached for {stock_code}: {e}", flush=True)
        # 에러 발생 시 기존 하드코딩 값 사용
        fallback_price = STOCK_PRICES.get(stock_code, {}).get('price', 10000)
        return fallback_price

# ===== 하드코딩된 배당 데이터 =====
def get_hardcoded_dividend_data(stock_code):
    """DART API에서 조회할 수 없는 종목들의 하드코딩된 배당 데이터"""
    print(f"No hardcoded data available for {stock_code}", flush=True)
    return {
        'dividend_dates': {'base': '공시전', 'ex': '공시전', 'payment': '공시전'},
        'dividend_by_year': {}
    }

# ===== DART API 관련 함수 =====
def get_corp_code(stock_code):
    """주식 코드로 기업코드 조회"""
    for name, info in STOCK_INFO_MAP.items():
        if info.get('code') == stock_code:
            return info.get('corp_code')
    return None

def get_dividend_data_from_dart(corp_code):
    """OpenDart API에서 배당 데이터 조회 (alotMatter - 배당에 관한 사항)"""
    if not corp_code:
        print(f"No corp_code provided", flush=True)
        return None
    
    print(f"Fetching dividend data from DART for corp_code: {corp_code}", flush=True)
    current_year = datetime.now().year
    
    result = {
        'dividend_dates': {'base': '공시전', 'ex': '공시전', 'payment': '공시전'},
        'dividend_by_year': {}
    }
    
    # DART 배당 정보 API 호출 (alotMatter - 배당에 관한 사항)
    url = "https://opendart.fss.or.kr/api/alotMatter.json"
    
    # 최근 3년간의 사업보고서 조회
    for year in range(current_year - 3, current_year):
        params = {
            'crtfc_key': DART_API_KEY,
            'corp_code': corp_code,
            'bsns_year': str(year),  # 사업연도
            'reprt_code': '11011'    # 사업보고서
        }
        
        print(f"Requesting DART API for year {year}", flush=True)
        
        try:
            response = requests.get(url, params=params, timeout=10)
            print(f"Response status code: {response.status_code}", flush=True)
            
            if response.status_code != 200:
                print(f"Bad status code for year {year}: {response.status_code}", flush=True)
                continue
                
            data = response.json()
            print(f"DART response for {year}: status={data.get('status')}, message={data.get('message')}", flush=True)
            
            if data.get('status') == '000' and data.get('list'):
                print(f"Found {len(data.get('list'))} items for year {year}", flush=True)
                
                # 배당 데이터 파싱
                for item in data.get('list', []):
                    se = item.get('se', '')  # 항목명
                    
                    # "주당 현금배당금(원)" 항목 찾기
                    if '주당 현금배당금' in se and '원' in se:
                        thstrm = item.get('thstrm', '0')
                        print(f"Found dividend item: {se} = {thstrm}", flush=True)
                        
                        if thstrm and thstrm != '-':
                            # 숫자만 추출 (쉼표 제거)
                            dividend_str = thstrm.replace(',', '')
                            try:
                                dividend_amount = float(dividend_str)
                                if dividend_amount > 0:
                                    result['dividend_by_year'][year] = dividend_amount
                                    print(f"Successfully parsed dividend for {year}: {dividend_amount}원", flush=True)
                                    break  # 첫 번째 주당 현금배당금 찾았으면 종료
                            except ValueError as e:
                                print(f"Error parsing dividend amount '{dividend_str}': {e}", flush=True)
                                
            elif data.get('status') == '013':
                print(f"No data found for {year} (status 013)", flush=True)
            else:
                print(f"Unexpected response for {year}: status={data.get('status')}", flush=True)
                
        except requests.RequestException as e:
            print(f"Request error for year {year}: {e}", flush=True)
            continue
        except Exception as e:
            print(f"Unexpected error for year {year}: {e}", flush=True)
            continue
    
    # 올해는 아직 사업보고서가 없으므로 고시전
    result['dividend_by_year'][current_year] = "고시전"
    
    # 누락된 연도는 미정 처리
    for year in range(current_year - 3, current_year):
        if year not in result['dividend_by_year']:
            result['dividend_by_year'][year] = "미정"
    
    print(f"Final dividend data: {result['dividend_by_year']}", flush=True)
    return result

# ===== 재무 데이터 조회 =====
def get_financial_data(stock_code):
    """종목 재무 데이터 조회"""
    try:
        print(f"get_financial_data called for {stock_code}", flush=True)
        # DART에서 배당 데이터 가져오기
        corp_code = get_corp_code(stock_code)
        print(f"corp_code for {stock_code}: {corp_code}", flush=True)
        dart_data = {
            'dividend_dates': {'base': '공시전', 'ex': '공시전', 'payment': '공시전'},
            'dividend_by_year': {}
        }
        
        if corp_code:
            print(f"Calling get_dividend_data_from_dart", flush=True)
            dart_result = get_dividend_data_from_dart(corp_code)
            if dart_result:
                dart_data = dart_result
                print(f"DART data received: {dart_data}", flush=True)
        else:
            # corp_code가 없는 경우 하드코딩된 배당 데이터 사용 (기업은행 등)
            print(f"No corp_code found for {stock_code}, using hardcoded dividend data", flush=True)
            dart_data = get_hardcoded_dividend_data(stock_code)
        
        # 배당 데이터를 날짜별 딕셔너리로 변환
        dividends_dict = {}
        for year, dividend_amount in dart_data['dividend_by_year'].items():
            if dividend_amount not in ["고시전", "미정"] and isinstance(dividend_amount, (int, float)):
                dividend_date = datetime(int(year), 12, 15)
                dividends_dict[dividend_date.isoformat()] = float(dividend_amount)
        
        # 실시간 현재가 조회 (캐시 포함)
        current_price = get_current_price_cached(stock_code)
        
        # 기타 지표 데이터 (하드코딩)
        price_info = STOCK_PRICES.get(stock_code, {
            'per': 10.0,
            'pbr': 1.0,
            'roe': 8.0
        })
        price_info['price'] = current_price
        
        return {
            'dividends': dividends_dict,
            'per': price_info['per'],
            'pbr': price_info['pbr'],
            'roe': price_info['roe'],
            'current_price': price_info['price'],
            'dividend_dates': dart_data['dividend_dates'],
            'dart_dividend_by_year': dart_data['dividend_by_year']
        }
        
    except Exception as e:
        print(f"Error in get_financial_data: {e}")
        return None

def get_financial_data_with_cache(stock_name, stock_code, force_refresh=False):
    """캐시를 사용한 재무 데이터 조회"""
    # 강제 새로고침이 아니면 캐시 확인
    if not force_refresh:
        cached_data = load_stock_from_cache(stock_name)
        if cached_data:
            return cached_data
    
    # 새 데이터 가져오기
    fresh_data = get_financial_data(stock_code)
    if fresh_data:
        save_stock_to_cache(stock_name, fresh_data)
    
    return fresh_data

# ===== 배당 요약 생성 =====
def create_dividend_summary(financial_data):
    """배당 요약 정보 생성"""
    current_year = datetime.now().year
    dividend_summary = {
        'year_3_ago': {'year': current_year - 3, 'dividend': 0, 'status': '미정'},
        'year_2_ago': {'year': current_year - 2, 'dividend': 0, 'status': '미정'},
        'year_1_ago': {'year': current_year - 1, 'dividend': 0, 'status': '미정'},
        'current_year': {'year': current_year, 'dividend': 0, 'status': '고시전'}
    }
    
    # DART 배당 데이터로 업데이트
    dart_data = financial_data.get('dart_dividend_by_year', {})
    for year, amount in dart_data.items():
        year = int(year) if isinstance(year, str) else year
        
        if amount == "고시전":
            status = '고시전'
            amount = 0
        elif amount == "미정":
            status = '미정'
            amount = 0
        else:
            status = '확정' if year < current_year else '공시완료'
            amount = float(amount) if amount else 0
        
        if year == current_year - 3:
            dividend_summary['year_3_ago'] = {'year': year, 'dividend': amount, 'status': status}
        elif year == current_year - 2:
            dividend_summary['year_2_ago'] = {'year': year, 'dividend': amount, 'status': status}
        elif year == current_year - 1:
            dividend_summary['year_1_ago'] = {'year': year, 'dividend': amount, 'status': status}
        elif year == current_year:
            dividend_summary['current_year'] = {'year': year, 'dividend': amount, 'status': status}
    
    return dividend_summary

# ===== API 엔드포인트 =====
@app.route('/api/default_portfolio', methods=['GET'])
def get_default_portfolio():
    """기본 종목 리스트와 데이터 반환"""
    try:
        results = []
        
        for stock_name in DEFAULT_STOCKS:
            stock_code = STOCK_CODE_MAP.get(stock_name)
            if not stock_code:
                results.append({
                    'name': stock_name,
                    'error': '종목코드를 찾을 수 없습니다'
                })
                continue
            
            # 재무 데이터 가져오기 (캐시 사용)
            financial_data = get_financial_data_with_cache(stock_name, stock_code)
            
            if financial_data:
                # 배당 요약 생성
                dividend_summary = create_dividend_summary(financial_data)
                
                results.append({
                    'name': stock_name,
                    'code': stock_code,
                    'current_price': financial_data['current_price'],
                    'per': financial_data['per'],
                    'pbr': financial_data['pbr'],
                    'roe': financial_data.get('roe', 'N/A'),
                    'dividend_summary': dividend_summary,
                    'dividend_dates': financial_data['dividend_dates']
                })
            else:
                results.append({
                    'name': stock_name,
                    'error': '데이터를 가져올 수 없습니다'
                })
        
        return jsonify({
            'status': 'success',
            'data': results
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/refresh_stock', methods=['POST'])
def refresh_stock():
    """개별 주식 데이터 새로고침"""
    try:
        data = request.get_json()
        stock_name = data.get('stock_name')
        
        if not stock_name:
            return jsonify({
                'status': 'error',
                'message': '주식명이 필요합니다'
            }), 400
        
        stock_code = STOCK_CODE_MAP.get(stock_name)
        if not stock_code:
            return jsonify({
                'status': 'error',
                'message': '종목코드를 찾을 수 없습니다'
            }), 404
        
        # 캐시 삭제 후 새 데이터 가져오기
        delete_stock_cache(stock_name)
        
        # 현재가 캐시도 삭제
        price_cache_file = CACHE_DIR / f"price_{stock_code}.json"
        try:
            if price_cache_file.exists():
                price_cache_file.unlink()
                print(f"Deleted price cache for {stock_code}", flush=True)
        except Exception as e:
            print(f"Error deleting price cache for {stock_code}: {e}", flush=True)
        
        financial_data = get_financial_data_with_cache(stock_name, stock_code, force_refresh=True)
        
        if financial_data:
            dividend_summary = create_dividend_summary(financial_data)
            
            return jsonify({
                'status': 'success',
                'data': {
                    'name': stock_name,
                    'code': stock_code,
                    'current_price': financial_data['current_price'],
                    'per': financial_data['per'],
                    'pbr': financial_data['pbr'],
                    'roe': financial_data.get('roe', 'N/A'),
                    'dividend_summary': dividend_summary,
                    'dividend_dates': financial_data['dividend_dates']
                }
            })
        else:
            return jsonify({
                'status': 'error',
                'message': '데이터를 가져올 수 없습니다'
            }), 500
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)