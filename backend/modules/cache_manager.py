"""
캐시 관리 모듈
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

class CacheManager:
    def __init__(self, cache_dir):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
        # 캐시 만료 시간 (시간 단위)
        self.cache_expiry_hours = 24
        
    def get_stock_data(self, stock_code):
        """주식 데이터 캐시 조회"""
        try:
            cache_file = self.cache_dir / f"{stock_code}.json"
            
            if not cache_file.exists():
                return None
            
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            return cache_data
            
        except Exception as e:
            print(f"Error reading cache for {stock_code}: {e}")
            return None
    
    def save_stock_data(self, stock_code, data):
        """주식 데이터 캐시 저장"""
        try:
            cache_file = self.cache_dir / f"{stock_code}.json"
            
            # 캐시 메타데이터 추가
            cache_data = {
                'stock_code': stock_code,
                'data': data,
                'cached_at': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(hours=self.cache_expiry_hours)).isoformat()
            }
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            
            print(f"Cache saved for {stock_code}")
            return True
            
        except Exception as e:
            print(f"Error saving cache for {stock_code}: {e}")
            return False
    
    def is_expired(self, cache_data):
        """캐시 만료 확인"""
        try:
            expires_at = datetime.fromisoformat(cache_data.get('expires_at', ''))
            return datetime.now() > expires_at
        except:
            return True
    
    def clear_stock_cache(self, stock_code):
        """특정 주식 캐시 삭제"""
        try:
            cache_file = self.cache_dir / f"{stock_code}.json"
            if cache_file.exists():
                cache_file.unlink()
                print(f"Cache cleared for {stock_code}")
                return True
            return False
        except Exception as e:
            print(f"Error clearing cache for {stock_code}: {e}")
            return False
    
    def clear_all_cache(self):
        """모든 캐시 삭제"""
        try:
            cache_files = list(self.cache_dir.glob("*.json"))
            for cache_file in cache_files:
                cache_file.unlink()
            
            print(f"Cleared {len(cache_files)} cache files")
            return True
            
        except Exception as e:
            print(f"Error clearing all cache: {e}")
            return False
    
    def get_cache_status(self):
        """캐시 상태 조회"""
        try:
            cache_files = list(self.cache_dir.glob("*.json"))
            total_files = len(cache_files)
            
            valid_files = 0
            expired_files = 0
            
            for cache_file in cache_files:
                try:
                    with open(cache_file, 'r', encoding='utf-8') as f:
                        cache_data = json.load(f)
                    
                    if self.is_expired(cache_data):
                        expired_files += 1
                    else:
                        valid_files += 1
                        
                except:
                    expired_files += 1
            
            return {
                'total_files': total_files,
                'valid_files': valid_files,
                'expired_files': expired_files,
                'cache_dir': str(self.cache_dir)
            }
            
        except Exception as e:
            print(f"Error getting cache status: {e}")
            return {
                'total_files': 0,
                'valid_files': 0,
                'expired_files': 0,
                'cache_dir': str(self.cache_dir)
            }