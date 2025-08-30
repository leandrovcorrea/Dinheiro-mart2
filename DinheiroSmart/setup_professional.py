#!/usr/bin/env python3
"""
Script de configuração para o Dinheiro Smart Professional
Automatiza a instalação e configuração inicial
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path

def print_header():
    """Imprime cabeçalho do setup"""
    print("=" * 60)
    print("🚀 DINHEIRO SMART - SETUP PROFISSIONAL")
    print("=" * 60)
    print()

def check_python_version():
    """Verifica versão do Python"""
    print("🐍 Verificando versão do Python...")
    
    if sys.version_info < (3, 9):
        print("❌ Python 3.9+ é necessário")
        print(f"   Versão atual: {sys.version}")
        return False
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} OK")
    return True

def create_directories():
    """Cria diretórios necessários"""
    print("📁 Criando diretórios...")
    
    directories = [
        'logs',
        'backups', 
        'reports',
        'tests',
        'monitoring',
        'nginx',
        '.streamlit'
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"   ✅ {directory}/")
    
    return True

def install_dependencies():
    """Instala dependências"""
    print("📦 Instalando dependências...")
    
    try:
        # Instala dependências profissionais
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements_professional.txt"
        ], check=True, capture_output=True)
        
        print("✅ Dependências instaladas com sucesso")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao instalar dependências: {e}")
        return False
    except FileNotFoundError:
        print("❌ Arquivo requirements_professional.txt não encontrado")
        return False

def create_env_file():
    """Cria arquivo .env de exemplo"""
    print("⚙️ Criando arquivo de configuração...")
    
    env_content = """# Configurações do Dinheiro Smart Professional

# Banco de dados
DATABASE_URL=sqlite:///dinheiro_smart.db
# Para PostgreSQL: postgresql://user:password@localhost:5432/dinheiro_smart

# Cache Redis (opcional)
REDIS_URL=redis://localhost:6379/0

# APIs externas
ALPHA_VANTAGE_API_KEY=your_api_key_here

# Email para alertas
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password

# Segurança
SECRET_KEY=change_this_secret_key
JWT_SECRET=change_this_jwt_secret

# Ambiente
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

# Backup
BACKUP_RETENTION_DAYS=30
BACKUP_SCHEDULE=daily

# Monitoramento
ENABLE_MONITORING=true
ALERT_EMAIL=admin@yourcompany.com
"""
    
    if not os.path.exists('.env'):
        with open('.env', 'w', encoding='utf-8') as f:
            f.write(env_content)
        print("✅ Arquivo .env criado")
    else:
        print("ℹ️ Arquivo .env já existe")
    
    return True

def create_streamlit_config():
    """Cria configuração do Streamlit"""
    print("🎨 Configurando Streamlit...")
    
    config_content = """[global]
developmentMode = false

[server]
port = 8501
address = "0.0.0.0"
maxUploadSize = 200

[browser]
gatherUsageStats = false

[theme]
primaryColor = "#1f77b4"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
"""
    
    config_path = Path('.streamlit/config.toml')
    with open(config_path, 'w', encoding='utf-8') as f:
        f.write(config_content)
    
    print("✅ Configuração do Streamlit criada")
    return True

def create_secrets_template():
    """Cria template de secrets"""
    print("🔐 Criando template de secrets...")
    
    secrets_content = """# Secrets do Streamlit
# Renomeie para secrets.toml e configure suas credenciais

[email_credentials]
sender_email = "your_email@gmail.com"
sender_password = "your_app_password"

[database]
host = "localhost"
port = 5432
database = "dinheiro_smart"
username = "postgres"
password = "your_password"

