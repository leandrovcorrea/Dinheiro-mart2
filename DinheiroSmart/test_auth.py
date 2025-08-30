"""
Teste simples do sistema de autenticação
"""
import streamlit as st
from database import db_manager

# Teste de conexão com o banco
try:
    # Tenta criar um usuário de teste
    print("Testando conexão com banco...")
    user = db_manager.get_user_by_email("test@test.com")
    print("Conexão OK!")
    
    if not user:
        print("Criando usuário de teste...")
        user_id = db_manager.create_user("test@test.com", "123456", "Usuário Teste", "1990-01-01")
        print(f"Usuário criado com ID: {user_id}")
    else:
        print("Usuário de teste já existe")
        
except Exception as e:
    print(f"Erro: {e}")