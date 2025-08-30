"""Serviço de cache avançado"""
import time
import pickle
import os
from typing import Any, Optional
from functools import wraps

class CacheService:
    def __init__(self, cache_dir="cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
    
    def _get_cache_path(self, key: str) -> str:
        return os.path.join(self.cache_dir, f"{key}.cache")
    
    def get(self, key: str) -> Optional[Any]:
        """Recupera item do cache"""
        try:
            cache_path = self._get_cache_path(key)
            if os.path.exists(cache_path):
                with open(cache_path, 'rb') as f:
                    data = pickle.load(f)
                    if data['expires'] > time.time():
                        return data['value']
                    else:
                        os.remove(cache_path)
        except:
            pass
        return None
    
    def set(self, key: str, value: Any, ttl: int = 3600):
        """Armazena item no cache"""
        try:
            cache_path = self._get_cache_path(key)
            data = {
                'value': value,
                'expires': time.time() + ttl
            }
            with open(cache_path, 'wb') as f:
                pickle.dump(data, f)
        except:
            pass
    
    def delete(self, key: str):
        """Remove item do cache"""
        try:
            cache_path = self._get_cache_path(key)
            if os.path.exists(cache_path):
                os.remove(cache_path)
        except:
            pass
    
    def clear(self):
        """Limpa todo o cache"""
        try:
            for file in os.listdir(self.cache_dir):
                if file.endswith('.cache'):
                    os.remove(os.path.join(self.cache_dir, file))
        except:
            pass

# Instância global
cache = CacheService()

def cached(ttl: int = 3600):
    """Decorator para cache automático"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Cria chave única baseada na função e argumentos
            key = f"{func.__name__}_{hash(str(args) + str(kwargs))}"
            
            # Tenta recuperar do cache
            result = cache.get(key)
            if result is not None:
                return result
            
            # Executa função e armazena no cache
            result = func(*args, **kwargs)
            cache.set(key, result, ttl)
            return result
        return wrapper
    return decorator