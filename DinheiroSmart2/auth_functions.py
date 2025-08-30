"""
Funções de autenticação para o Dinheiro Smart
"""
import streamlit as st
import bcrypt
from database import db_manager
from datetime import datetime

def pagina_login():
    """Página de login do usuário"""
    st.subheader("🔐 Login")
    
    with st.form("form_login"):
        email = st.text_input("📧 E-mail", key="login_email")
        senha = st.text_input("🔒 Senha", type="password", key="login_senha")
        submit = st.form_submit_button("🚀 Entrar", use_container_width=True)
        
        if submit:
            if not email or not senha:
                st.error("❌ Preencha todos os campos")
                return
            
            # Tenta autenticar usando o banco de dados
            user = db_manager.get_user_by_email(email)
            if user and bcrypt.checkpw(senha.encode(), user['senha_hash'].encode()):
                st.session_state.usuario_logado = {
                    'id': user['id'],
                    'email': user['email'],
                    'nome': user['nome']
                }
                st.success("✅ Login realizado com sucesso!")
                st.rerun()
            else:
                st.error("❌ E-mail ou senha incorretos")
    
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
    """Página de criação de conta"""
    st.subheader("📝 Criar Nova Conta")
    
    with st.form("form_criar_conta"):
        nome = st.text_input("👤 Nome Completo", key="create_name")
        email = st.text_input("📧 E-mail", key="create_email")
        data_nascimento = st.date_input("📅 Data de Nascimento", 
                                       min_value=datetime(1920, 1, 1), 
                                       max_value=datetime.now(), 
                                       key="create_dob")
        senha = st.text_input("🔒 Senha", type="password", key="create_password")
        senha2 = st.text_input("🔒 Confirme a senha", type="password", key="create_confirm_password")
        submit = st.form_submit_button("✅ Criar Conta", use_container_width=True)
        
        if submit:
            # Validações
            if not nome or not email or not senha:
                st.error("❌ Preencha todos os campos")
                return
            
            if senha != senha2:
                st.error("❌ As senhas não coincidem")
                return
            
            if len(senha) < 6:
                st.error("❌ A senha deve ter pelo menos 6 caracteres")
                return
            
            # Verifica idade
            hoje = datetime.now().date()
            idade = hoje.year - data_nascimento.year - ((hoje.month, hoje.day) < (data_nascimento.month, data_nascimento.day))
            if idade < 18:
                st.error("❌ Você deve ter 18 anos ou mais")
                return
            
            # Verifica se o email já existe
            if db_manager.get_user_by_email(email):
                st.error("❌ Este e-mail já está cadastrado")
                return
            
            try:
                # Cria o usuário
                user_id = db_manager.create_user(email, senha, nome, data_nascimento)
                st.success("✅ Conta criada com sucesso! Faça seu login.")
                st.session_state.auth_page = "login"
                st.rerun()
            except Exception as e:
                st.error(f"❌ Erro ao criar conta: {e}")
    
    if st.button("⬅️ Voltar para Login", use_container_width=True):
        st.session_state.auth_page = "login"
        st.rerun()

def pagina_recuperar_senha():
    """Página de recuperação de senha"""
    st.subheader("🔑 Recuperar Senha")
    st.info("💡 Entre em contato com o suporte para recuperar sua senha")
    
    email = st.text_input("📧 Digite seu e-mail")
    if st.button("📧 Solicitar Recuperação", use_container_width=True):
        if email:
            st.success("✅ Solicitação enviada! Verifique seu e-mail.")
        else:
            st.error("❌ Digite um e-mail válido")
    
    if st.button("⬅️ Voltar para Login", use_container_width=True):
        st.session_state.auth_page = "login"
        st.rerun()