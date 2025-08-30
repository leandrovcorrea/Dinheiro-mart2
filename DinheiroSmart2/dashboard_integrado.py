"""
Exemplo de integração das melhorias visuais no dashboard existente.
Este arquivo mostra como modificar a função pagina_dashboard() para incluir as melhorias.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dashboard_melhorado import (
    exibir_resumo_executivo_melhorado,
    exibir_metricas_cards_melhoradas,
    exibir_timeline_atividades,
    criar_grafico_gauge_performance,
    exibir_insights_ia_melhorados
)

def pagina_dashboard_melhorada():
    """Versão melhorada da página do dashboard"""
    st.header("🏠 Dashboard")
    email_usuario = st.session_state.usuario_logado['email']

    # Carrega dados da carteira
    with st.spinner("Carregando dados da carteira..."):
        from app import calcular_dados_carteira, verificar_e_enviar_alertas
        dados_carteira = calcular_dados_carteira(email_usuario)
        verificar_e_enviar_alertas(email_usuario, dados_carteira)

    if dados_carteira.get("erro") == "Carteira vazia":
        st.info("Sua carteira está vazia. Adicione uma transação na aba 'Minha Carteira' para ver o resumo aqui.")
        return
    elif dados_carteira.get("erro"):
        st.error(f"Ocorreu um erro ao carregar o resumo da sua carteira: {dados_carteira['erro']}")
        return

    # 1. RESUMO EXECUTIVO MELHORADO (novo)
    exibir_resumo_executivo_melhorado(dados_carteira)

    # 2. CARDS DE MÉTRICAS MELHORADOS (substitui as métricas antigas)
    st.subheader("📊 Métricas Principais")
    exibir_metricas_cards_melhoradas(dados_carteira)

    # 3. SEÇÃO DE PERFORMANCE COM GAUGE (novo)
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📈 Evolução do Patrimônio")
        # Mantém o gráfico de evolução existente
        from app import gerar_grafico_evolucao_patrimonio, carregar_alocacao_ideal_usuario
        
        # Seleção de índices (mantém a lógica existente)
        opcoes_indices_display = {
            "IBOV": "🇧🇷 IBOV",
            "S&P 500 (SPX)": "🇺🇸 S&P 500",
            "SMLL": "📈 SMLL",
            "IVVB11": "🌍 IVVB11"
        }

        if 'dashboard_selected_indices' not in st.session_state:
            st.session_state.dashboard_selected_indices = []

        st.write("Comparar rentabilidade com:")
        cols = st.columns(len(opcoes_indices_display))

        for i, (key, display_name) in enumerate(opcoes_indices_display.items()):
            with cols[i]:
                is_selected = key in st.session_state.dashboard_selected_indices
                button_type = "primary" if is_selected else "secondary"
                if st.button(display_name, key=f"index_btn_{key}", type=button_type, use_container_width=True):
                    if is_selected: 
                        st.session_state.dashboard_selected_indices.remove(key)
                    else: 
                        st.session_state.dashboard_selected_indices.append(key)
                    st.rerun()

        indices_selecionados = st.session_state.dashboard_selected_indices

        with st.spinner("Gerando gráfico de evolução..."):
            fig_evolucao = gerar_grafico_evolucao_patrimonio(email_usuario, indices_selecionados)
            if fig_evolucao:
                st.plotly_chart(fig_evolucao, use_container_width=True)
            else:
                st.info("Não foi possível gerar o gráfico de evolução do patrimônio.")
    
    with col2:
        st.subheader("🎯 Performance")
        # Calcula rentabilidade para o gauge
        custo_total = dados_carteira.get('total_investido', 0)
        valor_atual = dados_carteira.get('valor_atual_total', 0)
        rentabilidade = ((valor_atual - custo_total) / custo_total * 100) if custo_total > 0 else 0
        
        # Exibe o gauge de performance
        fig_gauge = criar_grafico_gauge_performance(rentabilidade)
        st.plotly_chart(fig_gauge, use_container_width=True)

    # 4. DISTRIBUIÇÃO DA CARTEIRA (mantém a lógica existente, mas com melhor layout)
    st.markdown("---")
    st.subheader("🥧 Distribuição da Carteira")
    
    posicao_atual_df = dados_carteira['posicao_atual_df']
    if not posicao_atual_df.empty and dados_carteira['valor_atual_total'] > 0:
        posicao_atual_df['% Atual'] = (posicao_atual_df['Valor Atual'] / dados_carteira['valor_atual_total']) * 100
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Gráfico de distribuição atual (mantém a lógica existente)
            all_tickers_in_charts = set(posicao_atual_df['ticker'].tolist())
            alocacao_ideal_df = carregar_alocacao_ideal_usuario(email_usuario)
            tickers_atuais = posicao_atual_df['ticker'].tolist()
            alocacao_ideal_filtrada = alocacao_ideal_df[alocacao_ideal_df['ticker'].isin(tickers_atuais)]
            all_tickers_in_charts.update(alocacao_ideal_filtrada['ticker'].tolist())

            sorted_tickers_for_charts = sorted(list(all_tickers_in_charts))
            color_palette = px.colors.qualitative.Dark24
            ticker_color_map = {ticker: color_palette[i % len(color_palette)] for i, ticker in enumerate(sorted_tickers_for_charts)}

            fig_pie_atual = px.pie(
                posicao_atual_df.sort_values(by="ticker"),
                values='% Atual',
                names='ticker',
                category_orders={"ticker": sorted_tickers_for_charts},
                title='Distribuição Atual',
                hole=.3,
                color='ticker',
                color_discrete_map=ticker_color_map
            )
            st.plotly_chart(fig_pie_atual, use_container_width=True)
        
        with col2:
            # Gráfico de distribuição ideal (mantém a lógica existente)
            if not alocacao_ideal_filtrada.empty and alocacao_ideal_filtrada['percentual_alvo'].sum() > 0:
                fig_pie_ideal = px.pie(
                    alocacao_ideal_filtrada.sort_values(by="ticker"),
                    values='percentual_alvo',
                    names='ticker',
                    title='Distribuição Ideal',
                    category_orders={"ticker": sorted_tickers_for_charts},
                    hole=.3,
                    color='ticker',
                    color_discrete_map=ticker_color_map
                )
                st.plotly_chart(fig_pie_ideal, use_container_width=True)
            else:
                st.markdown("<div style='text-align: center; padding-top: 80px;'>Defina sua alocação ideal na aba 'Minha Carteira' para visualizar o gráfico.</div>", unsafe_allow_html=True)
    else:
        st.info("Não há ativos em sua carteira para exibir a distribuição.")

    # 5. SEÇÃO DE INSIGHTS E ATIVIDADES (novo)
    st.markdown("---")
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Insights da IA melhorados
        exibir_insights_ia_melhorados(dados_carteira, posicao_atual_df)
    
    with col2:
        # Timeline de atividades recentes
        exibir_timeline_atividades(email_usuario)

    # 6. ANÁLISE INTELIGENTE DA CARTEIRA (mantém a lógica existente)
    st.markdown("---")
    st.subheader("🧠 Análise Inteligente da Carteira")
    
    if not posicao_atual_df.empty:
        with st.spinner("Analisando sua carteira com IA..."):
            from app import _gerar_analise_inteligente_carteira
            analise_ia = _gerar_analise_inteligente_carteira(posicao_atual_df, dados_carteira)
        
        if analise_ia:
            # Score geral da carteira com visual melhorado
            col1, col2, col3 = st.columns(3)
            
            with col1:
                score_geral = analise_ia.get('score_geral', 0)
                cor_score = "#28a745" if score_geral >= 70 else "#ffc107" if score_geral >= 50 else "#dc3545"
                st.markdown(f"""
                <div style='
                    background: {cor_score}15;
                    border: 2px solid {cor_score};
                    border-radius: 15px;
                    padding: 20px;
                    text-align: center;
                '>
                    <h4 style='margin: 0; color: #666;'>Score da Carteira</h4>
                    <h1 style='margin: 10px 0; color: {cor_score}; font-size: 2.5rem;'>{score_geral:.0f}/100</h1>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                risco = analise_ia.get('nivel_risco', 'Médio')
                cor_risco = "#dc3545" if risco == "Alto" else "#ffc107" if risco == "Médio" else "#28a745"
                st.markdown(f"""
                <div style='
                    background: {cor_risco}15;
                    border: 2px solid {cor_risco};
                    border-radius: 15px;
                    padding: 20px;
                    text-align: center;
                '>
                    <h4 style='margin: 0; color: #666;'>Nível de Risco</h4>
                    <h2 style='margin: 10px 0; color: {cor_risco};'>{risco}</h2>
                </div>
                """, unsafe_allow_html=True)
            
            with col3:
                diversificacao = analise_ia.get('diversificacao', 'Média')
                cor_div = "#28a745" if diversificacao == "Boa" else "#ffc107" if diversificacao == "Média" else "#dc3545"
                st.markdown(f"""
                <div style='
                    background: {cor_div}15;
                    border: 2px solid {cor_div};
                    border-radius: 15px;
                    padding: 20px;
                    text-align: center;
                '>
                    <h4 style='margin: 0; color: #666;'>Diversificação</h4>
                    <h2 style='margin: 10px 0; color: {cor_div};'>{diversificacao}</h2>
                </div>
                """, unsafe_allow_html=True)
            
            # Recomendações e pontos fortes/fracos (mantém a lógica existente)
            st.markdown("**💡 Recomendações da IA:**")
            recomendacoes = analise_ia.get('recomendacoes', [])
            for rec in recomendacoes:
                st.markdown(f"• {rec}")
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**✅ Pontos Fortes:**")
                pontos_fortes = analise_ia.get('pontos_fortes', [])
                for pf in pontos_fortes:
                    st.markdown(f"• {pf}")
            
            with col2:
                st.markdown("**⚠️ Pontos de Atenção:**")
                pontos_atencao = analise_ia.get('pontos_atencao', [])
                for pa in pontos_atencao:
                    st.markdown(f"• {pa}")
        else:
            st.info("Não foi possível gerar análise inteligente no momento.")
    else:
        st.info("Adicione ativos à sua carteira para ver a análise inteligente.")

    # Footer removido para evitar duplicação

