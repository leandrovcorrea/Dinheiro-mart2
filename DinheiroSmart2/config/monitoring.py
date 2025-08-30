import time
import logging
from prometheus_client import Counter, Histogram, Gauge, start_http_server
from functools import wraps
import streamlit as st
import psutil
import os

# Prometheus metrics
REQUEST_COUNT = Counter('app_requests_total', 'Total app requests', ['method', 'endpoint'])
REQUEST_LATENCY = Histogram('app_request_duration_seconds', 'Request latency')
ACTIVE_USERS = Gauge('app_active_users', 'Number of active users')
ERROR_COUNT = Counter('app_errors_total', 'Total errors', ['error_type'])
SYSTEM_CPU = Gauge('system_cpu_percent', 'System CPU usage')
SYSTEM_MEMORY = Gauge('system_memory_percent', 'System memory usage')

logger = logging.getLogger(__name__)

class MonitoringManager:
    def __init__(self):
        self.start_time = time.time()
        
    def start_metrics_server(self, port: int = 8000):
        """Start Prometheus metrics server"""
        try:
            start_http_server(port)
            logger.info(f"Metrics server started on port {port}")
        except Exception as e:
            logger.error(f"Failed to start metrics server: {e}")
    
    def update_system_metrics(self):
        """Update system metrics"""
        try:
            SYSTEM_CPU.set(psutil.cpu_percent())
            SYSTEM_MEMORY.set(psutil.virtual_memory().percent)
        except Exception as e:
            logger.error(f"Error updating system metrics: {e}")
    
    def record_error(self, error_type: str):
        """Record error occurrence"""
        ERROR_COUNT.labels(error_type=error_type).inc()
        logger.error(f"Error recorded: {error_type}")

def monitor_performance(endpoint: str):
    """Decorator to monitor function performance"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            REQUEST_COUNT.labels(method='GET', endpoint=endpoint).inc()
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                ERROR_COUNT.labels(error_type=type(e).__name__).inc()
                raise
            finally:
                REQUEST_LATENCY.observe(time.time() - start_time)
        
        return wrapper
    return decorator

class HealthChecker:
    def __init__(self):
        self.checks = {}
    
    def add_check(self, name: str, check_func):
        """Add health check"""
        self.checks[name] = check_func
    
    def run_checks(self) -> dict:
        """Run all health checks"""
        results = {}
        for name, check_func in self.checks.items():
            try:
                results[name] = {
                    'status': 'healthy' if check_func() else 'unhealthy',
                    'timestamp': time.time()
                }
            except Exception as e:
                results[name] = {
                    'status': 'error',
                    'error': str(e),
                    'timestamp': time.time()
                }
        return results

def database_health_check() -> bool:
    """Check database connectivity"""
    try:
        from config.database import engine
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False

def api_health_check() -> bool:
    """Check external API connectivity"""
    try:
        import requests
        response = requests.get('https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados', timeout=5)
        return response.status_code == 200
    except Exception:
        return False

# Initialize monitoring
monitoring = MonitoringManager()
health_checker = HealthChecker()

# Add health checks
health_checker.add_check('database', database_health_check)
health_checker.add_check('external_api', api_health_check)

# Auto-update system metrics
def update_metrics_periodically():
    """Update metrics every 30 seconds"""
    import threading
    import time
    
    def update_loop():
        while True:
            monitoring.update_system_metrics()
            time.sleep(30)
    
    thread = threading.Thread(target=update_loop, daemon=True)
    thread.start()

# Start metrics collection
if os.getenv('ENABLE_MONITORING', 'true').lower() == 'true':
    monitoring.start_metrics_server()
    update_metrics_periodically()