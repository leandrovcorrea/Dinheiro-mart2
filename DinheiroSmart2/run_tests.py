#!/usr/bin/env python3
"""
Script para executar todos os testes do Dinheiro Smart Professional
"""
import sys
import os
import subprocess
import time
from datetime import datetime

def run_command(command, description):
    """Executa um comando e retorna o resultado"""
    print(f"\n{'='*60}")
    print(f"🔄 {description}")
    print(f"{'='*60}")
    
    start_time = time.time()
    
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            capture_output=True, 
            text=True,
            timeout=300  # 5 minutos timeout
        )
        
        duration = time.time() - start_time
        
        if result.returncode == 0:
            print(f"✅ {description} - Concluído em {duration:.2f}s")
            if result.stdout:
                print(result.stdout)
            return True
        else:
            print(f"❌ {description} - Falhou em {duration:.2f}s")
            if result.stderr:
                print("ERRO:", result.stderr)
            if result.stdout:
                print("OUTPUT:", result.stdout)
            return False
            
    except subprocess.TimeoutExpired:
        print(f"⏰ {description} - Timeout após 5 minutos")
        return False
    except Exception as e:
        print(f"💥 {description} - Erro inesperado: {e}")
        return False

def check_dependencies():
    """Verifica se as dependências estão instaladas"""
    print("🔍 Verificando dependências...")
    
    required_packages = [
        'pytest',
        'pytest-cov',
        'black',
        'flake8',
        'mypy'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Pacotes faltando: {', '.join(missing_packages)}")
        print("💡 Execute: pip install " + " ".join(missing_packages))
        return False
    
    print("✅ Todas as dependências estão instaladas")
    return True

def create_test_report():
    """Cria relatório de testes"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = f"test_report_{timestamp}.txt"
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(f"RELATÓRIO DE TESTES - DINHEIRO SMART PROFESSIONAL\n")
        f.write(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write(f"{'='*60}\n\n")
        
        # Adicionar informações do sistema
        f.write("INFORMAÇÕES DO SISTEMA:\n")
        f.write(f"Python: {sys.version}\n")
        f.write(f"OS: {os.name}\n")
        f.write(f"Diretório: {os.getcwd()}\n\n")
    
    return report_file

def main():
    """Função principal"""
    print("🚀 INICIANDO TESTES DO DINHEIRO SMART PROFESSIONAL")
    print(f"📅 Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    
    # Criar diretórios necessários
    os.makedirs('logs', exist_ok=True)
    os.makedirs('reports', exist_ok=True)
    
    # Verificar dependências
    if not check_dependencies():
        print("❌ Falha na verificação de dependências")
        return 1
    
    # Criar relatório
    report_file = create_test_report()
    
    # Lista de testes a executar
    tests = [
        {
            'command': 'python testing_framework.py',
            'description': 'Testes Unitários e de Integração'
        },
        {
            'command': 'python -m pytest tests/ -v --tb=short',
            'description': 'Testes com Pytest'
        },
        {
            'command': 'python -m pytest --cov=. --cov-report=html --cov-report=term',
            'description': 'Cobertura de Código'
        },
        {
            'command': 'black --check .',
            'description': 'Verificação de Formatação (Black)'
        },
        {
            'command': 'flake8 . --max-line-length=100 --ignore=E203,W503',
            'description': 'Análise de Código (Flake8)'
        },
        {
            'command': 'mypy . --ignore-missing-imports',
            'description': 'Verificação de Tipos (MyPy)'
        }
    ]
    
    # Executar testes
    results = []
    total_tests = len(tests)
    passed_tests = 0
    
    for test in tests:
        success = run_command(test['command'], test['description'])
        results.append({
            'test': test['description'],
            'success': success
        })
        
        if success:
            passed_tests += 1
    
    # Resumo final
    print(f"\n{'='*60}")
    print("📊 RESUMO DOS TESTES")
    print(f"{'='*60}")
    
    for result in results:
        status = "✅ PASSOU" if result['success'] else "❌ FALHOU"
        print(f"{status} - {result['test']}")
    
    print(f"\n📈 RESULTADO FINAL: {passed_tests}/{total_tests} testes passaram")
    
    if passed_tests == total_tests:
        print("🎉 TODOS OS TESTES PASSARAM!")
        exit_code = 0
    else:
        print("⚠️ ALGUNS TESTES FALHARAM")
        exit_code = 1
    
    # Salvar relatório
    with open(report_file, 'a', encoding='utf-8') as f:
        f.write("RESULTADOS DOS TESTES:\n")
        for result in results:
            status = "PASSOU" if result['success'] else "FALHOU"
            f.write(f"{status} - {result['test']}\n")
        
        f.write(f"\nRESULTADO FINAL: {passed_tests}/{total_tests} testes passaram\n")
    
    print(f"\n📄 Relatório salvo em: {report_file}")
    
    # Comandos úteis para depois dos testes
    print(f"\n{'='*60}")
    print("🔧 COMANDOS ÚTEIS:")
    print(f"{'='*60}")
    print("📊 Ver cobertura HTML: open htmlcov/index.html")
    print("🔍 Formatar código: black .")
    print("🧹 Limpar cache: find . -name '__pycache__' -exec rm -rf {} +")
    print("📦 Instalar deps: pip install -r requirements_professional.txt")
    
    return exit_code

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)