import streamlit as st

def pagina_ajuda():
    """Renderiza a página de ajuda com mini curso sobre investimentos."""
    st.header("🎓 Mini Curso de Investimentos")
    
    # Seletor de tópicos
    topicos = [
        "📚 Introdução aos Investimentos",
        "📊 Análise Fundamentalista", 
        "📈 Análise Técnica",
        "💼 Montando sua Carteira",
        "💰 Dividendos e Renda Passiva",
        "🎯 Estratégias de Investimento",
        "⚠️ Gestão de Risco",
        "🛠️ Como usar o Dinheiro Smart"
    ]
    
    topico_selecionado = st.selectbox("Escolha um tópico para aprender:", topicos)
    
    st.markdown("---")
    
    if topico_selecionado == "📚 Introdução aos Investimentos":
        st.subheader("📚 Introdução aos Investimentos")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### O que são Investimentos?
            
            Investir é aplicar seu dinheiro em ativos que podem gerar retorno ao longo do tempo. 
            É diferente de guardar dinheiro na poupança - você está colocando seu capital para "trabalhar".
            
            ### Principais Tipos de Investimentos:
            
            **🏦 Renda Fixa:**
            - Tesouro Direto
            - CDB, LCI, LCA
            - Debêntures
            
            **📈 Renda Variável:**
            - Ações
            - Fundos Imobiliários (FIIs)
            - ETFs
            - Criptomoedas
            """)
        
        with col2:
            st.markdown("""
            ### Por que Investir?
            
            **💰 Vencer a Inflação:**
            A poupança rende menos que a inflação, fazendo você perder poder de compra.
            
            **🎯 Objetivos Financeiros:**
            - Aposentadoria
            - Casa própria
            - Viagens
            - Educação dos filhos
            
            **⏰ Juros Compostos:**
            "O milagre dos juros compostos" - Einstein
            
            Exemplo: R$ 1.000 investidos a 10% ao ano:
            - Ano 1: R$ 1.100
            - Ano 5: R$ 1.610
            - Ano 10: R$ 2.594
            - Ano 20: R$ 6.727
            """)
        
        st.info("💡 **Dica:** Comece investindo pequenas quantias regularmente. O importante é criar o hábito!")
    
    elif topico_selecionado == "📊 Análise Fundamentalista":
        st.subheader("📊 Análise Fundamentalista")
        
        st.markdown("""
        A análise fundamentalista estuda a **saúde financeira** de uma empresa para determinar 
        se suas ações estão baratas ou caras.
        """)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### Principais Indicadores:
            
            **P/L (Preço/Lucro):**
            - Quanto você paga por cada R$ 1 de lucro
            - Menor = mais barato
            - Ideal: 8-15x
            
            **P/VP (Preço/Valor Patrimonial):**
            - Compara preço com patrimônio da empresa
            - Menor = mais barato
            - Ideal: abaixo de 2x
            
            **ROE (Return on Equity):**
            - Rentabilidade sobre o patrimônio
            - Maior = melhor
            - Ideal: acima de 15%
            """)
        
        with col2:
            st.markdown("""
            ### Dividend Yield (DY):
            - Percentual de dividendos pagos
            - Maior = mais renda passiva
            - Ideal: 4-8% para ações, 6-10% para FIIs
            
            ### Dívida/Patrimônio:
            - Nível de endividamento
            - Menor = mais seguro
            - Ideal: abaixo de 50%
            
            ### Margem Líquida:
            - Eficiência em gerar lucro
            - Maior = melhor
            - Ideal: acima de 10%
            """)
        
        st.success("✅ **O Dinheiro Smart calcula automaticamente todos esses indicadores para você!**")
    
    elif topico_selecionado == "📈 Análise Técnica":
        st.subheader("📈 Análise Técnica")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### O que é Análise Técnica?
            
            Estuda os **gráficos de preços** para identificar padrões e tendências.
            Não se preocupa com os fundamentos da empresa.
            
            ### Conceitos Básicos:
            
            **📊 Tendências:**
            - Alta: preços subindo
            - Baixa: preços descendo
            - Lateral: preços estáveis
            
            **📈 Médias Móveis:**
            - Suavizam oscilações do preço
            - MM20, MM50, MM200
            - Cruzamentos geram sinais
            """)
        
        with col2:
            st.markdown("""
            ### Indicadores Populares:
            
            **RSI (Força Relativa):**
            - Mede se ativo está sobrecomprado/sobrevendido
            - 0-100: acima de 70 = caro, abaixo de 30 = barato
            
            **MACD:**
            - Convergência/divergência de médias
            - Identifica mudanças de tendência
            
            **Bandas de Bollinger:**
            - Envelope em torno da média
            - Mostra volatilidade
            """)
        
        st.info("💡 **Dica:** A análise técnica é útil para timing de entrada/saída, mas combine com fundamentalista!")
    
    elif topico_selecionado == "💼 Montando sua Carteira":
        st.subheader("💼 Montando sua Carteira de Investimentos")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### Diversificação é Fundamental
            
            **Por Classe de Ativo:**
            - 60-80% Renda Variável
            - 20-40% Renda Fixa
            
            **Por Setor:**
            - Bancos: 15-25%
            - Consumo: 10-20%
            - Energia: 10-15%
            - Tecnologia: 5-15%
            - Outros: 30-40%
            
            **Por Tamanho:**
            - Large Caps: 60-70%
            - Mid Caps: 20-30%
            - Small Caps: 5-15%
            """)
        
        with col2:
            st.markdown("""
            ### Estratégia por Perfil:
            
            **🛡️ Conservador:**
            - 70% Renda Fixa
            - 30% Ações/FIIs
            - Foco em dividendos
            
            **⚖️ Moderado:**
            - 50% Renda Fixa
            - 50% Renda Variável
            - Mix de crescimento e dividendos
            
            **🚀 Arrojado:**
            - 20% Renda Fixa
            - 80% Renda Variável
            - Foco em crescimento
            """)
        
        st.success("✅ **Use a função 'Alocação Ideal' do Dinheiro Smart para otimizar sua carteira!**")
    
    elif topico_selecionado == "💰 Dividendos e Renda Passiva":
        st.subheader("💰 Dividendos e Renda Passiva")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### O que são Dividendos?
            
            Parte do lucro das empresas distribuída aos acionistas.
            É uma forma de **renda passiva** - dinheiro que entra sem você trabalhar.
            
            ### Tipos de Proventos:
            
            **💰 Dividendos:**
            - Dinheiro na conta
            - Isentos de IR para pessoa física
            
            **📈 Juros sobre Capital Próprio (JCP):**
            - Similar aos dividendos
            - IR de 15% na fonte
            
            **🎁 Bonificações:**
            - Ações gratuitas
            - Splits e desdobramentos
            """)
        
        with col2:
            st.markdown("""
            ### Como Construir Renda Passiva:
            
            **1. Escolha Boas Pagadoras:**
            - Histórico consistente (5+ anos)
            - DY entre 4-8% (ações) ou 6-10% (FIIs)
            - Payout ratio saudável (40-70%)
            
            **2. Reinvista os Dividendos:**
            - Compre mais ações com os dividendos
            - Acelera o crescimento da renda
            
            **3. Seja Paciente:**
            - Dividendos crescem com o tempo
            - Foque no longo prazo (10+ anos)
            
            **Exemplo:** R$ 100.000 a 6% DY = R$ 500/mês
            """)
        
        st.info("💡 **O Dinheiro Smart calcula automaticamente todos os dividendos que você recebeu!**")
    
    elif topico_selecionado == "🎯 Estratégias de Investimento":
        st.subheader("🎯 Estratégias de Investimento")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### Buy and Hold
            
            **Como funciona:**
            - Compre ações de qualidade
            - Mantenha por anos/décadas
            - Ignore oscilações do mercado
            
            **Vantagens:**
            - Simples de executar
            - Menores custos
            - Aproveita juros compostos
            
            ### Dollar Cost Averaging (DCA)
            
            **Como funciona:**
            - Invista valor fixo mensalmente
            - Independente do preço
            - Reduz impacto da volatilidade
            
            **Exemplo:**
            R$ 1.000/mês sempre, comprando:
            - Mais ações quando preço baixo
            - Menos ações quando preço alto
            """)
        
        with col2:
            st.markdown("""
            ### Value Investing
            
            **Como funciona:**
            - Compre ações "baratas"
            - Use análise fundamentalista
            - Tenha margem de segurança
            
            **Critérios:**
            - P/L baixo (8-15x)
            - P/VP baixo (<2x)
            - ROE alto (>15%)
            - Dívida controlada
            
            ### Growth Investing
            
            **Como funciona:**
            - Foque em empresas em crescimento
            - Aceite pagar mais caro
            - Reinvestimento dos lucros
            
            **Critérios:**
            - Crescimento de receita >15% ao ano
            - Margem líquida crescente
            - Mercado em expansão
            """)
        
        st.success("✅ **Use o Backtesting do Dinheiro Smart para testar diferentes estratégias!**")
    
    elif topico_selecionado == "⚠️ Gestão de Risco":
        st.subheader("⚠️ Gestão de Risco")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### Tipos de Risco
            
            **🏢 Risco da Empresa:**
            - Má gestão
            - Perda de mercado
            - Problemas financeiros
            
            **🏭 Risco Setorial:**
            - Mudanças regulatórias
            - Tecnologia disruptiva
            - Ciclos econômicos
            
            **🌍 Risco de Mercado:**
            - Crises econômicas
            - Mudanças políticas
            - Eventos externos
            
            **💱 Risco de Liquidez:**
            - Dificuldade para vender
            - Ações com baixo volume
            """)
        
        with col2:
            st.markdown("""
            ### Como Gerenciar Riscos
            
            **🎯 Diversificação:**
            - Máximo 5-10% por ação
            - Diferentes setores
            - Diferentes países
            
            **📊 Stop Loss:**
            - Venda automática se preço cair X%
            - Limite perdas grandes
            - Disciplina emocional
            
            **💰 Reserva de Emergência:**
            - 6-12 meses de gastos
            - Renda fixa líquida
            - Antes de investir em ações
            
            **📈 Rebalanceamento:**
            - Ajuste a carteira periodicamente
            - Mantenha % desejada por ativo
            - Venda o que subiu, compre o que caiu
            """)
        
        st.warning("⚠️ **Lembre-se:** Risco e retorno andam juntos. Maior retorno = maior risco!")
    
    elif topico_selecionado == "🛠️ Como usar o Dinheiro Smart":
        st.subheader("🛠️ Como usar o Dinheiro Smart")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### 🏠 Dashboard
            - **Resumo da carteira:** Valor total, lucros/prejuízos
            - **Evolução:** Gráfico de performance vs índices
            - **Distribuição:** Como seus investimentos estão alocados
            - **Análise IA:** Score automático da sua carteira
            
            ### 💼 Minha Carteira
            - **Adicionar transações:** Compras e vendas
            - **Importar Excel:** Upload de planilha com transações
            - **Alocação ideal:** IA calcula distribuição ótima
            - **Alertas de preço:** Notificação por email
            
            ### 👁️ Watchlist
            - **Monitorar ações:** Acompanhe sem comprar
            - **Notícias:** Últimas notícias dos ativos
            - **Análise rápida:** Clique para analisar
            """)
        
        with col2:
            st.markdown("""
            ### 📊 Análise de Ativos
            - **Modelos de valuation:** Graham, Bazin, etc.
            - **Indicadores:** P/L, ROE, DY automaticamente
            - **Análise técnica:** Recomendação do TradingView
            - **Gráficos:** Preços e dividendos históricos
            
            ### 🧪 Backtesting
            - **Teste estratégias:** Veja performance histórica
            - **Múltiplas estratégias:** DCA, Value, Growth
            - **Comparação:** vs Buy & Hold
            - **Métricas:** Sharpe, drawdown, volatilidade
            
            ### 💰 Dividendos
            - **Histórico completo:** Todos dividendos recebidos
            - **Por ativo:** Detalhamento individual
            - **Yield da carteira:** Rendimento médio
            - **Preço líquido:** Descontando dividendos
            """)
        
        st.success("✅ **Explore todas as funcionalidades! Cada aba tem ferramentas poderosas para seus investimentos.**")
    
    # Seção de dicas gerais
    st.markdown("---")
    st.subheader("💡 Dicas Importantes")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info("""
        **🎯 Comece Simples**
        - ETFs de índice (BOVA11, IVVB11)
        - Ações de empresas conhecidas
        - Tesouro Direto para renda fixa
        """)
    
    with col2:
        st.warning("""
        **⚠️ Evite Erros Comuns**
        - Não invista dinheiro que precisa
        - Não siga "dicas" de redes sociais
        - Não tente timing do mercado
        """)
    
    with col3:
        st.success("""
        **📚 Continue Aprendendo**
        - Leia livros sobre investimentos
        - Acompanhe relatórios das empresas
        - Use ferramentas como o Dinheiro Smart
        """)
    
    st.markdown("---")
    st.markdown("""
    ### 📖 Livros Recomendados:
    - "O Investidor Inteligente" - Benjamin Graham
    - "Ações Comuns, Lucros Extraordinários" - Philip Fisher  
    - "Faça Fortuna com Ações" - Décio Bazin
    - "O Jeito Peter Lynch de Investir" - Peter Lynch
    """)