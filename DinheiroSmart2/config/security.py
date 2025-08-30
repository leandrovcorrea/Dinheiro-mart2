import os
import jwt
import bcrypt
from datetime import datetime, timedelta
from functools import wraps
import streamlit as st
from cryptography.fernet import Fernet
import logging

logger = logging.getLogger(__name__)

# Security configuration
SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY', Fernet.generate_key())
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24

class SecurityManager:
    def __init__(self):
        self.fernet = Fernet(ENCRYPTION_KEY)
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    def generate_token(self, user_id: int, email: str) -> str:
        """Generate JWT token"""
        payload = {
            'user_id': user_id,
            'email': email,
            'exp': datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS),
            'iat': datetime.utcnow()
        }
        return jwt.encode(payload, SECRET_KEY, algorithm=JWT_ALGORITHM)
    
    def verify_token(self, token: str) -> dict:
        """Verify JWT token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[JWT_ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            raise Exception("Token expired")
        except jwt.InvalidTokenError:
            raise Exception("Invalid token")
    
    def encrypt_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        return self.fernet.encrypt(data.encode()).decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        return self.fernet.decrypt(encrypted_data.encode()).decode()

def require_auth(func):
    """Decorator to require authentication"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'user_token' not in st.session_state:
            st.error("Acesso negado. Faça login primeiro.")
            st.stop()
        
        try:
            security = SecurityManager()
            payload = security.verify_token(st.session_state.user_token)
            st.session_state.user_id = payload['user_id']
            st.session_state.user_email = payload['email']
            return func(*args, **kwargs)
        except Exception as e:
            logger.warning(f"Authentication failed: {e}")
            st.error("Sessão expirada. Faça login novamente.")
            del st.session_state.user_token
            st.stop()
    
    return wrapper

def validate_input(data: str, max_length: int = 255) -> str:
    """Validate and sanitize input data"""
    if not data:
        raise ValueError("Input cannot be empty")
    
    # Remove potentially dangerous characters
    dangerous_chars = ['<', '>', '"', "'", '&', ';', '(', ')', '|', '`']
    for char in dangerous_chars:
        data = data.replace(char, '')
    
    if len(data) > max_length:
        raise ValueError(f"Input too long. Maximum {max_length} characters allowed")
    
    return data.strip()

# Rate limiting
class RateLimiter:
    def __init__(self):
        self.requests = {}
    
    def is_allowed(self, key: str, max_requests: int = 100, window_minutes: int = 60) -> bool:
        """Check if request is within rate limit"""
        now = datetime.now()
        window_start = now - timedelta(minutes=window_minutes)
        
        if key not in self.requests:
            self.requests[key] = []
        
        # Clean old requests
        self.requests[key] = [req_time for req_time in self.requests[key] if req_time > window_start]
        
        if len(self.requests[key]) >= max_requests:
            return False
        
        self.requests[key].append(now)
        return True

security_manager = SecurityManager()
rate_limiter = RateLimiter()