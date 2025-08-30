"""
Correção do sistema de login
"""
import streamlit as st
import pandas as pd
import bcrypt
import os
from datetime import datetime

USERS_FILE = "usuarios.csv"

def pagina_login():
    """Página de login corrigida"""
    st.subheader("🔐 Login")
    
    with st.form("form_login"):
        email = st.text_input("📧 E-mail")
        senha = st.text_input("🔒 Senha", type="password")
        submit = st.form_submit_button("🚀 Entrar", use_container_width=True)
        
        if submit:
            if not email or not senha:
                st.error("❌ Preencha todos os campos")
                return
            
            # Verifica se o arquivo existe
            if not os.path.exists(USERS_FILE):
                st.error("❌ Nenhum usuário cadastrado")
                return
            
            # Carrega usuários
            df = pd.read_csv(USERS_FILE)
            usuario_data = df[df["email"] == email]
            
            if usuario_data.empty:
                st.error("❌ E-mail não encontrado")
                return
            
            # Verifica senha
            senha_hash_salva = usuario_data.iloc[0]["senha"]
            
            try:
                if bcrypt.checkpw(senha.encode('utf-8'), senha_hash_salva.encode('utf-8')):
                    st.session_state.usuario_logado = {
                        'email': usuario_data.iloc[0]['email'],
                        'nome': usuario_data.iloc[0]['nome']
                    }
                    st.success("✅ Login realizado com sucesso!")
                    st.rerun()
                else:
                    st.error("❌ Senha incorreta")
            except Exception as e:
                st.error(f"❌ Erro na autenticação: {e}")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📝 Criar nova conta", use_container_width=True):
            st.session_state.auth_page = "criar_conta"
            st.rerun()
    with col2:
        if st.button("🔑 Esqueci minha senha", use_container_width=True):
            st.session_state.auth_page = "recuperar_senha"
            st.rerun()

def pagina_criar_conta():
    """Página de criação de conta corrigida"""
    st.subheader("📝 Criar Nova Conta")
    
    with st.form("form_criar_conta"):
        nome = st.text_input("👤 Nome Completo")
        email = st.text_input("📧 E-mail")
        data_nascimento = st.date_input("📅 Data de Nascimento", 
                                       min_value=datetime(1920, 1, 1), 
                                       max_value=datetime.now())
        senha = st.text_input("🔒 Senha", type="password")
        senha2 = st.text_input("🔒 Confirme a senha", type="password")
        submit = st.form_submit_button("✅ Criar Conta", use_container_width=True)
        
        if submit:
            if not nome or not email or not senha:
                st.error("❌ Preencha todos os campos")
                return
            
            if senha != senha2:
                st.error("❌ As senhas não coincidem")
                return
            
            # Verifica idade
            hoje = datetime.now().date()
            idade = hoje.year - data_nascimento.year - ((hoje.month, hoje.day) < (data_nascimento.month, data_nascimento.day))
            if idade < 18:
                st.error("❌ Você deve ter 18 anos ou mais")
                return
            
            # Cria arquivo se não existir
            if not os.path.exists(USERS_FILE):
                df = pd.DataFrame(columns=["email", "senha", "nome", "data_nascimento"])
                df.to_csv(USERS_FILE, index=False)
            
            # Verifica se email já existe
            df = pd.read_csv(USERS_FILE)
            if email in df["email"].values:
                st.error("❌ Este e-mail já está cadastrado")
                return
            
            # Cria hash da senha
            senha_hash = bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()
            
            # Adiciona usuário
            novo_usuario = pd.DataFrame([{
                "email": email, 
                "senha": senha_hash, 
                "nome": nome, 
                "data_nascimento": data_nascimento
            }])
            df = pd.concat([df, novo_usuario], ignore_index=True)
            df.to_csv(USERS_FILE, index=False)
            
            st.success("✅ Conta criada com sucesso! Faça seu login.")
            st.session_state.auth_page = "login"
            st.rerun()
    
    if st.button("⬅️ Voltar para Login", use_container_width=True):
        st.session_state.auth_page = "login"
        st.rerun()

def pagina_recuperar_senha():
    """Página de recuperação de senha"""
    st.subheader("🔑 Recuperar Senha")
    st.info("💡 Entre em contato com o suporte para recuperar sua senha")
    
    if st.button("⬅️ Voltar para Login", use_container_width=True):
        st.session_state.auth_page = "login"
        st.rerun()