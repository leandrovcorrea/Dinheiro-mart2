"""Serviço de segurança avançado"""
import hashlib
import secrets
import time
from typing import Dict, Optional
import bcrypt

class SecurityService:
    def __init__(self):
        self.failed_attempts: Dict[str, list] = {}
        self.blocked_ips: Dict[str, float] = {}
        self.session_tokens: Dict[str, dict] = {}
    
    def hash_password(self, password: str) -> str:
        """Hash seguro de senha"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verifica senha"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        except:
            return False
    
    def generate_token(self) -> str:
        """Gera token seguro"""
        return secrets.token_urlsafe(32)
    
    def is_ip_blocked(self, ip: str) -> bool:
        """Verifica se IP está bloqueado"""
        if ip in self.blocked_ips:
            if time.time() < self.blocked_ips[ip]:
                return True
            else:
                del self.blocked_ips[ip]
        return False
    
    def record_failed_attempt(self, ip: str):
        """Registra tentativa de login falhada"""
        current_time = time.time()
        
        if ip not in self.failed_attempts:
            self.failed_attempts[ip] = []
        
        # Remove tentativas antigas (mais de 15 minutos)
        self.failed_attempts[ip] = [
            attempt for attempt in self.failed_attempts[ip]
            if current_time - attempt < 900
        ]
        
        self.failed_attempts[ip].append(current_time)
        
        # Bloqueia após 5 tentativas
        if len(self.failed_attempts[ip]) >= 5:
            self.blocked_ips[ip] = current_time + 3600  # Bloqueia por 1 hora
    
    def clear_failed_attempts(self, ip: str):
        """Limpa tentativas falhadas após login bem-sucedido"""
        if ip in self.failed_attempts:
            del self.failed_attempts[ip]
    
    def create_session(self, user_email: str) -> str:
        """Cria sessão de usuário"""
        token = self.generate_token()
        self.session_tokens[token] = {
            'user_email': user_email,
            'created_at': time.time(),
            'expires_at': time.time() + 86400  # 24 horas
        }
        return token
    
    def validate_session(self, token: str) -> Optional[str]:
        """Valida sessão e retorna email do usuário"""
        if token in self.session_tokens:
            session = self.session_tokens[token]
            if time.time() < session['expires_at']:
                return session['user_email']
            else:
                del self.session_tokens[token]
        return None
    
    def revoke_session(self, token: str):
        """Revoga sessão"""
        if token in self.session_tokens:
            del self.session_tokens[token]
    
    def sanitize_input(self, text: str) -> str:
        """Sanitiza entrada do usuário"""
        if not isinstance(text, str):
            return ""
        
        # Remove caracteres perigosos
        dangerous_chars = ['<', '>', '"', "'", '&', ';', '(', ')', '|', '`']
        for char in dangerous_chars:
            text = text.replace(char, '')
        
        return text.strip()

# Instância global
security = SecurityService()