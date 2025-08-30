# 🏭 Dinheiro $mart - Guia de Produção

## 🚀 Deploy Rápido

```bash
# 1. Clone e configure
git clone <repo-url>
cd DinheiroSmart
cp .env.example .env
# Edite .env com suas configurações

# 2. Deploy automático
chmod +x deploy/deploy.sh
./deploy/deploy.sh
```

## 🛠️ Infraestrutura Implementada

### ✅ **Banco de Dados**
- **PostgreSQL** com SQLAlchemy ORM
- **Migrations** automáticas
- **Connection pooling** otimizado
- **Backup automático** diário

### ✅ **Cache & Performance**
- **Redis** para cache distribuído
- **Fallback** para cache em memória
- **Cache warming** automático
- **TTL** configurável por tipo de dados

### ✅ **Segurança**
- **JWT** para autenticação
- **bcrypt** para senhas
- **Rate limiting** por IP
- **Criptografia** de dados sensíveis
- **HTTPS** obrigatório
- **Headers** de segurança

### ✅ **Monitoramento**
- **Prometheus** para métricas
- **Grafana** para dashboards
- **Health checks** automáticos
- **Alertas** configuráveis
- **Logs** estruturados

### ✅ **Backup & Recuperação**
- **Backup automático** PostgreSQL
- **Upload S3** opcional
- **Retenção** configurável
- **Restore** automatizado

### ✅ **Compliance Legal**
- **Disclaimers** obrigatórios
- **Política de privacidade**
- **Auditoria** completa
- **LGPD** compliance

## 🐳 Serviços Docker

| Serviço | Porta | Descrição |
|---------|-------|-----------|
| **app** | 8501 | Aplicação Streamlit |
| **db** | 5432 | PostgreSQL |
| **redis** | 6379 | Cache Redis |
| **nginx** | 80/443 | Proxy reverso |
| **prometheus** | 9090 | Métricas |
| **grafana** | 3000 | Dashboards |

## ⚙️ Configuração de Produção

### **1. Variáveis de Ambiente (.env)**
```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/dinheirosmart

# Security
SECRET_KEY=your-super-secret-key-256-bits
ENCRYPTION_KEY=your-encryption-key-32-bytes

# Cache
REDIS_URL=redis://localhost:6379/0

# Backup
S3_BACKUP_BUCKET=your-backup-bucket
BACKUP_RETENTION_DAYS=30

# Monitoring
ENABLE_MONITORING=true
METRICS_PORT=8000
```

### **2. SSL/TLS**
```bash
# Gerar certificados (desenvolvimento)
openssl req -x509 -newkey rsa:4096 -keyout ssl/key.pem -out ssl/cert.pem -days 365 -nodes

# Produção: usar Let's Encrypt
certbot --nginx -d yourdomain.com
```

### **3. Firewall**
```bash
# Permitir apenas portas necessárias
ufw allow 80/tcp
ufw allow 443/tcp
ufw deny 5432/tcp  # PostgreSQL apenas interno
ufw deny 6379/tcp  # Redis apenas interno
```

## 📊 Monitoramento

### **Métricas Disponíveis**
- **Requests/segundo** por endpoint
- **Latência** de resposta
- **Usuários ativos**
- **Erros** por tipo
- **CPU/Memória** do sistema
- **Conexões** de banco

### **Dashboards Grafana**
- **Application Overview**
- **Database Performance**
- **System Resources**
- **Error Tracking**

### **Alertas Configurados**
- **Alta latência** (>5s)
- **Taxa de erro** (>5%)
- **CPU alto** (>80%)
- **Memória alta** (>90%)
- **Disco cheio** (>85%)

## 🔄 Backup & Restore

### **Backup Manual**
```bash
# Backup completo
docker-compose exec app python -c "from config.backup import backup_manager; backup_manager.create_full_backup()"

# Backup apenas DB
docker-compose exec app python -c "from config.backup import backup_manager; backup_manager.backup_database()"
```

### **Restore**
```bash
# Restore do backup mais recente
docker-compose exec db pg_restore -U postgres -d dinheirosmart /backups/latest_backup.sql
```

### **Backup Automático**
- **Diário** às 2:00 AM
- **Retenção** de 30 dias
- **Upload S3** automático
- **Limpeza** semanal

## 🚨 Troubleshooting

### **Problemas Comuns**

**1. App não inicia**
```bash
docker-compose logs app
# Verificar .env e dependências
```

**2. Banco não conecta**
```bash
docker-compose exec db pg_isready -U postgres
# Verificar DATABASE_URL
```

**3. Cache não funciona**
```bash
docker-compose exec redis redis-cli ping
# Verificar REDIS_URL
```

**4. SSL/HTTPS**
```bash
# Verificar certificados
ls -la ssl/
# Renovar se necessário
```

## 📈 Escalabilidade

### **Horizontal Scaling**
```yaml
# docker-compose.yml
app:
  deploy:
    replicas: 3
  
nginx:
  # Load balancer config
```

### **Database Scaling**
- **Read replicas** para consultas
- **Connection pooling** otimizado
- **Query optimization**

### **Cache Scaling**
- **Redis Cluster** para alta disponibilidade
- **Cache partitioning**

## 🔐 Segurança em Produção

### **Checklist de Segurança**
- [ ] HTTPS obrigatório
- [ ] Rate limiting ativo
- [ ] Senhas fortes configuradas
- [ ] Firewall configurado
- [ ] Logs de auditoria ativos
- [ ] Backup criptografado
- [ ] Monitoramento de segurança
- [ ] Atualizações automáticas

### **Auditoria**
```bash
# Ver logs de auditoria
docker-compose exec app python -c "from services.database_service import db_service; print(db_service.get_audit_logs())"
```

## 📞 Suporte

### **Logs**
```bash
# Todos os serviços
docker-compose logs -f

# Serviço específico
docker-compose logs -f app
```

### **Health Checks**
```bash
# Status geral
curl http://localhost:8501/_stcore/health

# Métricas
curl http://localhost:8000/metrics
```

### **Comandos Úteis**
```bash
# Restart serviços
docker-compose restart

# Update aplicação
docker-compose pull && docker-compose up -d

# Backup manual
docker-compose exec app python backup_script.py

# Limpar logs
docker-compose exec app find logs/ -name "*.log" -mtime +7 -delete
```

---

**🎯 Resultado:** Aplicação pronta para produção com alta disponibilidade, segurança e monitoramento profissional.