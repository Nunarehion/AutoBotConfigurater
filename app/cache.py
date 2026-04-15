# cache.py
import json
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional
from config import CACHE_DIR, CACHE_TTL

class DictionaryCache:
    def __init__(self):
        self.cache = {}
        self._load_cache_index()
    
    def _get_cache_key(self, name: str, params: dict = None) -> str:
        key = name
        if params:
            key += json.dumps(params, sort_keys=True)
        return hashlib.md5(key.encode()).hexdigest()
    
    def _load_cache_index(self):
        index_file = CACHE_DIR / "cache_index.json"
        if index_file.exists():
            with open(index_file, 'r') as f:
                self.cache = json.load(f)
    
    def _save_cache_index(self):
        index_file = CACHE_DIR / "cache_index.json"
        with open(index_file, 'w') as f:
            json.dump(self.cache, f, indent=2)
    
    def get(self, name: str, params: dict = None) -> Optional[Any]:
        key = self._get_cache_key(name, params)
        if key in self.cache:
            cache_file = CACHE_DIR / f"{key}.json"
            if cache_file.exists():
                # check TTL
                cached_time = datetime.fromisoformat(self.cache[key]['timestamp'])
                if datetime.now() - cached_time < timedelta(seconds=CACHE_TTL):
                    with open(cache_file, 'r') as f:
                        return json.load(f)
        return None
    
    def set(self, name: str, data: Any, params: dict = None):
        key = self._get_cache_key(name, params)
        cache_file = CACHE_DIR / f"{key}.json"
        with open(cache_file, 'w') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        self.cache[key] = {
            'name': name,
            'params': params,
            'timestamp': datetime.now().isoformat()
        }
        self._save_cache_index()
    
    def clear(self):
        for file in CACHE_DIR.glob("*.json"):
            if file.name != "cache_index.json":
                file.unlink()
        self.cache = {}
        self._save_cache_index()