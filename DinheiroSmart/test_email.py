#!/usr/bin/env python3
"""
Teste simples para verificar configuração de e-mail
"""

import smtplib
from email.mime.text import MIMEText
import streamlit as st

def test_email_config():
    """Testa a configuração de e-mail"""
    try:
        # Carrega credenciais
        remetente = st.secrets["email_credentials"]["sender_email"]
        senha_email = st.secrets["email_credentials"]["sender_password"]
        
        print(f"Testando e-mail: {remetente}")
        print(f"Senha configurada: {'*' * len(senha_email)}")
        
        # Testa conexão SMTP
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
            print("Conectado ao servidor Gmail")
            server.set_debuglevel(1)  # Ativa debug
            server.login(remetente, senha_email)
            print("✅ Login realizado com sucesso!")
            
            # Envia e-mail de teste
            msg = MIMEText("Teste de configuração de e-mail", 'plain', 'utf-8')
            msg["Subject"] = "Teste - DinheiroSmart"
            msg["From"] = remetente
            msg["To"] = remetente  # Envia para si mesmo
            
            server.sendmail(remetente, remetente, msg.as_string())
            print("✅ E-mail de teste enviado com sucesso!")
            
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False
    
    return True

if __name__ == "__main__":
    test_email_config()