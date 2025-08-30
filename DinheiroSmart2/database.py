# C:\Users\leandro\Desktop\DinheiroSmart\database.py

import sqlite3
import pandas as pd
import logging
from contextlib import contextmanager
import bcrypt
from datetime import datetime

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self, db_path="dinheiro_smart.db"):
        self.db_path = db_path
        self._is_initialized = False

    def init_database_if_needed(self):
        if self._is_initialized:
            return
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    senha_hash TEXT NOT NULL,
                    nome TEXT NOT NULL,
                    data_nascimento DATE
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS carteiras (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    nome TEXT NOT NULL,
                    descricao TEXT,
                    FOREIGN KEY (user_id) REFERENCES usuarios (id)
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transacoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    carteira_id INTEGER NOT NULL,
                    ticker TEXT NOT NULL,
                    quantidade REAL NOT NULL,
                    preco_compra REAL NOT NULL,
                    data_compra DATE NOT NULL,
                    tipo TEXT DEFAULT 'Compra',
                    FOREIGN KEY (carteira_id) REFERENCES carteiras (id)
                )
            ''')
            conn.commit()
        self._is_initialized = True

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def get_user_by_email(self, email):
        with self.get_connection() as conn:
            return conn.execute('SELECT * FROM usuarios WHERE email = ?', (email,)).fetchone()

    def create_user(self, email, senha, nome, data_nascimento):
        try:
            senha_hash = bcrypt.hashpw(senha.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO usuarios (email, senha_hash, nome, data_nascimento) VALUES (?, ?, ?, ?)',
                    (email, senha_hash, nome, data_nascimento)
                )
                user_id = cursor.lastrowid
                conn.commit()
                # Cria carteira padrão após commit
                self.create_carteira(user_id, "Carteira Principal", "Carteira inicial")
                return user_id
        except sqlite3.IntegrityError:
            return None
        except Exception as e:
            logger.error(f"Erro ao criar usuário {email}: {e}")
            return None

    # --- Funções de Carteira ---
    def create_carteira(self, user_id, nome, descricao=""):
        with self.get_connection() as conn:
            cursor = conn.execute("INSERT INTO carteiras (user_id, nome, descricao) VALUES (?, ?, ?)",
                                  (user_id, nome, descricao))
            conn.commit()
            return cursor.lastrowid

    def get_user_carteiras(self, user_id):
        with self.get_connection() as conn:
            return conn.execute("SELECT * FROM carteiras WHERE user_id = ? ORDER BY nome", (user_id,)).fetchall()

    def delete_carteira(self, carteira_id):
        with self.get_connection() as conn:
            conn.execute("DELETE FROM transacoes WHERE carteira_id = ?", (carteira_id,))
            conn.execute("DELETE FROM carteiras WHERE id = ?", (carteira_id,))
            conn.commit()

    # --- Funções de Transação ---
    def get_carteira_transacoes(self, carteira_id):
        with self.get_connection() as conn:
            return pd.read_sql_query('SELECT * FROM transacoes WHERE carteira_id = ?', conn, params=(carteira_id,), parse_dates=['data_compra'])

    def add_transaction(self, carteira_id, ticker, quantidade, preco_compra, data_compra, tipo):
        with self.get_connection() as conn:
            conn.execute('''
                INSERT INTO transacoes (carteira_id, ticker, quantidade, preco_compra, data_compra, tipo)
                VALUES (?, ?, ?, ?, ?, ?)''', (carteira_id, ticker, quantidade, preco_compra, data_compra, tipo))
            conn.commit()
            return True

    def update_transaction(self, transacao_id, ticker, quantidade, preco_compra, data_compra, tipo):
        with self.get_connection() as conn:
            conn.execute('''
                UPDATE transacoes SET ticker=?, quantidade=?, preco_compra=?, data_compra=?, tipo=? 
                WHERE id=?''', (ticker, quantidade, preco_compra, data_compra, tipo, transacao_id))
            conn.commit()
            return True
            
    def delete_transaction(self, transacao_id):
        with self.get_connection() as conn:
            conn.execute('DELETE FROM transacoes WHERE id=?', (transacao_id,))
            conn.commit()
            return True

    def delete_all_transacoes_from_carteira(self, carteira_id):
        with self.get_connection() as conn:
            conn.execute('DELETE FROM transacoes WHERE carteira_id = ?', (carteira_id,))
            conn.commit()