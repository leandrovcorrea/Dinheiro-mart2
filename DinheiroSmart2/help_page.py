import streamlit as st
import pandas as pd
import plotly.express as px

def pagina_ajuda():
    """Página de ajuda com mini curso de investimentos."""
    st.header("📚 Central de Ajuda - Mini Curso de Investimentos")
    
    with st.sidebar:
        st.subheader("📖 Módulos do Curso")
        modulo = st.selectbox(
            "Escolha um módulo:",
            [
                "1. Introdução aos Investimentos",
                "2. Análise Fundamentalista", 
                "3. Indicadores Financeiros",
                "4. Diversificação de Carteira",
                "5. Dividendos e Yield",
                "6. Backtesting de Estratégias",
                "7. Gestão de Risco",
                "8. Como Usar o Dinheiro Smart"
            ]
        )
    
    if "1. Introdução" in modulo:
        st.subheader("🎯 Módulo 1: Introdução aos Investimentos")
        st.markdown("""
        ### O que são Investimentos?
        Investir é aplicar seu dinheiro em ativos que podem gerar retorno ao longo do tempo.
        
        ### Principais Tipos:
        **🏦 Renda Fixa:** Tesouro Direto, CDB, LCI/LCA
        **📈 Renda Variável:** Ações, FIIs, ETFs
        **🌍 Internacional:** Ações americanas, REITs
        """)
        st.info("💡 **Dica:** Comece sempre pela educação financeira!")
    
    elif "2. Análise" in modulo:
        st.subheader("🔍 Módulo 2: Análise Fundamentalista")
        st.markdown("""
        ### Métodos de Valuation:
        **📊 Preço Justo de Graham:** (LPA × (8,5 + 2g) × 4,4) / Y
        **🔢 Número de Graham:** √(22,5 × LPA × VPA)
        **💰 Preço-Teto de Bazin:** Dividendo Anual / Yield Desejado
        """)
    
    elif "3. Indicadores" in modulo:
        st.subheader("📊 Módulo 3: Indicadores Financeiros")
        st.markdown("""
        ### Principais Indicadores:
        - **P/L:** < 15 é bom
        - **P/VP:** < 2 é bom  
        - **ROE:** > 15% é bom
        - **Dividend Yield:** > 6% é bom
        - **Dívida/Patrimônio:** < 50% é bom
        """)
    
    elif "4. Diversificação" in modulo:
        st.subheader("🎯 Módulo 4: Diversificação")
        st.markdown("""
        ### Regra Prática:
        - Mínimo 5-8 ativos diferentes
        - Máximo 40% em um único ativo
        - Pelo menos 3 setores diferentes
        """)
    
    elif "5. Dividendos" in modulo:
        st.subheader("💰 Módulo 5: Dividendos")
        st.markdown("""
        ### Métricas Importantes:
        **Dividend Yield:** (Dividendo Anual / Preço) × 100
        **Yield on Cost:** (Dividendo Atual / Preço Pago) × 100
        """)
    
    elif "6. Backtesting" in modulo:
        st.subheader("🧪 Módulo 6: Backtesting")
        st.markdown("""
        ### Estratégias Populares:
        **📈 Médias Móveis:** Sinais de compra/venda
        **💰 Buy and Hold:** Manter por anos
        **⚖️ Rebalanceamento:** Ajustar periodicamente
        """)
    
    elif "7. Gestão" in modulo:
        st.subheader("⚠️ Módulo 7: Gestão de Risco")
        st.markdown("""
        ### Estratégias de Proteção:
        1. **Diversificação:** Regra dos 5-5-5
        2. **Stop Loss:** Venda automática
        3. **Reserva:** 6-12 meses de gastos
        4. **Alocação:** % renda fixa = sua idade
        """)
    
    elif "8. Como Usar" in modulo:
        st.subheader("🚀 Módulo 8: Como Usar o Dinheiro Smart")
        st.markdown("""
        ### Guia Rápido:
        **🏠 Dashboard:** Métricas e análise IA
        **💼 Carteira:** Adicionar transações e alertas
        **📈 Análise:** Valuation de ativos
        **👁️ Watchlist:** Monitorar ativos
        """)
        st.success("🎉 Parabéns! Você completou o mini curso!")
    
    st.info("⚠️ **Aviso:** Conteúdo educacional. Não constitui recomendação de investimento.")