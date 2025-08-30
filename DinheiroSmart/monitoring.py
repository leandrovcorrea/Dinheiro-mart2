"""
Sistema de monitoramento e métricas para o Dinheiro Smart
"""
import time
import psutil
import logging
from datetime import datetime, timedelta
from typing import Dict, List
import threading
from collections import defaultdict, deque
import streamlit as st

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """Monitor de performance da aplicação"""
    
    def __init__(self):
        self.metrics = defaultdict(list)
        self.request_times = deque(maxlen=1000)  # Últimas 1000 requisições
        self.error_count = defaultdict(int)
        self.start_time = datetime.now()
        self.active_users = set()
        
    def record_request(self, endpoint: str, duration: float, user_id: str = None):
        """Registra tempo de resposta de uma requisição"""
        self.metrics[f"{endpoint}_response_time"].append({
            'timestamp': datetime.now(),
            'duration': duration,
            'endpoint': endpoint
        })
        
        self.request_times.append(duration)
        
        if user_id:
            self.active_users.add(user_id)
    
    def record_error(self, error_type: str, endpoint: str = None):
        """Registra erro ocorrido"""
        key = f"{error_type}_{endpoint}" if endpoint else error_type
        self.error_count[key] += 1
        
        logger.error(f"Erro registrado: {error_type} em {endpoint}")
    
    def get_system_metrics(self) -> Dict:
        """Obtém métricas do sistema"""
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'active_connections': len(psutil.net_connections()),
            'uptime': datetime.now() - self.start_time
        }
    
    def get_app_metrics(self) -> Dict:
        """Obtém métricas da aplicação"""
        if not self.request_times:
            avg_response_time = 0
            p95_response_time = 0
        else:
            sorted_times = sorted(self.request_times)
            avg_response_time = sum(sorted_times) / len(sorted_times)
            p95_index = int(len(sorted_times) * 0.95)
            p95_response_time = sorted_times[p95_index] if p95_index < len(sorted_times) else sorted_times[-1]
        
        return {
            'total_requests': len(self.request_times),
            'avg_response_time': avg_response_time,
            'p95_response_time': p95_response_time,
            'error_rate': sum(self.error_count.values()) / max(len(self.request_times), 1),
            'active_users': len(self.active_users),
            'uptime': datetime.now() - self.start_time
        }
    
    def get_error_summary(self) -> Dict:
        """Obtém resumo de erros"""
        return dict(self.error_count)
    
    def cleanup_old_metrics(self, hours: int = 24):
        """Remove métricas antigas"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        for endpoint, metrics_list in self.metrics.items():
            self.metrics[endpoint] = [
                m for m in metrics_list 
                if m['timestamp'] > cutoff_time
            ]

class AlertManager:
    """Gerenciador de alertas do sistema"""
    
    def __init__(self, monitor: PerformanceMonitor):
        self.monitor = monitor
        self.alert_thresholds = {
            'cpu_percent': 80,
            'memory_percent': 85,
            'disk_usage': 90,
            'avg_response_time': 5.0,  # segundos
            'error_rate': 0.05  # 5%
        }
        self.alert_history = deque(maxlen=100)
        self.alert_cooldown = {}  # Para evitar spam de alertas
    
    def check_alerts(self):
        """Verifica se algum alerta deve ser disparado"""
        system_metrics = self.monitor.get_system_metrics()
        app_metrics = self.monitor.get_app_metrics()
        
        all_metrics = {**system_metrics, **app_metrics}
        
        for metric, threshold in self.alert_thresholds.items():
            if metric in all_metrics:
                value = all_metrics[metric]
                
                # Converte timedelta para segundos se necessário
                if isinstance(value, timedelta):
                    value = value.total_seconds()
                
                if value > threshold:
                    self._trigger_alert(metric, value, threshold)
    
    def _trigger_alert(self, metric: str, value: float, threshold: float):
        """Dispara um alerta"""
        alert_key = f"{metric}_{datetime.now().strftime('%Y%m%d_%H')}"
        
        # Verifica cooldown (1 alerta por hora por métrica)
        if alert_key in self.alert_cooldown:
            return
        
        alert = {
            'timestamp': datetime.now(),
            'metric': metric,
            'value': value,
            'threshold': threshold,
            'severity': self._get_severity(metric, value, threshold)
        }
        
        self.alert_history.append(alert)
        self.alert_cooldown[alert_key] = datetime.now()
        
        logger.warning(f"ALERTA: {metric} = {value:.2f} (limite: {threshold})")
        
        # Aqui você pode adicionar notificações por email, Slack, etc.
        self._send_notification(alert)
    
    def _get_severity(self, metric: str, value: float, threshold: float) -> str:
        """Determina a severidade do alerta"""
        ratio = value / threshold
        
        if ratio > 1.5:
            return "CRITICAL"
        elif ratio > 1.2:
            return "HIGH"
        else:
            return "MEDIUM"
    
    def _send_notification(self, alert: Dict):
        """Envia notificação do alerta"""
        # Implementar integração com sistemas de notificação
        # Por exemplo: email, Slack, Discord, etc.
        pass
    
    def get_active_alerts(self) -> List[Dict]:
        """Retorna alertas ativos (últimas 24h)"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        return [
            alert for alert in self.alert_history
            if alert['timestamp'] > cutoff_time
        ]

