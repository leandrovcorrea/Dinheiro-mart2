"""
Sistema de compliance e auditoria para o Dinheiro Smart
Atende requisitos regulatórios para aplicações financeiras
"""
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
import hashlib
import uuid
from dataclasses import dataclass, asdict
from database import db_manager

logger = logging.getLogger(__name__)

class ActionType(Enum):
    """Tipos de ações auditáveis"""
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    CREATE_TRANSACTION = "CREATE_TRANSACTION"
    UPDATE_TRANSACTION = "UPDATE_TRANSACTION"
    DELETE_TRANSACTION = "DELETE_TRANSACTION"
    VIEW_PORTFOLIO = "VIEW_PORTFOLIO"
    EXPORT_DATA = "EXPORT_DATA"
    CHANGE_PASSWORD = "CHANGE_PASSWORD"
    UPDATE_PROFILE = "UPDATE_PROFILE"
    SYSTEM_ACCESS = "SYSTEM_ACCESS"
    DATA_BREACH_ATTEMPT = "DATA_BREACH_ATTEMPT"

class RiskLevel(Enum):
    """Níveis de risco para auditoria"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

@dataclass
class AuditEvent:
    """Evento de auditoria"""
    event_id: str
    user_id: Optional[int]
    action: ActionType
    timestamp: datetime
    ip_address: Optional[str]
    user_agent: Optional[str]
    resource: Optional[str]
    old_values: Optional[Dict]
    new_values: Optional[Dict]
    risk_level: RiskLevel
    success: bool
    error_message: Optional[str] = None
    session_id: Optional[str] = None
    
    def to_dict(self) -> Dict:
        """Converte para dicionário"""
        data = asdict(self)
        data['action'] = self.action.value
        data['risk_level'] = self.risk_level.value
        data['timestamp'] = self.timestamp.isoformat()
        return data

class ComplianceManager:
    """Gerenciador de compliance e auditoria"""
    
    def __init__(self):
        self.audit_events = []
        self.data_retention_days = 2555  # 7 anos (requisito regulatório)
        self.sensitive_fields = {
            'senha', 'password', 'token', 'api_key', 'secret',
            'cpf', 'rg', 'passport', 'social_security'
        }
    
    def log_audit_event(self, 
                       user_id: Optional[int],
                       action: ActionType,
                       ip_address: Optional[str] = None,
                       user_agent: Optional[str] = None,
                       resource: Optional[str] = None,
                       old_values: Optional[Dict] = None,
                       new_values: Optional[Dict] = None,
                       success: bool = True,
                       error_message: Optional[str] = None,
                       session_id: Optional[str] = None) -> str:
        """Registra evento de auditoria"""
        
        event_id = str(uuid.uuid4())
        risk_level = self._calculate_risk_level(action, success, error_message)
        
        # Sanitiza dados sensíveis
        old_values = self._sanitize_sensitive_data(old_values) if old_values else None
        new_values = self._sanitize_sensitive_data(new_values) if new_values else None
        
        event = AuditEvent(
            event_id=event_id,
            user_id=user_id,
            action=action,
            timestamp=datetime.now(),
            ip_address=ip_address,
            user_agent=user_agent,
            resource=resource,
            old_values=old_values,
            new_values=new_values,
            risk_level=risk_level,
            success=success,
            error_message=error_message,
            session_id=session_id
        )
        
        # Salva no banco de dados
        self._save_audit_event(event)
        
        # Log crítico para eventos de alto risco
        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            logger.critical(f"HIGH RISK AUDIT EVENT: {event.to_dict()}")
        
        return event_id
    
    def _calculate_risk_level(self, action: ActionType, success: bool, error_message: Optional[str]) -> RiskLevel:
        """Calcula nível de risco do evento"""
        
        # Eventos críticos
        if action in [ActionType.DATA_BREACH_ATTEMPT]:
            return RiskLevel.CRITICAL
        
        # Eventos de alto risco
        if not success and action in [ActionType.LOGIN, ActionType.SYSTEM_ACCESS]:
            return RiskLevel.HIGH
        
        if action in [ActionType.DELETE_TRANSACTION, ActionType.EXPORT_DATA]:
            return RiskLevel.HIGH
        
        # Eventos de médio risco
        if action in [ActionType.CREATE_TRANSACTION, ActionType.UPDATE_TRANSACTION, 
                     ActionType.CHANGE_PASSWORD, ActionType.UPDATE_PROFILE]:
            return RiskLevel.MEDIUM
        
        # Eventos de baixo risco
        return RiskLevel.LOW
    
    def _sanitize_sensitive_data(self, data: Dict) -> Dict:
        """Remove dados sensíveis dos logs"""
        if not isinstance(data, dict):
            return data
        
        sanitized = {}
        for key, value in data.items():
            if any(sensitive in key.lower() for sensitive in self.sensitive_fields):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_sensitive_data(value)
            else:
                sanitized[key] = value
        
        return sanitized
    
    def _save_audit_event(self, event: AuditEvent):
        """Salva evento de auditoria no banco"""
        try:
            db_manager.log_audit(
                user_id=event.user_id,
                acao=event.action.value,
                tabela=event.resource or "system",
                dados_antigos=json.dumps(event.old_values) if event.old_values else None,
                dados_novos=json.dumps(event.new_values) if event.new_values else None,
                ip_address=event.ip_address
            )
        except Exception as e:
            logger.error(f"Erro ao salvar evento de auditoria: {e}")
    
    def get_audit_trail(self, 
                       user_id: Optional[int] = None,
                       start_date: Optional[datetime] = None,
                       end_date: Optional[datetime] = None,
                       action_types: Optional[List[ActionType]] = None,
                       risk_levels: Optional[List[RiskLevel]] = None) -> List[Dict]:
        """Obtém trilha de auditoria"""
        
        try:
            with db_manager.get_connection() as conn:
                query = "SELECT * FROM auditoria WHERE 1=1"
                params = []
                
                if user_id:
                    query += " AND user_id = ?"
                    params.append(user_id)
                
                if start_date:
                    query += " AND timestamp >= ?"
                    params.append(start_date.isoformat())
                
                if end_date:
                    query += " AND timestamp <= ?"
                    params.append(end_date.isoformat())
                
                query += " ORDER BY timestamp DESC LIMIT 1000"
                
                cursor = conn.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Erro ao obter trilha de auditoria: {e}")
            return []
    
    def generate_compliance_report(self, 
                                 start_date: datetime,
                                 end_date: datetime) -> Dict:
        """Gera relatório de compliance"""
        
        audit_events = self.get_audit_trail(start_date=start_date, end_date=end_date)
        
        report = {
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            },
            'summary': {
                'total_events': len(audit_events),
                'unique_users': len(set(e['user_id'] for e in audit_events if e['user_id'])),
                'failed_logins': len([e for e in audit_events if e['acao'] == 'LOGIN' and not e.get('success', True)]),
                'data_exports': len([e for e in audit_events if e['acao'] == 'EXPORT_DATA']),
                'high_risk_events': len([e for e in audit_events if 'HIGH' in str(e.get('dados_novos', ''))])
            },
            'events_by_type': {},
            'events_by_user': {},
            'security_incidents': []
        }
        
        # Agrupa eventos por tipo
        for event in audit_events:
            action = event['acao']
            report['events_by_type'][action] = report['events_by_type'].get(action, 0) + 1
        
        # Agrupa eventos por usuário
        for event in audit_events:
            user_id = event.get('user_id')
            if user_id:
                report['events_by_user'][user_id] = report['events_by_user'].get(user_id, 0) + 1
        
        return report
    
    def check_data_retention(self):
        """Verifica e aplica política de retenção de dados"""
        cutoff_date = datetime.now() - timedelta(days=self.data_retention_days)
        
        try:
            with db_manager.get_connection() as conn:
                # Remove registros antigos (exceto eventos críticos)
                conn.execute("""
                    DELETE FROM auditoria 
                    WHERE timestamp < ? 
                    AND dados_novos NOT LIKE '%CRITICAL%'
                """, (cutoff_date.isoformat(),))
                
                conn.commit()
                logger.info(f"Limpeza de dados de auditoria concluída. Cutoff: {cutoff_date}")
                
        except Exception as e:
            logger.error(f"Erro na limpeza de dados de auditoria: {e}")
    
    def detect_suspicious_activity(self, user_id: int, time_window_hours: int = 24) -> List[Dict]:
        """Detecta atividades suspeitas"""
        
        start_time = datetime.now() - timedelta(hours=time_window_hours)
        events = self.get_audit_trail(user_id=user_id, start_date=start_time)
        
        suspicious_patterns = []
        
        # Múltiplas tentativas de login falhadas
        failed_logins = [e for e in events if e['acao'] == 'LOGIN' and not e.get('success', True)]
        if len(failed_logins) >= 5:
            suspicious_patterns.append({
                'type': 'multiple_failed_logins',
                'count': len(failed_logins),
                'severity': 'HIGH'
            })
        
        # Múltiplos IPs diferentes
        unique_ips = set(e.get('ip_address') for e in events if e.get('ip_address'))
        if len(unique_ips) >= 3:
            suspicious_patterns.append({
                'type': 'multiple_ip_addresses',
                'count': len(unique_ips),
                'ips': list(unique_ips),
                'severity': 'MEDIUM'
            })
        
        # Atividade fora do horário normal
        night_events = [e for e in events if 
                       datetime.fromisoformat(e['timestamp']).hour < 6 or 
                       datetime.fromisoformat(e['timestamp']).hour > 22]
        if len(night_events) >= 10:
            suspicious_patterns.append({
                'type': 'unusual_hours_activity',
                'count': len(night_events),
                'severity': 'LOW'
            })
        
        return suspicious_patterns

class DataPrivacyManager:
    """Gerenciador de privacidade de dados (LGPD/GDPR)"""
    
    def __init__(self):
        self.consent_types = [
            'data_processing',
            'marketing_communications',
            'data_sharing',
            'analytics'
        ]
    
    def record_consent(self, user_id: int, consent_type: str, granted: bool, ip_address: str = None):
        """Registra consentimento do usuário"""
        
        consent_data = {
            'user_id': user_id,
            'consent_type': consent_type,
            'granted': granted,
            'timestamp': datetime.now().isoformat(),
            'ip_address': ip_address,
            'consent_id': str(uuid.uuid4())
        }
        
        # Registra na auditoria
        compliance_manager.log_audit_event(
            user_id=user_id,
            action=ActionType.UPDATE_PROFILE,
            resource='user_consent',
            new_values=consent_data,
            ip_address=ip_address
        )
    
    def anonymize_user_data(self, user_id: int) -> bool:
        """Anonimiza dados do usuário (direito ao esquecimento)"""
        
        try:
            with db_manager.get_connection() as conn:
                # Anonimiza dados pessoais
                anonymized_email = f"anonymized_{uuid.uuid4().hex[:8]}@deleted.com"
                anonymized_name = f"Usuario_Anonimizado_{user_id}"
                
                conn.execute("""
                    UPDATE usuarios 
                    SET email = ?, nome = ?, data_nascimento = NULL
                    WHERE id = ?
                """, (anonymized_email, anonymized_name, user_id))
                
                # Registra a anonimização
                compliance_manager.log_audit_event(
                    user_id=user_id,
                    action=ActionType.UPDATE_PROFILE,
                    resource='user_anonymization',
                    new_values={'status': 'anonymized'},
                    success=True
                )
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Erro ao anonimizar dados do usuário {user_id}: {e}")
            return False
    
    def export_user_data(self, user_id: int) -> Dict:
        """Exporta todos os dados do usuário (portabilidade)"""
        
        try:
            user_data = {}
            
            with db_manager.get_connection() as conn:
                # Dados do usuário
                user = conn.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,)).fetchone()
                if user:
                    user_data['profile'] = dict(user)
                
                # Transações
                transactions = conn.execute("SELECT * FROM carteira WHERE user_id = ?", (user_id,)).fetchall()
                user_data['transactions'] = [dict(t) for t in transactions]
                
                # Watchlist
                watchlist = conn.execute("SELECT * FROM watchlist WHERE user_id = ?", (user_id,)).fetchall()
                user_data['watchlist'] = [dict(w) for w in watchlist]
                
                # Alertas
                alerts = conn.execute("SELECT * FROM alertas WHERE user_id = ?", (user_id,)).fetchall()
                user_data['alerts'] = [dict(a) for a in alerts]
            
            # Registra a exportação
            compliance_manager.log_audit_event(
                user_id=user_id,
                action=ActionType.EXPORT_DATA,
                resource='user_data_export',
                success=True
            )
            
            return user_data
            
        except Exception as e:
            logger.error(f"Erro ao exportar dados do usuário {user_id}: {e}")
            return {}

# Instâncias globais
compliance_manager = ComplianceManager()
privacy_manager = DataPrivacyManager()