# Função para adicionar alertas visuais (novo)
def exibir_alertas_dashboard(dados_carteira):
    """Exibe alertas visuais no dashboard"""
    alertas = []
    
    # Verifica se precisa rebalancear
    posicao_atual_df = dados_carteira.get('posicao_atual_df')
    if not posicao_atual_df.empty:
        # Lógica para detectar necessidade de rebalanceamento
        concentracao_max = 0
        if dados_carteira.get('valor_atual_total', 0) > 0:
            posicao_atual_df['% Atual'] = (posicao_atual_df['Valor Atual'] / dados_carteira['valor_atual_total']) * 100
            concentracao_max = posicao_atual_df['% Atual'].max()
        
        if concentracao_max > 40:
            alertas.append({
                "tipo": "warning",
                "icone": "⚖️",
                "titulo": "Rebalanceamento Necessário",
                "texto": f"Um ativo representa {concentracao_max:.1f}% da carteira"
            })
    
    # Verifica performance
    custo_total = dados_carteira.get('total_investido', 0)
    valor_atual = dados_carteira.get('valor_atual_total', 0)
    if custo_total > 0:
        rentabilidade = ((valor_atual - custo_total) / custo_total) * 100
        if rentabilidade < -10:
            alertas.append({
                "tipo": "error",
                "icone": "📉",
                "titulo": "Performance Baixa",
                "texto": f"Carteira com {rentabilidade:.1f}% de rentabilidade"
            })
    
    # Exibe os alertas
    if alertas:
        st.markdown("### 🚨 Alertas")
        for alerta in alertas:
            cores = {
                "success": "#28a745",
                "info": "#17a2b8", 
                "warning": "#ffc107",
                "error": "#dc3545"
            }
            cor = cores.get(alerta["tipo"], "#17a2b8")
            
            st.markdown(f"""
            <div style='
                background: {cor}15;
                border: 1px solid {cor}50;
                border-left: 5px solid {cor};
                padding: 15px;
                margin: 10px 0;
                border-radius: 0 10px 10px 0;
            '>
                <div style='display: flex; align-items: center; gap: 10px;'>
                    <span style='font-size: 1.5rem;'>{alerta["icone"]}</span>
                    <div>
                        <strong style='color: {cor};'>{alerta["titulo"]}</strong>
                        <br><small>{alerta["texto"]}</small>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)