class HealthChecker:
    """Verificador de saúde da aplicação"""
    
    def __init__(self, db_manager, data_aggregator):
        self.db_manager = db_manager
        self.data_aggregator = data_aggregator
        self.last_check = None
        self.health_status = {}
    
    def run_health_check(self) -> Dict:
        """Executa verificação completa de saúde"""
        self.last_check = datetime.now()
        self.health_status = {}
        
        # Verifica banco de dados
        self.health_status['database'] = self._check_database()
        
        # Verifica provedores de dados
        self.health_status['data_providers'] = self._check_data_providers()
        
        # Verifica sistema de arquivos
        self.health_status['filesystem'] = self._check_filesystem()
        
        # Verifica conectividade de rede
        self.health_status['network'] = self._check_network()
        
        # Status geral
        all_healthy = all(
            status.get('healthy', False) 
            for status in self.health_status.values()
        )
        
        self.health_status['overall'] = {
            'healthy': all_healthy,
            'timestamp': self.last_check
        }
        
        return self.health_status
    
    def _check_database(self) -> Dict:
        """Verifica saúde do banco de dados"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute("SELECT 1")
                cursor.fetchone()
            
            return {
                'healthy': True,
                'message': 'Database connection OK',
                'response_time': 0.1  # Placeholder
            }
            
        except Exception as e:
            return {
                'healthy': False,
                'message': f'Database error: {str(e)}',
                'error': str(e)
            }
    
    def _check_data_providers(self) -> Dict:
        """Verifica saúde dos provedores de dados"""
        try:
            provider_status = self.data_aggregator.get_provider_status()
            
            healthy_providers = sum(1 for p in provider_status if p['available'])
            total_providers = len(provider_status)
            
            return {
                'healthy': healthy_providers > 0,
                'message': f'{healthy_providers}/{total_providers} providers available',
                'providers': provider_status
            }
            
        except Exception as e:
            return {
                'healthy': False,
                'message': f'Data providers error: {str(e)}',
                'error': str(e)
            }
    
    def _check_filesystem(self) -> Dict:
        """Verifica saúde do sistema de arquivos"""
        try:
            # Verifica espaço em disco
            disk_usage = psutil.disk_usage('/')
            free_percent = (disk_usage.free / disk_usage.total) * 100
            
            return {
                'healthy': free_percent > 10,  # Pelo menos 10% livre
                'message': f'{free_percent:.1f}% disk space available',
                'free_space_gb': disk_usage.free / (1024**3)
            }
            
        except Exception as e:
            return {
                'healthy': False,
                'message': f'Filesystem error: {str(e)}',
                'error': str(e)
            }
    
    def _check_network(self) -> Dict:
        """Verifica conectividade de rede"""
        try:
            import requests
            
            # Testa conectividade com um serviço externo
            response = requests.get('https://httpbin.org/status/200', timeout=5)
            
            return {
                'healthy': response.status_code == 200,
                'message': 'Network connectivity OK',
                'response_time': response.elapsed.total_seconds()
            }
            
        except Exception as e:
            return {
                'healthy': False,
                'message': f'Network error: {str(e)}',
                'error': str(e)
            }

def create_monitoring_dashboard():
    """Cria dashboard de monitoramento no Streamlit"""
    if 'monitor' not in st.session_state:
        st.session_state.monitor = PerformanceMonitor()
        st.session_state.alert_manager = AlertManager(st.session_state.monitor)
    
    st.header("🔍 Monitoramento do Sistema")
    
    # Métricas do sistema
    col1, col2, col3, col4 = st.columns(4)
    
    system_metrics = st.session_state.monitor.get_system_metrics()
    
    with col1:
        st.metric("CPU", f"{system_metrics['cpu_percent']:.1f}%")
    
    with col2:
        st.metric("Memória", f"{system_metrics['memory_percent']:.1f}%")
    
    with col3:
        st.metric("Disco", f"{system_metrics['disk_usage']:.1f}%")
    
    with col4:
        uptime = system_metrics['uptime']
        st.metric("Uptime", f"{uptime.days}d {uptime.seconds//3600}h")
    
    # Métricas da aplicação
    st.subheader("Métricas da Aplicação")
    
    app_metrics = st.session_state.monitor.get_app_metrics()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Requisições", app_metrics['total_requests'])
    
    with col2:
        st.metric("Tempo Médio", f"{app_metrics['avg_response_time']:.2f}s")
    
    with col3:
        st.metric("Taxa de Erro", f"{app_metrics['error_rate']:.2%}")
    
    # Alertas ativos
    st.subheader("Alertas Ativos")
    
    active_alerts = st.session_state.alert_manager.get_active_alerts()
    
    if active_alerts:
        for alert in active_alerts[-5:]:  # Últimos 5 alertas
            severity_color = {
                'CRITICAL': '🔴',
                'HIGH': '🟠', 
                'MEDIUM': '🟡'
            }.get(alert['severity'], '⚪')
            
            st.warning(f"{severity_color} {alert['metric']}: {alert['value']:.2f} (limite: {alert['threshold']})")
    else:
        st.success("✅ Nenhum alerta ativo")

# Instâncias globais
performance_monitor = PerformanceMonitor()
alert_manager = AlertManager(performance_monitor)