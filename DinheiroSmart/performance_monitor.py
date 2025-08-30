"""
Monitor de performance para a função de redistribuição IA
"""

import time
import logging
from functools import wraps
from typing import Dict, Any
import streamlit as st

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """Monitor de performance para análise IA"""
    
    def __init__(self):
        self.metrics = {}
        self.start_time = None
    
    def start_analysis(self):
        """Inicia monitoramento da análise"""
        self.start_time = time.time()
        self.metrics = {
            'total_assets': 0,
            'filtered_assets': 0,
            'ml_predictions': 0,
            'cache_hits': 0,
            'errors': 0
        }
    
    def record_asset_analyzed(self):
        """Registra análise de um ativo"""
        self.metrics['total_assets'] += 1
    
    def record_asset_filtered(self):
        """Registra ativo filtrado"""
        self.metrics['filtered_assets'] += 1
    
    def record_ml_prediction(self):
        """Registra predição ML"""
        self.metrics['ml_predictions'] += 1
    
    def record_cache_hit(self):
        """Registra hit no cache"""
        self.metrics['cache_hits'] += 1
    
    def record_error(self):
        """Registra erro"""
        self.metrics['errors'] += 1
    
    def finish_analysis(self) -> Dict[str, Any]:
        """Finaliza análise e retorna métricas"""
        if self.start_time:
            duration = time.time() - self.start_time
            self.metrics['duration_seconds'] = round(duration, 2)
            self.metrics['assets_per_second'] = round(
                self.metrics['total_assets'] / duration if duration > 0 else 0, 2
            )
        
        return self.metrics.copy()
    
    def show_performance_summary(self):
        """Mostra resumo de performance no Streamlit"""
        if not self.metrics:
            return
        
        with st.expander("📊 Performance da Análise IA"):
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Ativos Analisados", self.metrics.get('total_assets', 0))
            with col2:
                st.metric("Ativos Filtrados", self.metrics.get('filtered_assets', 0))
            with col3:
                st.metric("Predições ML", self.metrics.get('ml_predictions', 0))
            with col4:
                st.metric("Duração (s)", self.metrics.get('duration_seconds', 0))
            
            if self.metrics.get('errors', 0) > 0:
                st.warning(f"⚠️ {self.metrics['errors']} erros durante a análise")

# Instância global
performance_monitor = PerformanceMonitor()

def monitor_performance(func):
    """Decorator para monitorar performance de funções"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            logger.info(f"{func.__name__} executado em {duration:.2f}s")
            return result
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"{func.__name__} falhou após {duration:.2f}s: {e}")
            raise
    return wrapper