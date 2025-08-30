import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import yfinance as yf
from datetime import datetime, timedelta

# --- Funções de UI ---

def criar_card_metrica_moderno(titulo, valor, icone, cor, delta=None, delta_cor="normal"):
    """Cria card moderno para métricas"""
    delta_html = ""
    if delta:
        cor_delta = "#28a745" if delta_cor == "normal" else "#dc3545" if delta_cor == "inverse" else "#6c757d"
        delta_html = f"<div style='font-size: 12px; color: {cor_delta}; margin-top: 5px;'>{delta}</div>"
    
    return f"""
    <div style='
        background: linear-gradient(135deg, {cor}15, {cor}05);
        border-left: 4px solid {cor};
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.05);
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

def exibir_alertas_modernos(alertas):
    """Exibe alertas com design moderno"""
    if not alertas:
        st.success("✅ Nenhum alerta importante no momento!")
        return
    
    st.subheader("🚨 Alertas da Carteira")
    
    alertas_por_severidade = {
        'error': [], 'warning': [], 'success': [], 'info': []
    }
    for alerta in alertas:
        alertas_por_severidade[alerta['severidade']].append(alerta)
    
    for severidade in ['error', 'warning', 'success', 'info']:
        for alerta in alertas_por_severidade[severidade]:
            if severidade == 'error':
                st.error(f"❌ **{alerta['tipo']}** - {alerta['ticker']}: {alerta['mensagem']}")
            elif severidade == 'warning':
                st.warning(f"⚠️ **{alerta['tipo']}** - {alerta['ticker']}: {alerta['mensagem']}")
            elif severidade == 'success':
                st.success(f"🎉 **{alerta['tipo']}** - {alerta['ticker']}: {alerta['mensagem']}")
            else:
                st.info(f"ℹ️ **{alerta['tipo']}** - {alerta['ticker']}: {alerta['mensagem']}")

# --- Funções de Cálculo e Análise ---

@st.cache_data(ttl=1800)
def calcular_metricas_avancadas(posicao_atual_df, dados_carteira):
    """Calcula métricas avançadas de performance"""
    if posicao_atual_df.empty: return {}
    
    metricas = {}
    if dados_carteira['total_investido'] > 0:
        metricas['roi_total'] = ((dados_carteira['valor_atual_total'] - dados_carteira['total_investido']) / dados_carteira['total_investido']) * 100
    
    dy_total = 0
    valor_total_dy = 0
    for _, row in posicao_atual_df.iterrows():
        try:
            info = yf.Ticker(row['ticker']).info
            dy = info.get('dividendYield', 0) or 0
            if dy > 0:
                dy_total += dy * row['Valor Atual']
                valor_total_dy += row['Valor Atual']
        except: continue
    
    if valor_total_dy > 0:
        metricas['dy_medio'] = (dy_total / valor_total_dy) * 100
    
    return metricas

@st.cache_data(ttl=3600)
def criar_heatmap_correlacao(posicao_atual_df):
    """Cria heatmap de correlação entre ativos"""
    if len(posicao_atual_df) < 2: return None
    
    tickers = posicao_atual_df['ticker'].tolist()
    dados_historicos = yf.download(tickers, period="1y", progress=False)['Close']
    if dados_historicos.empty: return None
    
    correlacao = dados_historicos.corr()
    correlacao.index = [ticker.replace('.SA', '') for ticker in correlacao.index]
    correlacao.columns = [ticker.replace('.SA', '') for ticker in correlacao.columns]
    
    fig = px.imshow(correlacao, title="Correlação entre Ativos (1 Ano)", color_continuous_scale="RdBu", text_auto=True)
    fig.update_layout(height=500)
    return fig

@st.cache_data(ttl=3600)
def criar_grafico_risco_retorno(posicao_atual_df):
    """Gráfico de bolhas: Risco vs Retorno"""
    if posicao_atual_df.empty: return None
    
    dados_grafico = []
    for _, row in posicao_atual_df.iterrows():
        try:
            hist = yf.Ticker(row['ticker']).history(period="1y")
            if hist.empty: continue
            retornos = hist['Close'].pct_change().dropna()
            if len(retornos) < 50: continue
            
            retorno_anual = (retornos.mean() * 252) * 100
            volatilidade = (retornos.std() * np.sqrt(252)) * 100
            
            dados_grafico.append({
                'ticker': row['ticker'].replace('.SA', ''),
                'retorno': retorno_anual,
                'volatilidade': volatilidade,
                'valor': row['Valor Atual']
            })
        except: continue
    
    if not dados_grafico: return None
    
    df_grafico = pd.DataFrame(dados_grafico)
    fig = px.scatter(
        df_grafico, x='volatilidade', y='retorno', size='valor', hover_name='ticker',
        title="Risco vs Retorno dos Ativos (1 Ano)",
        labels={'volatilidade': 'Volatilidade Anual (%)', 'retorno': 'Retorno Anual (%)'},
        color='retorno', color_continuous_scale='RdYlGn'
    )
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.update_layout(height=500, showlegend=False)
    return fig

@st.cache_data(ttl=1800)
def criar_treemap_carteira(posicao_atual_df):
    """Cria treemap da carteira por setores"""
    if posicao_atual_df.empty: return None
    
    dados_treemap = []
    for _, row in posicao_atual_df.iterrows():
        try:
            info = yf.Ticker(row['ticker']).info
            setor = info.get('sector', 'Outros')
            dados_treemap.append({
                'ticker': row['ticker'].replace('.SA', ''),
                'setor': setor,
                'valor': row['Valor Atual']
            })
        except:
            dados_treemap.append({
                'ticker': row['ticker'].replace('.SA', ''),
                'setor': 'Outros',
                'valor': row['Valor Atual']
            })
    
    df_treemap = pd.DataFrame(dados_treemap)
    fig = px.treemap(df_treemap, path=['setor', 'ticker'], values='valor', title="Distribuição da Carteira por Setores")
    fig.update_layout(height=500)
    return fig

def verificar_alertas_inteligentes(posicao_atual_df, alocacao_ideal_df, dados_carteira):
    """Sistema de alertas inteligentes"""
    alertas = []
    
    # Alerta de rebalanceamento
    if not alocacao_ideal_df.empty and dados_carteira['valor_atual_total'] > 0:
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            peso_atual = (row['Valor Atual'] / dados_carteira['valor_atual_total']) * 100
            ideal = alocacao_ideal_df[alocacao_ideal_df['ticker'] == ticker]
            if not ideal.empty:
                peso_ideal = ideal.iloc[0]['percentual_alvo']
                diferenca = abs(peso_atual - peso_ideal)
                if diferenca > 5:
                    alertas.append({
                        'tipo': 'Rebalanceamento', 'ticker': ticker.replace('.SA', ''),
                        'mensagem': f"Fora do target por {diferenca:.1f}%",
                        'severidade': 'warning'
                    })
    
    # Alerta de concentração
    if dados_carteira['valor_atual_total'] > 0:
        concentracao_max = posicao_atual_df['Valor Atual'].max() / dados_carteira['valor_atual_total'] * 100
        if concentracao_max > 40:
            ticker_concentrado = posicao_atual_df.loc[posicao_atual_df['Valor Atual'].idxmax(), 'ticker'].replace('.SA', '')
            alertas.append({
                'tipo': 'Concentração', 'ticker': ticker_concentrado,
                'mensagem': f"Alta concentração em um ativo ({concentracao_max:.1f}%)",
                'severidade': 'error'
            })
    
    return alertas

def _gerar_analise_inteligente_carteira(posicao_atual_df, dados_carteira):
    """Gera análise inteligente da carteira usando IA"""
    try:
        if posicao_atual_df.empty:
            return None
        
        # Calcula métricas básicas
        num_ativos = len(posicao_atual_df)
        valor_total = dados_carteira.get('valor_atual_total', 0)
        
        # Score base
        score_geral = 50
        recomendacoes = []
        pontos_fortes = []
        pontos_atencao = []
        
        # Análise de diversificação
        if num_ativos >= 8:
            diversificacao = "Boa"
            score_geral += 15
            pontos_fortes.append("Boa diversificação com múltiplos ativos")
        elif num_ativos >= 5:
            diversificacao = "Média"
            score_geral += 5
        else:
            diversificacao = "Baixa"
            score_geral -= 10
            pontos_atencao.append("Poucos ativos na carteira - considere diversificar")
            recomendacoes.append("Adicione mais ativos para reduzir o risco de concentração")
        
        # Análise de concentração
        concentracao_max = (posicao_atual_df['Valor Atual'].max() / valor_total * 100) if valor_total > 0 else 0
        if concentracao_max > 40:
            score_geral -= 20
            pontos_atencao.append(f"Alta concentração em um ativo ({concentracao_max:.1f}%)")
            recomendacoes.append("Reduza a concentração no ativo principal")
        elif concentracao_max < 20:
            score_geral += 10
            pontos_fortes.append("Boa distribuição entre os ativos")
        
        # Análise de performance
        if 'Lucro/Prejuízo Não Realizado' in posicao_atual_df.columns:
            lucro_total = posicao_atual_df['Lucro/Prejuízo Não Realizado'].sum()
            if lucro_total > 0:
                score_geral += 15
                pontos_fortes.append("Carteira com resultado positivo")
            else:
                score_geral -= 10
                pontos_atencao.append("Carteira com resultado negativo")
        
        # Análise de setores (simplificada)
        try:
            setores = set()
            for _, row in posicao_atual_df.iterrows():
                info = yf.Ticker(row['ticker']).info
                setor = info.get('sector', 'Outros')
                setores.add(setor)
            
            num_setores = len(setores)
            if num_setores >= 5:
                score_geral += 10
                pontos_fortes.append(f"Diversificação em {num_setores} setores")
            elif num_setores <= 2:
                score_geral -= 5
                pontos_atencao.append("Concentração em poucos setores")
                recomendacoes.append("Considere diversificar em mais setores")
        except:
            pass
        
        # Determina nível de risco
        if concentracao_max > 50 or num_ativos < 3:
            nivel_risco = "Alto"
        elif concentracao_max > 30 or num_ativos < 5:
            nivel_risco = "Médio"
        else:
            nivel_risco = "Baixo"
        
        # Recomendações gerais
        if not recomendacoes:
            recomendacoes.append("Continue monitorando sua carteira regularmente")
        
        if not pontos_fortes:
            pontos_fortes.append("Carteira em processo de construção")
        
        # Garante score entre 0 e 100
        score_geral = max(0, min(100, score_geral))
        
        return {
            'score_geral': score_geral,
            'nivel_risco': nivel_risco,
            'diversificacao': diversificacao,
            'recomendacoes': recomendacoes,
            'pontos_fortes': pontos_fortes,
            'pontos_atencao': pontos_atencao
        }
        
    except Exception as e:
        # Em caso de erro, retorna análise básica
        return {
            'score_geral': 50,
            'nivel_risco': 'Médio',
            'diversificacao': 'Média',
            'recomendacoes': ['Análise detalhada indisponível no momento'],
            'pontos_fortes': ['Carteira ativa'],
            'pontos_atencao': ['Verifique os dados dos ativos']
        }