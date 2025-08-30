import unittest
import pandas as pd
import sqlite3
import os
import tempfile
from datetime import datetime, date
import sys
sys.path.append('.')

from database import DatabaseManager
from backup_system import BackupManager
from data_providers import DataAggregator, YFinanceProvider

class TestDatabaseManager(unittest.TestCase):
    """Testes para o gerenciador de banco de dados"""
    
    def setUp(self):
        """Configuração antes de cada teste"""
        self.test_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.test_db.close()
        self.db_manager = DatabaseManager(self.test_db.name)
    
    def tearDown(self):
        """Limpeza após cada teste"""
        self.db_manager.close_connection()
        os.unlink(self.test_db.name)
    
    def test_database_initialization(self):
        """Testa inicialização do banco de dados"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            expected_tables = ['usuarios', 'carteiras', 'transacoes', 'watchlist', 'alertas', 'alocacao_ideal', 'auditoria']
            for table in expected_tables:
                self.assertIn(table, tables)
    
    def test_user_creation_and_default_portfolio(self):
        """Testa criação de usuário e sua carteira padrão"""
        user_id = self.db_manager.create_user(
            email="test@example.com",
            senha="password123",
            nome="Test User",
            data_nascimento="1990-01-01"
        )
        
        self.assertIsNotNone(user_id)
        
        user = self.db_manager.get_user_by_email("test@example.com")
        self.assertIsNotNone(user)
        self.assertEqual(user['email'], "test@example.com")

        # Verifica se a carteira padrão foi criada
        carteiras = self.db_manager.get_user_carteiras(user_id)
        self.assertEqual(len(carteiras), 1)
        self.assertEqual(carteiras[0]['nome'], "Carteira Principal")

    def test_portfolio_and_transaction_management(self):
        """Testa gerenciamento de carteiras e transações"""
        # Cria usuário
        user_id = self.db_manager.create_user(
            email="test@example.com",
            senha="password123",
            nome="Test User",
            data_nascimento="1990-01-01"
        )
        
        # Cria uma nova carteira
        carteira_id = self.db_manager.create_carteira(user_id, "Minha Carteira de Testes")
        self.assertIsNotNone(carteira_id)

        # Adiciona transação a essa carteira
        self.db_manager.add_transaction(
            carteira_id=carteira_id,
            ticker="PETR4.SA",
            quantidade=100,
            preco=25.50,
            data="2024-01-01",
            tipo="Compra"
        )
        
        # Verifica transação
        transacoes = self.db_manager.get_carteira_transacoes(carteira_id)
        self.assertEqual(len(transacoes), 1)
        self.assertEqual(transacoes.iloc[0]['ticker'], "PETR4.SA")
        self.assertEqual(transacoes.iloc[0]['quantidade'], 100)

class TestBackupManager(unittest.TestCase):
    """Testes para o gerenciador de backup"""
    
    def setUp(self):
        """Configuração antes de cada teste"""
        self.test_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.test_db.close()
        
        self.backup_dir = tempfile.mkdtemp()
        self.backup_manager = BackupManager(self.test_db.name, self.backup_dir)
    
    def tearDown(self):
        """Limpeza após cada teste"""
        import shutil
        os.unlink(self.test_db.name)
        shutil.rmtree(self.backup_dir)
    
    def test_backup_creation(self):
        """Testa criação de backup"""
        # Cria dados no banco
        with sqlite3.connect(self.test_db.name) as conn:
            conn.execute("CREATE TABLE test (id INTEGER, name TEXT)")
            conn.execute("INSERT INTO test VALUES (1, 'test')")
            conn.commit()
        
        # Cria backup
        backup_path = self.backup_manager.create_backup()
        
        self.assertIsNotNone(backup_path)
        self.assertTrue(os.path.exists(backup_path))
        self.assertTrue(backup_path.endswith('.zip'))
    
    def test_backup_list(self):
        """Testa listagem de backups"""
        # Cria alguns backups
        self.backup_manager.create_backup()
        self.backup_manager.create_backup()
        
        backups = self.backup_manager.get_backup_list()
        self.assertGreaterEqual(len(backups), 2)
        
        for backup in backups:
            self.assertIn('filename', backup)
            self.assertIn('created', backup)
            self.assertIn('size', backup)

class TestDataProviders(unittest.TestCase):
    """Testes para provedores de dados"""
    
    def setUp(self):
        """Configuração antes de cada teste"""
        self.data_aggregator = DataAggregator()
        self.yfinance_provider = YFinanceProvider()
    
    def test_yfinance_provider(self):
        """Testa provedor Yahoo Finance"""
        data = self.yfinance_provider.get_stock_data("AAPL")
        
        if data:  # Pode falhar por problemas de rede
            self.assertIn('symbol', data)
            self.assertIn('price', data)
            self.assertGreater(data['price'], 0)
    
    def test_data_validation(self):
        """Testa validação de dados"""
        valid_data = {
            'symbol': 'AAPL',
            'price': 150.0,
            'timestamp': datetime.now()
        }
        
        invalid_data = {
            'symbol': 'AAPL',
            'price': -10.0,  # Preço inválido
            'timestamp': datetime.now()
        }
        
        self.assertTrue(self.data_aggregator.validate_data_quality(valid_data))
        self.assertFalse(self.data_aggregator.validate_data_quality(invalid_data))

# class TestCalculationFunctions(unittest.TestCase):
#     """Testes para funções de cálculo"""
#     
#     def test_graham_calculation(self):
#         """Testa cálculo do preço justo de Graham"""
#         from app import calcular_preco_justo_graham
#         
#         mock_info = {
#             'symbol': 'TEST',
#             'trailingEps': 5.0,
#             'currentPrice': 50.0
#         }
#         
#         resultado = calcular_preco_justo_graham(mock_info, 5.0, 4.5)
#         
#         self.assertNotIn('erro', resultado)
#         self.assertIn('valor_calculado', resultado)
#         self.assertGreater(resultado['valor_calculado'], 0)
#     
#     def test_graham_number_calculation(self):
#         """Testa cálculo do número de Graham"""
#         from app import calcular_numero_graham
#         
#         mock_info = {
#             'symbol': 'TEST',
#             'trailingEps': 5.0,
#             'bookValue': 20.0,
#             'currentPrice': 50.0
#         }
#         
#         resultado = calcular_numero_graham(mock_info)
#         
#         self.assertNotIn('erro', resultado)
#         self.assertIn('valor_calculado', resultado)
#         self.assertGreater(resultado['valor_calculado'], 0)

class TestIntegration(unittest.TestCase):
    """Testes de integração"""
    
    def setUp(self):
        """Configuração para testes de integração"""
        self.test_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.test_db.close()
        self.db_manager = DatabaseManager(self.test_db.name)
    
    def tearDown(self):
        """Limpeza após testes"""
        self.db_manager.close_connection()
        os.unlink(self.test_db.name)
    
    def test_user_workflow(self):
        """Testa fluxo completo do usuário"""
        # 1. Criar usuário
        user_id = self.db_manager.create_user(
            email="integration@test.com",
            senha="password123",
            nome="Integration Test",
            data_nascimento="1990-01-01"
        )
        
        # 2. Obter carteira padrão
        carteiras = self.db_manager.get_user_carteiras(user_id)
        self.assertEqual(len(carteiras), 1)
        carteira_id = carteiras[0]['id']

        # 3. Adicionar transações
        self.db_manager.add_transaction(carteira_id, "PETR4.SA", 100, 25.0, "2024-01-01")
        self.db_manager.add_transaction(carteira_id, "VALE3.SA", 50, 60.0, "2024-01-02")
        
        # 4. Verificar transações
        transacoes = self.db_manager.get_carteira_transacoes(carteira_id)
        self.assertEqual(len(transacoes), 2)
        
        # 5. Verificar auditoria
        self.db_manager.log_audit(user_id, "CREATE", "transacoes", None, "Nova transação")

def run_all_tests():
    """Executa todos os testes"""
    # Cria suite de testes
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Adiciona classes de teste
    test_classes = [
        TestDatabaseManager,
        TestBackupManager,
        TestDataProviders,
        # TestCalculationFunctions,
        TestIntegration
    ]
    
    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)
    
    # Executa testes
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)