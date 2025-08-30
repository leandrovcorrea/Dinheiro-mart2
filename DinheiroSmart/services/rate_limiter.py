"""Rate limiter para controle de requisições"""
import time
from typing import Dict, List
from functools import wraps

class RateLimiter:
    def __init__(self):
        self.requests: Dict[str, List[float]] = {}
    
    def is_allowed(self, key: str, max_requests: int = 100, window: int = 3600) -> bool:
        """Verifica se requisição é permitida"""
        current_time = time.time()
        
        if key not in self.requests:
            self.requests[key] = []
        
        # Remove requisições antigas
        self.requests[key] = [
            req_time for req_time in self.requests[key]
            if current_time - req_time < window
        ]
        
        # Verifica limite
        if len(self.requests[key]) >= max_requests:
            return False
        
        # Adiciona nova requisição
        self.requests[key].append(current_time)
        return True
    
    def get_remaining(self, key: str, max_requests: int = 100, window: int = 3600) -> int:
        """Retorna número de requisições restantes"""
        current_time = time.time()
        
        if key not in self.requests:
            return max_requests
        
        # Remove requisições antigas
        self.requests[key] = [
            req_time for req_time in self.requests[key]
            if current_time - req_time < window
        ]
        
        return max(0, max_requests - len(self.requests[key]))
    
    def reset(self, key: str):
        """Reseta contador para uma chave"""
        if key in self.requests:
            del self.requests[key]

# Instância global
rate_limiter = RateLimiter()

def limit_requests(max_requests: int = 100, window: int = 3600, key_func=None):
    """Decorator para limitar requisições"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Determina chave para rate limiting
            if key_func:
                key = key_func(*args, **kwargs)
            else:
                key = f"{func.__name__}_default"
            
            if not rate_limiter.is_allowed(key, max_requests, window):
                raise Exception(f"Rate limit exceeded for {key}")
            
            return func(*args, **kwargs)
        return wrapper
    return decorator