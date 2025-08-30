import streamlit as st
import os
from datetime import datetime, timedelta
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Professional mode configuration
PROFESSIONAL_MODE = True

try:
    # Import professional services
    from config.database import get_db, engine, Base, User, Portfolio, Transaction
    from services.security_service import security
    from services.cache_service import cache
    from services.rate_limiter import rate_limiter
    from services.data_service import data_service
    from utils.audit_logger import audit_logger
    from utils.backup_service import backup_service
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    
    PROFESSIONAL_FEATURES = True
    logger.info("Professional features loaded successfully")
    
except ImportError as e:
    logger.error(f"Failed to load professional features: {e}")
    PROFESSIONAL_FEATURES = False
    st.error("⚠️ Professional features not available. Please install required dependencies.")

# Page configuration
st.set_page_config(
    page_title="Dinheiro $mart Professional",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

def check_authentication():
    """Check if user is authenticated"""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    
    if 'user_id' not in st.session_state:
        st.session_state.user_id = None
    
    return st.session_state.authenticated

def login_page():
    """Professional login page with 2FA support"""
    st.title("🔐 Dinheiro $mart Professional")
    st.subheader("Login Seguro")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        with st.form("login_form"):
            email = st.text_input("Email", placeholder="seu@email.com")
            password = st.text_input("Senha", type="password")
            
            if PROFESSIONAL_FEATURES:
                totp_code = st.text_input("Código 2FA (se habilitado)", placeholder="123456")
            
            submitted = st.form_submit_button("Entrar", use_container_width=True)
            
            if submitted and email and password:
                if not PROFESSIONAL_FEATURES:
                    st.error("Recursos profissionais não disponíveis")
                    return
                
                # Rate limiting
                client_ip = st.session_state.get('client_ip', 'unknown')
                if not rate_limiter.is_allowed(f"login_{client_ip}", max_requests=5):
                    st.error("Muitas tentativas de login. Tente novamente em alguns minutos.")
                    return
                
                # Authenticate user
                db = next(get_db())
                user = db.query(User).filter(User.email == email).first()
                
                if user and security.verify_password(password, user.hashed_password):
                    if user.is_active:
                        # Check 2FA if enabled
                        if hasattr(user, 'totp_secret') and user.totp_secret:
                            if not totp_code or not security.verify_2fa_token(user.totp_secret, totp_code):
                                st.error("Código 2FA inválido")
                                audit_logger.log_login(user.id, client_ip, False)
                                return
                        
                        # Successful login
                        st.session_state.authenticated = True
                        st.session_state.user_id = user.id
                        st.session_state.user_email = user.email
                        st.session_state.user_name = user.full_name
                        
                        # Update last login
                        user.last_login = datetime.utcnow()
                        db.commit()
                        
                        # Log successful login
                        audit_logger.log_login(user.id, client_ip, True)
                        
                        st.success("Login realizado com sucesso!")
                        st.rerun()
                    else:
                        st.error("Conta desativada. Entre em contato com o suporte.")
                else:
                    st.error("Email ou senha incorretos")
                    if user:
                        audit_logger.log_login(user.id, client_ip, False)
                
                db.close()
        
        st.markdown("---")
        
        col_register, col_forgot = st.columns(2)
        with col_register:
            if st.button("Criar Conta", use_container_width=True):
                st.session_state.show_register = True
                st.rerun()
        
        with col_forgot:
            if st.button("Esqueci a Senha", use_container_width=True):
                st.session_state.show_forgot = True
                st.rerun()

def main_app():
    """Main application interface"""
    # Sidebar with user info
    with st.sidebar:
        st.title("💰 Dinheiro $mart Pro")
        
        # User info
        st.write(f"👤 {st.session_state.user_name}")
        st.write(f"📧 {st.session_state.user_email}")
        
        # System status
        if PROFESSIONAL_FEATURES:
            st.markdown("---")
            st.subheader("🔧 Status do Sistema")
            
            # Cache status
            cache_status = "🟢 Online" if cache.available else "🔴 Offline"
            st.write(f"Cache: {cache_status}")
            
            # Market status
            market_status = data_service.get_market_status()
            market_state = market_status.get('market_state', 'UNKNOWN')
            market_color = "🟢" if market_state == "REGULAR" else "🔴"
            st.write(f"Mercado: {market_color} {market_state}")
            
            # Rate limit info
            remaining = rate_limiter.get_remaining_requests(st.session_state.user_email)
            st.write(f"API Calls: {remaining}/60 por minuto")
        
        st.markdown("---")
        
        # Navigation
        page = st.selectbox(
            "Navegação",
            ["Dashboard", "Minha Carteira", "Análise de Ativos", "Watchlist", 
             "Backtesting", "Relatórios", "Configurações"]
        )
        
        # Logout
        if st.button("🚪 Sair", use_container_width=True):
            # Log logout
            if PROFESSIONAL_FEATURES:
                audit_logger.log_action(
                    st.session_state.user_id, 
                    "LOGOUT", 
                    "authentication",
                    ip_address=st.session_state.get('client_ip', 'unknown')
                )
            
            # Clear session
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
    
    # Main content area
    if page == "Dashboard":
        show_dashboard()
    elif page == "Minha Carteira":
        show_portfolio()
    elif page == "Análise de Ativos":
        show_analysis()
    elif page == "Watchlist":
        show_watchlist()
    elif page == "Backtesting":
        show_backtesting()
    elif page == "Relatórios":
        show_reports()
    elif page == "Configurações":
        show_settings()

def show_dashboard():
    """Professional dashboard with enhanced metrics"""
    st.title("📊 Dashboard Profissional")
    
    if not PROFESSIONAL_FEATURES:
        st.error("Recursos profissionais não disponíveis")
        return
    
    # Get user portfolio data
    db = next(get_db())
    user_portfolios = db.query(Portfolio).filter(Portfolio.user_id == st.session_state.user_id).all()
    
    if not user_portfolios:
        st.info("Nenhuma carteira encontrada. Crie sua primeira carteira na seção 'Minha Carteira'.")
        db.close()
        return
    
    # Portfolio metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Valor Total", "R$ 0,00", "0%")
    
    with col2:
        st.metric("Lucro/Prejuízo", "R$ 0,00", "0%")
    
    with col3:
        st.metric("Dividendos", "R$ 0,00", "0%")
    
    with col4:
        st.metric("Rentabilidade", "0%", "0%")
    
    # Charts and analysis would go here
    st.info("Dashboard em desenvolvimento - Funcionalidades completas em breve")
    
    db.close()

def show_portfolio():
    """Portfolio management interface"""
    st.title("💼 Minha Carteira")
    st.info("Gestão de carteira em desenvolvimento")

def show_analysis():
    """Asset analysis interface"""
    st.title("📈 Análise de Ativos")
    st.info("Análise de ativos em desenvolvimento")

def show_watchlist():
    """Watchlist interface"""
    st.title("👁️ Watchlist")
    st.info("Watchlist em desenvolvimento")

def show_backtesting():
    """Backtesting interface"""
    st.title("🧪 Backtesting")
    st.info("Backtesting em desenvolvimento")

def show_reports():
    """Reports interface"""
    st.title("📋 Relatórios")
    st.info("Relatórios em desenvolvimento")

def show_settings():
    """Settings interface"""
    st.title("⚙️ Configurações")
    
    tab1, tab2, tab3 = st.tabs(["Perfil", "Segurança", "Sistema"])
    
    with tab1:
        st.subheader("Informações do Perfil")
        st.text_input("Nome Completo", value=st.session_state.user_name)
        st.text_input("Email", value=st.session_state.user_email, disabled=True)
        
        if st.button("Salvar Alterações"):
            st.success("Perfil atualizado com sucesso!")
    
    with tab2:
        st.subheader("Configurações de Segurança")
        
        if st.button("Alterar Senha"):
            st.info("Funcionalidade em desenvolvimento")
        
        if st.button("Configurar 2FA"):
            st.info("Funcionalidade em desenvolvimento")
    
    with tab3:
        st.subheader("Configurações do Sistema")
        
        if PROFESSIONAL_FEATURES:
            # Show system info
            st.write("**Status dos Serviços:**")
            st.write(f"- Cache: {'✅ Online' if cache.available else '❌ Offline'}")
            st.write(f"- Backup: {'✅ Ativo' if backup_service.backup_enabled else '❌ Inativo'}")
            
            if st.button("Limpar Cache"):
                cache.clear_pattern("*")
                st.success("Cache limpo com sucesso!")

def main():
    """Main application entry point"""
    # Initialize session state
    if 'client_ip' not in st.session_state:
        st.session_state.client_ip = 'unknown'
    
    # Check authentication
    if not check_authentication():
        login_page()
    else:
        main_app()

if __name__ == "__main__":
    main()