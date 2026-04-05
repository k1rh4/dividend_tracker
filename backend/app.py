from flask import Flask, jsonify, request
from flask_cors import CORS
import os
from datetime import datetime, timedelta
import json
from pathlib import Path
from modules.naver_crawler import NaverFinanceCrawler
from modules.dart_api_simplified import DartAPI
from modules.cache_manager import CacheManager

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# 설정
DART_API_KEY = '1d427f061bd22e87ee89f11b7f21132b413ed0f2'
PORTFOLIO_PIN = os.getenv('PORTFOLIO_PIN', '1111')
CACHE_DIR = Path('/app/cache')
CACHE_DIR.mkdir(exist_ok=True)

# 모듈 초기화
naver_crawler = NaverFinanceCrawler()
dart_api = DartAPI(DART_API_KEY)
cache_manager = CacheManager(CACHE_DIR)

@app.route('/api/health', methods=['GET'])
def health_check():
    """서버 상태 확인"""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/stocks', methods=['GET'])
def get_stocks():
    """모든 주식 정보 조회"""
    try:
        # 강제 새로고침 파라미터 확인
        force_refresh = request.args.get('force_refresh', 'false').lower() == 'true'
        print(f"API called with force_refresh: {force_refresh}")
        
        # 강제 새로고침일 경우 PIN 검증
        if force_refresh:
            pin = request.args.get('pin', '')
            if pin != PORTFOLIO_PIN:
                return jsonify({
                    'status': 'error',
                    'message': 'PIN 번호가 올바르지 않습니다.'
                }), 403
            print("PIN verified for force refresh")
        
        # stock_codes.json 로드
        stock_codes_path = Path('/app/data/stock_codes.json')
        with open(stock_codes_path, 'r', encoding='utf-8') as f:
            stock_data = json.load(f)
        
        results = []
        # 모든 종목 처리
        for stock_name, info in stock_data['stocks'].items():
            stock_code = info['code']
            
            # 캐시 확인 (강제 새로고침이 아닌 경우에만)
            if not force_refresh:
                cached_data = cache_manager.get_stock_data(stock_code)
                if cached_data and not cache_manager.is_expired(cached_data):
                    print(f"Using cached data for {stock_name}")
                    results.append(cached_data['data'])
                    continue
            else:
                print(f"Force refreshing {stock_name} (ignoring cache)")
            
            # 새로운 데이터 수집
            print(f"Fetching new data for {stock_name} ({stock_code})")
            
            try:
                # 1. 네이버 금융에서 기본 정보 수집 (force_refresh 전달)
                stock_info = naver_crawler.get_stock_info(stock_code, stock_name, force_refresh)
                
                # 2. DART에서 배당 정보 수집 (stock_code도 전달하여 수기 날짜 매칭)
                dart_info = dart_api.get_dividend_info(
                    info.get('corp_code'), 
                    stock_code=stock_code
                ) if info.get('corp_code') else {'status': 'no_corp_code'}
                
                # 3. 데이터 통합
                dividend_history = stock_info.get('dividend_history', {})
                
                # DART에서 2026년 배당금을 가져왔다면 추가
                if dart_info.get('current_year_dividend'):
                    dividend_history['2026'] = dart_info['current_year_dividend']
                
                combined_data = {
                    'name': stock_name,
                    'code': stock_code,
                    'current_price': stock_info.get('current_price', 0),
                    'change': stock_info.get('change', ''),
                    'change_rate': stock_info.get('change_rate', ''),
                    'dividend_history': dividend_history,
                    'financials': stock_info.get('financials', {}),
                    'dart_info': {
                        'status': dart_info.get('status', 'error'),
                        'dividend_base_date': dart_info.get('dividend_base_date') or '-',
                        'dividend_payment_date': dart_info.get('dividend_payment_date') or '-'
                    },
                    'dividend_yield': calculate_dividend_yield(
                        dividend_history,
                        stock_info.get('current_price', 0)
                    ),
                    'updated_at': datetime.now().isoformat()
                }
                
                # 4. 캐시 저장
                cache_manager.save_stock_data(stock_code, combined_data)
                results.append(combined_data)
                
            except Exception as e:
                print(f"Error processing {stock_name}: {e}")
                # 기본 데이터로 대체
                default_data = {
                    'name': stock_name,
                    'code': stock_code,
                    'current_price': 0,
                    'change': '',
                    'change_rate': '',
                    'dividend_history': {},
                    'financials': {},
                    'dart_info': {'status': 'error'},
                    'dividend_yield': 0.0,
                    'updated_at': datetime.now().isoformat()
                }
                results.append(default_data)
        
        return jsonify({
            'status': 'success',
            'data': results
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/portfolio/save', methods=['POST'])
def save_portfolio():
    """포트폴리오 저장"""
    try:
        data = request.json
        portfolio_data = data.get('portfolio', {})
        
        if not portfolio_data:
            return jsonify({
                'status': 'error',
                'message': '저장할 데이터가 없습니다.'
            }), 400
        
        # 포트폴리오 파일 경로
        portfolio_file = Path('/app/portfolios/sangsup.lee.json')
        portfolio_file.parent.mkdir(exist_ok=True)
        
        # 타임스탬프와 함께 저장
        save_data = {
            'portfolio': portfolio_data,
            'saved_at': datetime.now().isoformat(),
            'version': '1.0'
        }
        
        with open(portfolio_file, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)
        
        return jsonify({
            'status': 'success',
            'message': '포트폴리오가 저장되었습니다.',
            'saved_at': save_data['saved_at']
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'저장 중 오류 발생: {str(e)}'
        }), 500

@app.route('/api/portfolio/list', methods=['GET'])
def list_portfolios():
    """포트폴리오 파일 목록 조회"""
    try:
        portfolios_dir = Path('/app/portfolios')
        portfolios_dir.mkdir(exist_ok=True)
        
        portfolio_files = []
        for file_path in portfolios_dir.glob('*.json'):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    portfolio_files.append({
                        'filename': file_path.name,
                        'name': file_path.stem,
                        'saved_at': data.get('saved_at', ''),
                        'version': data.get('version', '1.0')
                    })
            except Exception as e:
                print(f"Error reading {file_path}: {e}")
                continue
        
        portfolio_files.sort(key=lambda x: x['saved_at'], reverse=True)
        
        return jsonify({
            'status': 'success',
            'portfolios': portfolio_files
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'파일 목록 조회 중 오류 발생: {str(e)}'
        }), 500

@app.route('/api/portfolio/load', methods=['POST'])
def load_portfolio():
    """포트폴리오 불러오기 (PIN 확인 포함)"""
    try:
        data = request.json
        filename = data.get('filename', 'sangsup.lee.json')
        pin = data.get('pin', '')
        
        # PIN 확인
        if pin != PORTFOLIO_PIN:
            return jsonify({
                'status': 'error',
                'message': '잘못된 PIN 번호입니다.'
            }), 401
        
        portfolio_file = Path(f'/app/portfolios/{filename}')
        
        if not portfolio_file.exists():
            return jsonify({
                'status': 'error',
                'message': '선택된 포트폴리오 파일이 없습니다.'
            }), 404
        
        with open(portfolio_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return jsonify({
            'status': 'success',
            'portfolio': data.get('portfolio', {}),
            'saved_at': data.get('saved_at'),
            'message': f'{filename} 포트폴리오를 불러왔습니다.'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'불러오기 중 오류 발생: {str(e)}'
        }), 500

@app.route('/api/refresh/<stock_code>', methods=['POST'])
def refresh_stock(stock_code):
    """개별 주식 정보 새로고침"""
    try:
        # 캐시 삭제
        cache_manager.clear_stock_cache(stock_code)
        
        # 새로운 데이터 수집 로직은 /api/stocks와 동일
        # ... (여기에 개별 주식 새로고침 로직 추가)
        
        return jsonify({
            'status': 'success',
            'message': f'{stock_code} refreshed'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

def calculate_dividend_yield(dividend_history, current_price):
    """배당률 계산 (2026년 기준)"""
    if not current_price or current_price <= 0:
        return 0.0
    
    # 2026년 배당금을 우선 사용 (현재는 2025년 데이터 사용)
    dividend_2026 = dividend_history.get('2026', 0)
    if dividend_2026 and dividend_2026 > 0:
        return round((dividend_2026 / current_price) * 100, 2)
    
    # 2026년 데이터가 없으면 2025년 사용
    dividend_2025 = dividend_history.get('2025', 0)
    if dividend_2025 and dividend_2025 > 0:
        return round((dividend_2025 / current_price) * 100, 2)
    
    # 2025년 데이터가 없으면 2024년 사용
    dividend_2024 = dividend_history.get('2024', 0)
    if dividend_2024 and dividend_2024 > 0:
        return round((dividend_2024 / current_price) * 100, 2)
    
    # 2024년도 없으면 2023년 사용
    dividend_2023 = dividend_history.get('2023', 0)
    if dividend_2023 and dividend_2023 > 0:
        return round((dividend_2023 / current_price) * 100, 2)
    
    return 0.0

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)