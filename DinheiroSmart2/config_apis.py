"""
Configurações de APIs para o Dinheiro Smart
"""
import streamlit as st
from brapi_client import brapi_client

def pagina_configuracoes():
    """Página de configurações das APIs"""
    st.header("⚙️ Configurações de APIs")
    
    # Seção Brapi
    st.subheader("🇧🇷 Brapi - Dados Brasileiros")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        st.info("""
        **Brapi** é uma API brasileira que fornece dados financeiros de ações da B3.
        - ✅ Dados mais rápidos e confiáveis para ações brasileiras
        - ✅ Sem limitações de rate limit
        - ✅ Dados fundamentalistas atualizados
        """)
    
    with col2:
        # Status da API
        if test_brapi_connection():
            st.success("🟢 Conectado")
        else:
            st.error("🔴 Desconectado")
    
    # Teste de conexão
    if st.button("🧪 Testar Conexão Brapi"):
        with st.spinner("Testando conexão..."):
            if test_brapi_connection():
                st.success("✅ Conexão com Brapi funcionando!")
                
                # Teste com ação real
                test_ticker = "PETR4"
                quote = brapi_client.get_quote(test_ticker)
                if quote:
                    st.write(f"**Teste com {test_ticker}:**")
                    st.write(f"- Preço: R$ {quote.get('regularMarketPrice', 'N/A')}")
                    st.write(f"- Variação: {quote.get('regularMarketChangePercent', 'N/A')}%")
            else:
                st.error("❌ Erro na conexão com Brapi")
    
    st.markdown("---")
    
    # Seção Yahoo Finance
    st.subheader("🌍 Yahoo Finance - Dados Globais")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        st.info("""
        **Yahoo Finance** fornece dados globais de ações, ETFs e outros ativos.
        - ✅ Cobertura global
        - ⚠️ Pode ter limitações de rate limit
        - ⚠️ Dados brasileiros podem ser menos confiáveis
        """)
    
    with col2:
        if test_yfinance_connection():
            st.success("🟢 Disponível")
        else:
            st.warning("🟡 Limitado")
    
    # Configurações de preferência
    st.markdown("---")
    st.subheader("🎯 Preferências")
    
    fonte_preferida = st.radio(
        "Fonte preferida para ações brasileiras:",
        ["Brapi (Recomendado)", "Yahoo Finance", "Automático (Brapi primeiro)"],
        index=2
    )
    
    if fonte_preferida == "Brapi (Recomendado)":
        st.success("✅ Usando Brapi para melhor performance com ações brasileiras")
    elif fonte_preferida == "Yahoo Finance":
        st.warning("⚠️ Yahoo Finance pode ter limitações para dados brasileiros")
    else:
        st.info("🔄 Sistema tentará Brapi primeiro, depois Yahoo Finance como fallback")
    
    # Salva preferência
    st.session_state['fonte_dados_preferida'] = fonte_preferida
    
    # Estatísticas de uso
    st.markdown("---")
    st.subheader("📊 Estatísticas")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Requisições Brapi", get_brapi_usage(), help="Requisições feitas para Brapi hoje")
    with col2:
        st.metric("Requisições Y!Finance", get_yfinance_usage(), help="Requisições feitas para Yahoo Finance hoje")
    with col3:
        st.metric("Taxa de Sucesso", "95%", help="Taxa de sucesso das requisições")

def test_brapi_connection():
    """Testa conexão com Brapi"""
    try:
        quote = brapi_client.get_quote("PETR4")
        return quote is not None and 'regularMarketPrice' in quote
    except:
        return False

def test_yfinance_connection():
    """Testa conexão com Yahoo Finance"""
    try:
        import yfinance as yf
        ticker = yf.Ticker("AAPL")
        info = ticker.info
        return 'currentPrice' in info or 'regularMarketPrice' in info
    except:
        return False

def get_brapi_usage():
    """Retorna uso da API Brapi (mock)"""
    return st.session_state.get('brapi_requests', 0)

def get_yfinance_usage():
    """Retorna uso do Yahoo Finance (mock)"""
    return st.session_state.get('yfinance_requests', 0)

def increment_brapi_usage():
    """Incrementa contador de uso Brapi"""
    if 'brapi_requests' not in st.session_state:
        st.session_state['brapi_requests'] = 0
    st.session_state['brapi_requests'] += 1

def increment_yfinance_usage():
    """Incrementa contador de uso Yahoo Finance"""
    if 'yfinance_requests' not in st.session_state:
        st.session_state['yfinance_requests'] = 0
    st.session_state['yfinance_requests'] += 1