#!/usr/bin/env python3
"""
캐시된 배당 날짜 수기 업데이트 스크립트
"""
import json
import os
from pathlib import Path

# 수기로 입력할 정확한 배당 일정 (예시)
DIVIDEND_DATES = {
    "005930": {  # 삼성전자
        "dividend_base_date": "2025-12-31",
        "dividend_payment_date": "2026-03-27"
    },
    "000660": {  # SK하이닉스
        "dividend_base_date": "2025-12-31",
        "dividend_payment_date": "2026-04-15"
    },
    "051910": {  # LG화학
        "dividend_base_date": "2025-12-31",
        "dividend_payment_date": "2026-04-20"
    },
    "086790": {  # 하나금융지주
        "dividend_base_date": "2025-12-31",
        "dividend_payment_date": "2026-04-10"
    },
    "017670": {  # SK텔레콤
        "dividend_base_date": "2025-12-31",
        "dividend_payment_date": "2026-05-04"
    },
    # 더 추가하려면 여기에 작성
}

def update_cache_dates():
    cache_dir = Path('/app/cache')
    
    for stock_code, dates in DIVIDEND_DATES.items():
        cache_file = cache_dir / f"{stock_code}.json"
        
        if cache_file.exists():
            # 기존 캐시 데이터 읽기
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            # 날짜 정보 업데이트
            if 'dart_info' in cache_data['data']:
                cache_data['data']['dart_info']['dividend_base_date'] = dates['dividend_base_date']
                cache_data['data']['dart_info']['dividend_payment_date'] = dates['dividend_payment_date']
                cache_data['data']['dart_info']['manually_updated'] = True
                
                # 캐시 파일 다시 저장
                with open(cache_file, 'w', encoding='utf-8') as f:
                    json.dump(cache_data, f, ensure_ascii=False, indent=2)
                
                print(f"✓ Updated {stock_code}: base={dates['dividend_base_date']}, payment={dates['dividend_payment_date']}")
        else:
            print(f"✗ Cache file not found for {stock_code}")

if __name__ == "__main__":
    print("=== 배당 날짜 수기 업데이트 시작 ===")
    update_cache_dates()
    print("=== 업데이트 완료 ===")