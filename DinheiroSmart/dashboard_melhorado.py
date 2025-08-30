"""
Dashboard Melhorado - Dinheiro Smart
Implementação das principais melhorias identificadas
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
from datetime import datetime, timedelta
import asyncio
from concurrent.futures import ThreadPoolExecutor
import requests
import feedparser

def criar_card_metrica_moderno(titulo, valor, icone, cor, delta=None, delta_cor="normal"):
    """Cria card moderno para métricas"""
    delta_html = ""
    if delta:
        delta_color = "#28a745" if delta_cor == "normal" else "#dc3545" if delta_cor == "inverse" else "#6c757d"
        delta_html = f"<div style='font-size: 12px; color: {delta_color}; margin-top: 5px;'>{delta}</div>"
    
    return f"""
    <div style='
        background: linear-gradient(135deg, {cor}15, {cor}05);
        border-left: 4px solid {cor};
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        margin: 10px 0;
        transition: transform 0.2s ease;
    '>
        <div style='display: flex; align-items: center; margin-bottom: 10px;'>
            <span style='font-size: 24px; margin-right: 10px;'>{icone}</span>
            <span style='color: #666; font-size: 14px; font-weight: 500;'>{titulo}</span>
        </div>
        <div style='font-size: 28px; font-weight: bold; color: {cor}; margin-bottom: 5px;'>{valor}</div>
        {delta_html}
    </div>
    """

def calcular_metricas_avancadas(posicao_atual_df, dados_carteira):
    """Calcula métricas avançadas de performance"""
    try:
        if posicao_atual_df.empty:
            return {}
        
        metricas = {}
        
        # ROI Total
        if dados_carteira['total_investido'] > 0:
            roi_total = ((dados_carteira['valor_atual_total'] - dados_carteira['total_investido']) / dados_carteira['total_investido']) * 100
            metricas['roi_total'] = roi_total
        
        # Dividend Yield médio da carteira
        dy_total = 0
        valor_total = 0
        
        for _, row in posicao_atual_df.iterrows():
            try:
                ticker = row['ticker']
                info = yf.Ticker(ticker).info
                dy = info.get('dividendYield', 0) or 0
                valor_ativo = row['Valor Atual']
                
                dy_total += dy * valor_ativo
                valor_total += valor_ativo
            except:
                continue
        
        if valor_total > 0:
            metricas['dy_medio'] = (dy_total / valor_total) * 100
        
        # Concentração (Índice Herfindahl)
        if dados_carteira['valor_atual_total'] > 0:
            pesos = [(row['Valor Atual'] / dados_carteira['valor_atual_total']) for _, row in posicao_atual_df.iterrows()]
            hhi = sum([peso**2 for peso in pesos]) * 10000
            metricas['concentracao'] = hhi
        
        # Número de setores
        setores = set()
        for _, row in posicao_atual_df.iterrows():
            try:
                ticker = row['ticker']
                info = yf.Ticker(ticker).info
                setor = info.get('sector', 'Outros')
                setores.add(setor)
            except:
                continue
        
        metricas['num_setores'] = len(setores)
        
        return metricas
        
    except Exception as e:
        st.error(f"Erro ao calcular métricas avançadas: {e}")
        return {}

def criar_heatmap_correlacao(posicao_atual_df):
    """Cria heatmap de correlação entre ativos"""
    try:
        if len(posicao_atual_df) < 2:
            return None
        
        tickers = posicao_atual_df['ticker'].tolist()
        
        # Busca dados históricos (6 meses)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=180)
        
        dados_historicos = yf.download(tickers, start=start_date, end=end_date, progress=False)['Close']
        
        if dados_historicos.empty:
            return None
        
        # Calcula correlação
        correlacao = dados_historicos.corr()
        
        # Remove .SA dos nomes para visualização
        correlacao.index = [ticker.replace('.SA', '') for ticker in correlacao.index]
        correlacao.columns = [ticker.replace('.SA', '') for ticker in correlacao.columns]
        
        # Cria heatmap
        fig = px.imshow(
            correlacao,
            title="📊 Correlação entre Ativos da Carteira (6 meses)",
            color_continuous_scale="RdBu",
            aspect="auto",
            text_auto=True
        )
        
        fig.update_layout(
            height=400,
            title_font_size=16,
            font_size=12
        )
        
        return fig
        
    except Exception as e:
        st.error(f"Erro ao criar heatmap: {e}")
        return None

def criar_grafico_risco_retorno(posicao_atual_df):
    """Gráfico de bolhas: Risco vs Retorno"""
    try:
        if posicao_atual_df.empty:
            return None
        
        dados_grafico = []
        
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            try:
                # Busca dados históricos (1 ano)
                hist = yf.Ticker(ticker).history(period="1y")
                if hist.empty:
                    continue
                
                retornos = hist['Close'].pct_change().dropna()
                
                if len(retornos) < 50:  # Dados insuficientes
                    continue
                
                retorno_anual = (retornos.mean() * 252) * 100
                volatilidade = (retornos.std() * np.sqrt(252)) * 100
                valor_investido = row['Valor Atual']
                
                dados_grafico.append({
                    'ticker': ticker.replace('.SA', ''),
                    'retorno': retorno_anual,
                    'volatilidade': volatilidade,
                    'valor': valor_investido,
                    'peso': (valor_investido / posicao_atual_df['Valor Atual'].sum()) * 100
                })
            except:
                continue
        
        if not dados_grafico:
            return None
        
        df_grafico = pd.DataFrame(dados_grafico)
        
        fig = px.scatter(
            df_grafico,
            x='volatilidade',
            y='retorno',
            size='valor',
            hover_name='ticker',
            hover_data={'peso': ':.1f'},
            title="⚖️ Risco vs Retorno dos Ativos (1 ano)",
            labels={
                'volatilidade': 'Volatilidade Anual (%)', 
                'retorno': 'Retorno Anual (%)',
                'peso': 'Peso na Carteira (%)'
            },
            color='retorno',
            color_continuous_scale='RdYlGn'
        )
        
        # Adiciona linha de referência (retorno = 0)
        fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
        
        fig.update_layout(
            height=500,
            title_font_size=16,
            showlegend=False
        )
        
        return fig
        
    except Exception as e:
        st.error(f"Erro ao criar gráfico risco-retorno: {e}")
        return None

def verificar_alertas_inteligentes(posicao_atual_df, alocacao_ideal_df, dados_carteira):
    """Sistema de alertas inteligentes"""
    alertas = []
    
    try:
        # Alerta de rebalanceamento
        if not alocacao_ideal_df.empty and dados_carteira['valor_atual_total'] > 0:
            for _, row in posicao_atual_df.iterrows():
                ticker = row['ticker']
                peso_atual = (row['Valor Atual'] / dados_carteira['valor_atual_total']) * 100
                
                ideal = alocacao_ideal_df[alocacao_ideal_df['ticker'] == ticker]
                if not ideal.empty:
                    peso_ideal = ideal.iloc[0]['percentual_alvo']
                    diferenca = abs(peso_atual - peso_ideal)
                    
                    if diferenca > 5:  # Mais de 5% de diferença
                        alertas.append({
                            'tipo': '⚖️ Rebalanceamento',
                            'ticker': ticker.replace('.SA', ''),
                            'mensagem': f"Fora do target por {diferenca:.1f}% (atual: {peso_atual:.1f}%, ideal: {peso_ideal:.1f}%)",
                            'severidade': 'warning' if diferenca < 10 else 'error'
                        })
        
        # Alerta de performance
        for _, row in posicao_atual_df.iterrows():
            if 'Variação (%)' in row and pd.notna(row['Variação (%)']):
                variacao = row['Variação (%)']
                ticker = row['ticker'].replace('.SA', '')
                
                if variacao < -20:
                    alertas.append({
                        'tipo': '📉 Performance',
                        'ticker': ticker,
                        'mensagem': f"Queda significativa de {variacao:.1f}%",
                        'severidade': 'error'
                    })
                elif variacao > 50:
                    alertas.append({
                        'tipo': '📈 Performance',
                        'ticker': ticker,
                        'mensagem': f"Alta expressiva de {variacao:.1f}%",
                        'severidade': 'success'
                    })
        
        # Alerta de concentração
        if dados_carteira['valor_atual_total'] > 0:
            concentracao_max = posicao_atual_df['Valor Atual'].max() / dados_carteira['valor_atual_total'] * 100
            if concentracao_max > 40:
                ticker_concentrado = posicao_atual_df.loc[posicao_atual_df['Valor Atual'].idxmax(), 'ticker'].replace('.SA', '')
                alertas.append({
                    'tipo': '🎯 Concentração',
                    'ticker': ticker_concentrado,
                    'mensagem': f"Alta concentração em um ativo ({concentracao_max:.1f}%)",
                    'severidade': 'warning'
                })
        
        # Alerta de diversificação
        num_ativos = len(posicao_atual_df)
        if num_ativos < 5:
            alertas.append({
                'tipo': '🌐 Diversificação',
                'ticker': 'Carteira',
                'mensagem': f"Poucos ativos na carteira ({num_ativos}). Considere diversificar mais.",
                'severidade': 'info'
            })
        
        return alertas
        
    except Exception as e:
        st.error(f"Erro ao verificar alertas: {e}")
        return []

def exibir_alertas_modernos(alertas):
    """Exibe alertas com design moderno"""
    if not alertas:
        st.success("✅ Nenhum alerta importante no momento!")
        return
    
    st.subheader("🚨 Alertas da Carteira")
    
    # Agrupa alertas por severidade
    alertas_por_severidade = {
        'error': [],
        'warning': [],
        'success': [],
        'info': []
    }
    
    for alerta in alertas:
        alertas_por_severidade[alerta['severidade']].append(alerta)
    
    # Exibe alertas por ordem de prioridade
    for severidade in ['error', 'warning', 'success', 'info']:
        alertas_grupo = alertas_por_severidade[severidade]
        if not alertas_grupo:
            continue
        
        for alerta in alertas_grupo:
            if severidade == 'error':
                st.error(f"❌ **{alerta['tipo']}** - {alerta['ticker']}: {alerta['mensagem']}")
            elif severidade == 'warning':
                st.warning(f"⚠️ **{alerta['tipo']}** - {alerta['ticker']}: {alerta['mensagem']}")
            elif severidade == 'success':
                st.success(f"🎉 **{alerta['tipo']}** - {alerta['ticker']}: {alerta['mensagem']}")
            else:
                st.info(f"ℹ️ **{alerta['tipo']}** - {alerta['ticker']}: {alerta['mensagem']}")

@st.cache_data(ttl=3600)
def obter_noticias_mercado():
    """Obtém notícias relevantes do mercado"""
    try:
        feeds = [
            'https://news.google.com/rss/search?q=bolsa+valores+brasil&hl=pt-BR&gl=BR&ceid=BR:pt-419',
            'https://news.google.com/rss/search?q=economia+brasil&hl=pt-BR&gl=BR&ceid=BR:pt-419'
        ]
        
        noticias = []
        for feed_url in feeds:
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:2]:  # 2 notícias por feed
                    noticias.append({
                        'titulo': entry.title,
                        'link': entry.link,
                        'data': entry.get('published', 'Data não disponível'),
                        'fonte': entry.get('source', {}).get('title', 'Google News')
                    })
            except:
                continue
        
        return noticias[:6]  # Máximo 6 notícias
        
    except Exception as e:
        st.error(f"Erro ao obter notícias: {e}")
        return []

def exibir_noticias_mercado():
    """Exibe notícias do mercado"""
    st.subheader("📰 Notícias do Mercado")
    
    noticias = obter_noticias_mercado()
    
    if not noticias:
        st.info("Não foi possível carregar notícias no momento.")
        return
    
    for noticia in noticias:
        with st.expander(f"📄 {noticia['titulo'][:80]}..."):
            st.write(f"**Fonte:** {noticia['fonte']}")
            st.write(f"**Data:** {noticia['data']}")
            st.markdown(f"[🔗 Ler notícia completa]({noticia['link']})")

def criar_treemap_carteira(posicao_atual_df):
    """Cria treemap da carteira por setores"""
    try:
        if posicao_atual_df.empty:
            return None
        
        # Busca setores dos ativos
        dados_treemap = []
        
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            try:
                info = yf.Ticker(ticker).info
                setor = info.get('sector', 'Outros')
                
                dados_treemap.append({
                    'ticker': ticker.replace('.SA', ''),
                    'setor': setor,
                    'valor': row['Valor Atual'],
                    'peso': (row['Valor Atual'] / posicao_atual_df['Valor Atual'].sum()) * 100
                })
            except:
                dados_treemap.append({
                    'ticker': ticker.replace('.SA', ''),
                    'setor': 'Outros',
                    'valor': row['Valor Atual'],
                    'peso': (row['Valor Atual'] / posicao_atual_df['Valor Atual'].sum()) * 100
                })
        
        df_treemap = pd.DataFrame(dados_treemap)
        
        fig = px.treemap(
            df_treemap,
            path=['setor', 'ticker'],
            values='valor',
            title="🌳 Distribuição da Carteira por Setores",
            hover_data={'peso': ':.1f'}
        )
        
        fig.update_layout(
            height=500,
            title_font_size=16
        )
        
        return fig
        
    except Exception as e:
        st.error(f"Erro ao criar treemap: {e}")
        return None

def dashboard_melhorado(email_usuario):
    """Dashboard melhorado com todas as funcionalidades"""
    
    st.header("🏠 Dashboard Inteligente")
    
    # Carrega dados da carteira
    with st.spinner("Carregando dados da carteira..."):
        from app import calcular_dados_carteira, carregar_alocacao_ideal_usuario
        dados_carteira = calcular_dados_carteira(email_usuario)
        alocacao_ideal_df = carregar_alocacao_ideal_usuario(email_usuario)
    
    if dados_carteira.get("erro") == "Carteira vazia":
        st.info("Sua carteira está vazia. Adicione uma transação na aba 'Minha Carteira' para ver o dashboard.")
        return
    elif dados_carteira.get("erro"):
        st.error(f"Erro ao carregar dados: {dados_carteira['erro']}")
        return
    
    posicao_atual_df = dados_carteira['posicao_atual_df']
    
    # Calcula métricas avançadas
    metricas_avancadas = calcular_metricas_avancadas(posicao_atual_df, dados_carteira)
    
    # === SEÇÃO 1: MÉTRICAS PRINCIPAIS ===
    st.subheader("💰 Resumo Financeiro")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(
            criar_card_metrica_moderno(
                "Patrimônio Total",
                f"R$ {dados_carteira['valor_atual_total']:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                "💎",
                "#2E86AB",
                f"Custo: R$ {dados_carteira['total_investido']:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            ),
            unsafe_allow_html=True
        )
    
    with col2:
        lucro_total = dados_carteira['valor_atual_total'] - dados_carteira['total_investido']
        cor_lucro = "#28a745" if lucro_total >= 0 else "#dc3545"
        st.markdown(
            criar_card_metrica_moderno(
                "Resultado Total",
                f"R$ {lucro_total:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                "📊" if lucro_total >= 0 else "📉",
                cor_lucro,
                f"ROI: {metricas_avancadas.get('roi_total', 0):.1f}%" if 'roi_total' in metricas_avancadas else None
            ),
            unsafe_allow_html=True
        )
    
    with col3:
        st.markdown(
            criar_card_metrica_moderno(
                "Dividendos Recebidos",
                f"R$ {dados_carteira['total_dividendos_recebidos']:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                "💵",
                "#17a2b8",
                f"DY Médio: {metricas_avancadas.get('dy_medio', 0):.1f}%" if 'dy_medio' in metricas_avancadas else None
            ),
            unsafe_allow_html=True
        )
    
    with col4:
        num_ativos = len(posicao_atual_df) if not posicao_atual_df.empty else 0
        st.markdown(
            criar_card_metrica_moderno(
                "Diversificação",
                f"{num_ativos} ativos",
                "🌐",
                "#6f42c1",
                f"{metricas_avancadas.get('num_setores', 0)} setores" if 'num_setores' in metricas_avancadas else None
            ),
            unsafe_allow_html=True
        )
    
    st.markdown("---")
    
    # === SEÇÃO 2: ALERTAS ===
    alertas = verificar_alertas_inteligentes(posicao_atual_df, alocacao_ideal_df, dados_carteira)
    exibir_alertas_modernos(alertas)
    
    st.markdown("---")
    
    # === SEÇÃO 3: VISUALIZAÇÕES AVANÇADAS ===
    if not posicao_atual_df.empty:
        
        # Abas para diferentes visualizações
        tab1, tab2, tab3, tab4 = st.tabs(["📊 Análise de Risco", "🔗 Correlações", "🌳 Distribuição", "📰 Mercado"])
        
        with tab1:
            col1, col2 = st.columns(2)
            
            with col1:
                # Gráfico Risco vs Retorno
                fig_risco = criar_grafico_risco_retorno(posicao_atual_df)
                if fig_risco:
                    st.plotly_chart(fig_risco, use_container_width=True)
                else:
                    st.info("Dados insuficientes para análise de risco-retorno")
            
            with col2:
                # Métricas de risco
                st.subheader("📊 Métricas de Risco")
                
                if 'concentracao' in metricas_avancadas:
                    hhi = metricas_avancadas['concentracao']
                    if hhi < 1500:
                        nivel_concentracao = "Baixa"
                        cor_concentracao = "green"
                    elif hhi < 2500:
                        nivel_concentracao = "Moderada"
                        cor_concentracao = "orange"
                    else:
                        nivel_concentracao = "Alta"
                        cor_concentracao = "red"
                    
                    st.markdown(f"**Concentração:** <span style='color:{cor_concentracao}'>{nivel_concentracao}</span> (HHI: {hhi:.0f})", unsafe_allow_html=True)
                
                # Maior posição
                if dados_carteira['valor_atual_total'] > 0:
                    maior_posicao = posicao_atual_df['Valor Atual'].max() / dados_carteira['valor_atual_total'] * 100
                    st.metric("Maior Posição", f"{maior_posicao:.1f}%")
                
                # Número de ativos
                st.metric("Total de Ativos", num_ativos)
                st.metric("Setores Diferentes", metricas_avancadas.get('num_setores', 0))
        
        with tab2:
            # Heatmap de correlação
            fig_corr = criar_heatmap_correlacao(posicao_atual_df)
            if fig_corr:
                st.plotly_chart(fig_corr, use_container_width=True)
                
                st.info("""
                **Como interpretar:**
                - 🟥 Vermelho: Correlação negativa (ativos se movem em direções opostas)
                - ⬜ Branco: Sem correlação (movimentos independentes)  
                - 🟦 Azul: Correlação positiva (ativos se movem na mesma direção)
                """)
            else:
                st.info("Necessário pelo menos 2 ativos para análise de correlação")
        
        with tab3:
            # Treemap por setores
            fig_tree = criar_treemap_carteira(posicao_atual_df)
            if fig_tree:
                st.plotly_chart(fig_tree, use_container_width=True)
            
            # Distribuição atual vs ideal
            col1, col2 = st.columns(2)
            
            with col1:
                if dados_carteira['valor_atual_total'] > 0:
                    posicao_atual_df['% Atual'] = (posicao_atual_df['Valor Atual'] / dados_carteira['valor_atual_total']) * 100
                    
                    fig_atual = px.pie(
                        posicao_atual_df,
                        values='% Atual',
                        names=posicao_atual_df['ticker'].str.replace('.SA', ''),
                        title='Distribuição Atual',
                        hole=.3
                    )
                    st.plotly_chart(fig_atual, use_container_width=True)
            
            with col2:
                if not alocacao_ideal_df.empty:
                    alocacao_ideal_df['ticker_clean'] = alocacao_ideal_df['ticker'].str.replace('.SA', '')
                    
                    fig_ideal = px.pie(
                        alocacao_ideal_df,
                        values='percentual_alvo',
                        names='ticker_clean',
                        title='Distribuição Ideal',
                        hole=.3
                    )
                    st.plotly_chart(fig_ideal, use_container_width=True)
                else:
                    st.info("Defina sua alocação ideal na aba 'Minha Carteira'")
        
        with tab4:
            # Notícias do mercado
            exibir_noticias_mercado()
    
    else:
        st.info("Adicione ativos à sua carteira para ver as análises avançadas.")

# Função para integrar ao app principal
def renderizar_dashboard_melhorado():
    """Função para ser chamada no app principal"""
    if 'usuario_logado' in st.session_state and st.session_state.usuario_logado:
        email_usuario = st.session_state.usuario_logado['email']
        dashboard_melhorado(email_usuario)
    else:
        st.error("Usuário não logado")

if __name__ == "__main__":
    # Para teste independente
    st.set_page_config(page_title="Dashboard Melhorado", layout="wide")
    renderizar_dashboard_melhorado()