"""
Aplicação principal do Dinheiro Smart com sistema de backtesting integrado
"""
import streamlit as st
from datetime import datetime
import yfinance as yf
import pandas as pd

# Configuração da página
st.set_page_config(
    page_title="Dinheiro $mart",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Importa módulos principais
from app import *
from login_fix import pagina_login, pagina_criar_conta, pagina_recuperar_senha
# from backtesting_avancado import pagina_backtesting_avancado
from config_apis import pagina_configuracoes
from pagina_ajuda_curso import pagina_ajuda
from brapi_client import get_brapi_info

def calcular_score_dividendos(posicao_atual_df, dados_carteira):
    """Calcula um score de qualidade para a carteira de dividendos."""
    if posicao_atual_df.empty or dados_carteira['valor_atual_total'] == 0:
        return 0, "N/A"

    total_dy_ponderado = 0
    total_payout_ponderado = 0
    num_ativos_com_dy = 0

    for _, row in posicao_atual_df.iterrows():
        try:
            info = get_brapi_info(row['ticker'])
            dy = info.get('dividendYield', 0) or 0
            payout = info.get('payoutRatio', 0) or 0
            peso = row['Valor Atual'] / dados_carteira['valor_atual_total']

            if dy > 0:
                total_dy_ponderado += dy * peso
                total_payout_ponderado += payout * peso
                num_ativos_com_dy += 1
        except:
            continue

    score = 0
    # Score por Yield (até 40 pontos)
    if total_dy_ponderado > 0.08: score += 40
    elif total_dy_ponderado > 0.06: score += 30
    elif total_dy_ponderado > 0.04: score += 20

    # Score por Payout (até 30 pontos) - Payout saudável é bom
    if 0.3 < total_payout_ponderado < 0.7: score += 30
    elif 0.1 < total_payout_ponderado < 0.9: score += 15

    # Score por diversificação de pagadores (até 30 pontos)
    if num_ativos_com_dy > 10: score += 30
    elif num_ativos_com_dy > 5: score += 20
    elif num_ativos_com_dy > 2: score += 10

    nivel = "Excelente" if score > 80 else "Bom" if score > 60 else "Regular" if score > 40 else "Fraco"
    return int(score), nivel

def gerar_grafico_dividendos_mensal(carteira_df):
    """Gera um gráfico de barras com a soma de dividendos recebidos por mês."""
    from app import obter_dividendos_historicos_cached
    
    all_tickers = carteira_df['ticker'].unique().tolist()
    dividendos_recebidos = []

    for ticker in all_tickers:
        dividends_hist = obter_dividendos_historicos_cached(ticker)
        if dividends_hist.empty: continue

        transacoes_ticker = carteira_df[carteira_df['ticker'] == ticker].sort_values('data_compra')
        for div_date, div_amount in dividends_hist.items():
            div_date_naive = pd.to_datetime(div_date).tz_localize(None)
            posicao_acumulada = 0
            for _, transacao in transacoes_ticker.iterrows():
                transacao_data = pd.to_datetime(transacao['data_compra'])
                if transacao['tipo'] == 'Compra' and transacao_data <= div_date_naive:
                    posicao_acumulada += transacao['quantidade']
                elif transacao['tipo'] == 'Venda' and transacao_data < div_date_naive:
                    posicao_acumulada -= transacao['quantidade']
            
            if posicao_acumulada > 0 and div_amount > 0.0001:
                dividendos_recebidos.append({
                    'data': div_date_naive,
                    'valor': posicao_acumulada * div_amount
                })

    if not dividendos_recebidos:
        return None

    df_divs = pd.DataFrame(dividendos_recebidos)
    df_divs['mes_ano'] = df_divs['data'].dt.to_period('M')
    df_mensal = df_divs.groupby('mes_ano')['valor'].sum().reset_index()
    df_mensal['mes_ano'] = df_mensal['mes_ano'].dt.to_timestamp()

    fig = px.bar(df_mensal, x='mes_ano', y='valor', title="Renda Mensal de Dividendos", labels={'mes_ano': 'Mês', 'valor': 'Valor Recebido (R$)'})
    fig.update_layout(hovermode="x unified")
    return fig

def _calcular_dividendos_por_ativo_otimizado(carteira_df, ticker):
    """Calcula o total de dividendos recebidos para um único ativo de forma otimizada."""
    from app import obter_dividendos_historicos_cached
    
    dividends_hist = obter_dividendos_historicos_cached(ticker)
    if dividends_hist.empty:
        return 0.0

    transacoes_ticker = carteira_df[carteira_df['ticker'] == ticker].copy()
    if transacoes_ticker.empty:
        return 0.0
        
    transacoes_ticker['data_compra'] = pd.to_datetime(transacoes_ticker['data_compra'])
    transacoes_ticker.sort_values('data_compra', inplace=True)
    
    # Ajusta quantidade para vendas
    transacoes_ticker['qtd_ajustada'] = transacoes_ticker.apply(
        lambda row: row['quantidade'] if row.get('tipo', 'Compra') == 'Compra' else -row['quantidade'], axis=1
    )
    transacoes_ticker['posicao_acumulada'] = transacoes_ticker['qtd_ajustada'].cumsum()
    
    # Prepara dataframes para merge_asof
    posicao_ts = transacoes_ticker[['data_compra', 'posicao_acumulada']].rename(columns={'data_compra': 'data'})
    
    divs_df = dividends_hist.reset_index()
    divs_df.columns = ['data', 'valor_dividendo']
    divs_df['data'] = pd.to_datetime(divs_df['data']).dt.tz_localize(None)
    
    merged_df = pd.merge_asof(divs_df.sort_values('data'), posicao_ts.sort_values('data'), on='data', direction='backward')
    
    merged_df['posicao_acumulada'] = merged_df['posicao_acumulada'].fillna(0)
    merged_df['dividendo_recebido'] = merged_df['posicao_acumulada'] * merged_df['valor_dividendo']
    
    return merged_df[merged_df['dividendo_recebido'] > 0]['dividendo_recebido'].sum()


def pagina_dividendos():
    """Renderiza a página de dividendos."""
    st.header("💰 Dividendos")
    
    email_usuario = st.session_state.usuario_logado['email']
    
    # Carrega dados da carteira
    dados_carteira = calcular_dados_carteira(email_usuario)
    
    if dados_carteira.get("erro") == "Carteira vazia":
        st.info("Sua carteira está vazia. Adicione transações na aba 'Minha Carteira' para ver os dividendos.")
        return
    
    carteira_df = dados_carteira.get('carteira_df')
    if carteira_df is None:
        st.error("Não foi possível carregar os dados de transações da carteira.")
        return

    posicao_atual_df = dados_carteira.get('posicao_atual_df')

    # --- Seção de Resumo e Score ---
    st.subheader("🏆 Resumo e Qualidade da Carteira de Dividendos")
    score, nivel = calcular_score_dividendos(posicao_atual_df, dados_carteira)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("💰 Total de Dividendos Recebidos", formatar_real(dados_carteira.get('total_dividendos_recebidos', 0)))
    with col2:
        st.metric("⭐ Score de Dividendos", f"{score}/100", nivel)
    with col3:
        # Calcula o DY médio da carteira
        dy_medio = 0
        if posicao_atual_df is not None and not posicao_atual_df.empty:
            for _, row in posicao_atual_df.iterrows():
                try:
                    info = get_brapi_info(row['ticker'])
                    dy = info.get('dividendYield', 0) or 0
                    peso = row['Valor Atual'] / dados_carteira['valor_atual_total']
                    dy_medio += dy * peso
                except: continue
        st.metric("📈 Dividend Yield Médio", f"{dy_medio*100:.2f}%")

    # --- Seção de Renda Mensal ---
    st.markdown("---")
    st.subheader("📅 Renda Mensal de Dividendos")
    fig_mensal = gerar_grafico_dividendos_mensal(carteira_df)
    if fig_mensal:
        st.plotly_chart(fig_mensal, use_container_width=True)
    else:
        st.info("Nenhum dividendo recebido para gerar o gráfico mensal.")

    # --- Seção de Detalhes por Ativo ---
    st.markdown("---")
    st.subheader("💼 Detalhes por Ativo")

    if posicao_atual_df is not None and not posicao_atual_df.empty:
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            with st.expander(f"💹 {ticker.replace('.SA', '')} - Análise de Dividendos"):
                try:
                    info = get_brapi_info(ticker)
                    
                    # Sanity check para Dividend Yield
                    dy_atual = info.get('dividendYield', 0) or 0
                    if dy_atual > 0.30: # Se DY > 30%, é provável erro. Tenta recalcular.
                        trailing_dividend = info.get('trailingAnnualDividendRate')
                        previous_close = info.get('previousClose')
                        if trailing_dividend and previous_close and previous_close > 0:
                            dy_atual = trailing_dividend / previous_close

                    preco_medio_ativo = row['preco_medio_ponderado']
                    quantidade_atual = row['quantidade_atual']
                    
                    # Calcula YoC
                    trailing_dividend_rate = info.get('trailingAnnualDividendRate', 0) or 0
                    yoc = (trailing_dividend_rate / preco_medio_ativo * 100) if preco_medio_ativo > 0 else 0

                    # Calcula Preço Médio Líquido
                    total_dividendos_recebidos_ativo = _calcular_dividendos_por_ativo_otimizado(carteira_df, ticker)
                    dividendos_por_acao = total_dividendos_recebidos_ativo / quantidade_atual if quantidade_atual > 0 else 0
                    preco_medio_liquido = preco_medio_ativo - dividendos_por_acao

                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Dividend Yield Atual", f"{dy_atual*100:.2f}%")
                    c2.metric("Yield on Cost (YoC)", f"{yoc:.2f}%", f"{yoc - (dy_atual*100):+.2f}% vs DY Atual")
                    c3.metric("Payout Ratio", f"{info.get('payoutRatio', 0)*100:.1f}%", help="% do lucro distribuído")
                    with c4:
                        st.markdown("<div style='font-size: 0.875rem; color: rgb(38, 39, 48);'>Preço Médio Líquido</div>", unsafe_allow_html=True)
                        cor_preco_liquido = "green" if preco_medio_liquido < 0 else "inherit"
                        st.markdown(f"<div style='color: {cor_preco_liquido}; font-weight: 600; font-size: 1.875rem; line-height: 1;'>{formatar_real(preco_medio_liquido)}</div>", unsafe_allow_html=True)
                        st.caption("Preço médio - dividendos recebidos por ação")

                except Exception as e:
                    st.error(f"Não foi possível carregar detalhes para {ticker}: {e}")
    
    st.markdown("---")
    st.info("💡 **Dica:** Os dividendos são calculados automaticamente com base nas suas transações e datas de pagamento históricas.")



def main():
    """Função principal da aplicação"""
    
    # Inicialização de estados
    if 'auth_page' not in st.session_state:
        st.session_state.auth_page = "login"
    
    # Verifica autenticação
    if 'usuario_logado' not in st.session_state:
        # Páginas de autenticação
        if st.session_state.auth_page == "login":
            pagina_login()
        elif st.session_state.auth_page == "criar_conta":
            pagina_criar_conta()
        elif st.session_state.auth_page == "recuperar_senha":
            pagina_recuperar_senha()
        return
    
    # Header com informações do usuário
    col1, col2 = st.columns([3, 1])
    with col1:
        st.title("💰 Dinheiro $mart")
    with col2:
        st.success(f"👋 {st.session_state.usuario_logado['nome']}")
        if st.button("🚪 Sair"):
            del st.session_state.usuario_logado
            st.rerun()
    
    # Menu de abas horizontais
    tabs = st.tabs([
        "🏠 Dashboard",
        "💼 Minha Carteira", 
        "👁️ Watchlist",
        "📊 Análise de Ativos",
        "🧪 Backtesting Avançado",
        "📈 Análise de Mercado",
        "💰 Dividendos",
        "⚙️ Configurações",
        "❓ Ajuda"
    ])
    
    with tabs[0]:
        st.title("📊 Dashboard")
        st.info("Dashboard em desenvolvimento")
    with tabs[1]:
        st.title("💼 Minha Carteira")
        st.info("Carteira em desenvolvimento")
    with tabs[2]:
        st.title("👁️ Watchlist")
        st.info("Watchlist em desenvolvimento")
    with tabs[3]:
        st.title("📊 Análise de Ativos")
        st.info("Análise em desenvolvimento")
    with tabs[4]:
        st.info("Backtesting em desenvolvimento")
    with tabs[5]:
        st.title("📈 Análise de Mercado")
        st.info("Análise de mercado em desenvolvimento")
    with tabs[6]:
        st.title("💰 Dividendos")
        st.info("Dividendos em desenvolvimento")
    with tabs[7]:
        st.title("⚙️ Configurações")
        st.info("Configurações em desenvolvimento")
    with tabs[8]:
        st.title("❓ Ajuda")
        st.info("Ajuda em desenvolvimento")
    

    
    # Footer
    st.markdown("---")
    st.markdown("""
    <p style='text-align: center; font-size: 0.8em;'>
        <a href='https://github.com/leandrovcorrea' target='_blank' style='color: blue; text-decoration: none;'>
            Criado por Leandrovcorrea
        </a>
    </p>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()