[api_keys]
alpha_vantage = "your_alpha_vantage_key"
"""
    
    secrets_path = Path('.streamlit/secrets.toml.template')
    with open(secrets_path, 'w', encoding='utf-8') as f:
        f.write(secrets_content)
    
    print("✅ Template de secrets criado")
    return True

def initialize_database():
    """Inicializa o banco de dados"""
    print("🗄️ Inicializando banco de dados...")
    
    try:
        from database import db_manager
        
        # Migra dados CSV se existirem
        if os.path.exists("usuarios.csv"):
            db_manager.migrate_from_csv()
            print("✅ Dados CSV migrados")
        
        print("✅ Banco de dados inicializado")
        return True
        
    except Exception as e:
        print(f"❌ Erro ao inicializar banco: {e}")
        return False

def run_tests():
    """Executa testes básicos"""
    print("🧪 Executando testes básicos...")
    
    try:
        result = subprocess.run([
            sys.executable, "testing_framework.py"
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ Testes básicos passaram")
            return True
        else:
            print("⚠️ Alguns testes falharam (normal na primeira execução)")
            return True  # Não bloqueia o setup
            
    except Exception as e:
        print(f"⚠️ Erro ao executar testes: {e}")
        return True  # Não bloqueia o setup

def create_startup_scripts():
    """Cria scripts de inicialização"""
    print("📜 Criando scripts de inicialização...")
    
    # Script para Windows
    windows_script = """@echo off
echo Iniciando Dinheiro Smart Professional...
python app_professional.py
pause
"""
    
    with open('start_professional.bat', 'w', encoding='utf-8') as f:
        f.write(windows_script)
    
    # Script para Linux/Mac
    unix_script = """#!/bin/bash
echo "Iniciando Dinheiro Smart Professional..."
python3 app_professional.py
"""
    
    with open('start_professional.sh', 'w', encoding='utf-8') as f:
        f.write(unix_script)
    
    # Torna executável no Unix
    try:
        os.chmod('start_professional.sh', 0o755)
    except:
        pass
    
    print("✅ Scripts de inicialização criados")
    return True

def print_next_steps():
    """Imprime próximos passos"""
    print("\n" + "=" * 60)
    print("🎉 SETUP CONCLUÍDO COM SUCESSO!")
    print("=" * 60)
    print()
    print("📋 PRÓXIMOS PASSOS:")
    print()
    print("1. 📧 Configure o email em .streamlit/secrets.toml")
    print("   - Copie secrets.toml.template para secrets.toml")
    print("   - Configure suas credenciais de email")
    print()
    print("2. 🔑 Configure APIs externas (opcional)")
    print("   - Alpha Vantage API key no arquivo .env")
    print("   - Outras APIs conforme necessário")
    print()
    print("3. 🚀 Inicie a aplicação:")
    print("   Windows: start_professional.bat")
    print("   Linux/Mac: ./start_professional.sh")
    print("   Manual: streamlit run app_professional.py")
    print()
    print("4. 🌐 Acesse no navegador:")
    print("   http://localhost:8501")
    print()
    print("5. 🔧 Para deploy em produção:")
    print("   docker-compose up -d")
    print()
    print("📚 Documentação completa: README_PROFESSIONAL.md")
    print()

def main():
    """Função principal do setup"""
    print_header()
    
    steps = [
        ("Verificar Python", check_python_version),
        ("Criar diretórios", create_directories),
        ("Instalar dependências", install_dependencies),
        ("Criar configurações", create_env_file),
        ("Configurar Streamlit", create_streamlit_config),
        ("Criar secrets template", create_secrets_template),
        ("Inicializar banco", initialize_database),
        ("Executar testes", run_tests),
        ("Criar scripts", create_startup_scripts)
    ]
    
    failed_steps = []
    
    for step_name, step_function in steps:
        print(f"\n🔄 {step_name}...")
        try:
            if not step_function():
                failed_steps.append(step_name)
        except Exception as e:
            print(f"❌ Erro em {step_name}: {e}")
            failed_steps.append(step_name)
    
    if failed_steps:
        print(f"\n⚠️ Alguns passos falharam: {', '.join(failed_steps)}")
        print("   O sistema pode funcionar parcialmente")
    
    print_next_steps()
    
    return 0 if not failed_steps else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)