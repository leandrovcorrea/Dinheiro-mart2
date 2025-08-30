"""
Módulo de Backtesting Avançado para o Dinheiro Smart
"""
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from app import formatar_real
from brapi_client import download_brapi_data, brapi_client

def calcular_sma(precos, periodo):
    """Calcula média móvel simples"""
    return precos.rolling(window=periodo).mean()

def calcular_ema(precos, periodo):
    """Calcula média móvel exponencial"""
    return precos.ewm(span=periodo).mean()

def calcular_macd(precos, curta=12, longa=26, sinal=9):
    """Calcula MACD (Moving Average Convergence Divergence)"""
    ema_curta = precos.ewm(span=curta, adjust=False).mean()
    ema_longa = precos.ewm(span=longa, adjust=False).mean()
    macd = ema_curta - ema_longa
    linha_sinal = macd.ewm(span=sinal, adjust=False).mean()
    return macd, linha_sinal

def calcular_rsi(precos, periodo=14):
    """Calcula RSI"""
    delta = precos.diff()
    ganho = (delta.where(delta > 0, 0)).rolling(window=periodo).mean()
    perda = (-delta.where(delta < 0, 0)).rolling(window=periodo).mean()
    rs = ganho / perda
    return 100 - (100 / (1 + rs))

def estrategia_media_movel(dados, sma_curta=20, sma_longa=50):
    """Estratégia de cruzamento de médias móveis"""
    dados = dados.copy()
    
    # Verifica se a coluna Close existe
    if 'Close' not in dados.columns:
        return dados
    
    dados['SMA_Curta'] = calcular_sma(dados['Close'], sma_curta)
    dados['SMA_Longa'] = calcular_sma(dados['Close'], sma_longa)
    
    # Remove NaN values
    dados = dados.dropna(subset=['SMA_Curta', 'SMA_Longa'])
    
    if len(dados) == 0:
        return dados
    
    # Sinais de compra e venda
    dados['Sinal'] = np.where(
        dados['SMA_Curta'] > dados['SMA_Longa'], 1, 0
    )
    dados['Posicao'] = dados['Sinal'].diff()
    
    return dados

def estrategia_rsi(dados, periodo_rsi=14, limite_compra=30, limite_venda=70):
    """Estratégia baseada em RSI"""
    dados = dados.copy()
    
    # Verifica se a coluna Close existe
    if 'Close' not in dados.columns:
        return dados
    
    dados['RSI'] = calcular_rsi(dados['Close'], periodo_rsi)
    
    # Remove NaN values
    dados = dados.dropna(subset=['RSI'])
    
    if len(dados) == 0:
        return dados
    
    # Inicializa sinais
    dados['Sinal'] = 0
    
    # Lógica de sinais melhorada
    for i in range(1, len(dados)):
        if dados['RSI'].iloc[i] < limite_compra and dados['Sinal'].iloc[i-1] <= 0:
            dados.iloc[i, dados.columns.get_loc('Sinal')] = 1
        elif dados['RSI'].iloc[i] > limite_venda and dados['Sinal'].iloc[i-1] >= 0:
            dados.iloc[i, dados.columns.get_loc('Sinal')] = 0
        else:
            dados.iloc[i, dados.columns.get_loc('Sinal')] = dados['Sinal'].iloc[i-1]
    
    dados['Posicao'] = dados['Sinal'].diff()
    
    return dados

def estrategia_bollinger(dados, periodo=20, desvios=2):
    """Estratégia de Bandas de Bollinger"""
    dados = dados.copy()
    
    # Verifica se a coluna Close existe
    if 'Close' not in dados.columns:
        return dados
    
    dados['SMA'] = calcular_sma(dados['Close'], periodo)
    dados['STD'] = dados['Close'].rolling(window=periodo).std()
    dados['Banda_Superior'] = dados['SMA'] + (dados['STD'] * desvios)
    dados['Banda_Inferior'] = dados['SMA'] - (dados['STD'] * desvios)
    
    # Remove NaN values
    dados = dados.dropna(subset=['SMA', 'STD', 'Banda_Superior', 'Banda_Inferior'])
    
    if len(dados) == 0:
        return dados
    
    # Inicializa sinais
    dados['Sinal'] = 0
    
    # Lógica de sinais melhorada
    for i in range(1, len(dados)):
        if dados['Close'].iloc[i] < dados['Banda_Inferior'].iloc[i] and dados['Sinal'].iloc[i-1] <= 0:
            dados.iloc[i, dados.columns.get_loc('Sinal')] = 1
        elif dados['Close'].iloc[i] > dados['Banda_Superior'].iloc[i] and dados['Sinal'].iloc[i-1] >= 0:
            dados.iloc[i, dados.columns.get_loc('Sinal')] = 0
        else:
            dados.iloc[i, dados.columns.get_loc('Sinal')] = dados['Sinal'].iloc[i-1]
    
    dados['Posicao'] = dados['Sinal'].diff()
    
    return dados
    
def estrategia_macd(dados, curta=12, longa=26, sinal=9):
    """Estratégia de cruzamento de MACD"""
    dados = dados.copy()
    if 'Close' not in dados.columns:
        return dados
    
    dados['MACD'], dados['Linha_Sinal'] = calcular_macd(dados['Close'], curta, longa, sinal)
    dados = dados.dropna(subset=['MACD', 'Linha_Sinal'])
    
    if len(dados) == 0:
        return dados
        
    dados['Sinal'] = np.where(dados['MACD'] > dados['Linha_Sinal'], 1, 0)
    dados['Posicao'] = dados['Sinal'].diff()
    
    return dados

def estrategia_ml(dados, buy_threshold=0.7, sell_threshold=0.3, train_period_years=2):
    """Estratégia baseada em previsões de Machine Learning."""
    from ml_predictor import StockMLPredictor
    dados = dados.copy()
    
    if 'Close' not in dados.columns or len(dados) < 252 * (train_period_years + 0.5):
        st.warning("Dados insuficientes para a estratégia de IA (mínimo 2.5 anos).")
        return pd.DataFrame()

    # Divide os dados em treino e teste para evitar lookahead bias
    train_end_date = dados.index[0] + pd.DateOffset(years=train_period_years)
    df_train = dados[dados.index <= train_end_date]
    df_backtest = dados[dados.index > train_end_date].copy()

    if df_train.empty or df_backtest.empty:
        st.warning("Não foi possível dividir os dados para treino e teste.")
        return pd.DataFrame()

    # Função interna para treinar o modelo com um DataFrame
    @st.cache_data(ttl=3600)
    def _train_on_df(predictor, df_train_data):
        df = predictor.prepare_features(df_train_data.copy())
        df['Target'] = df['Close'].shift(-5).pct_change(5)
        df = df.dropna()
        if len(df) < 100: return False, "Dados de treino insuficientes"
        
        X = df[predictor.feature_cols]
        y = df['Target']
        X_scaled = predictor.scaler.fit_transform(X)
        predictor.model.fit(X_scaled, y)
        predictor.is_trained = True
        return True, "Modelo treinado com sucesso."

    predictor = StockMLPredictor()
    success, message = _train_on_df(predictor, df_train)
    if not success:
        st.error(f"Falha ao treinar o modelo de IA: {message}")
        return pd.DataFrame()

    # Gera previsões para o período de backtest
    df_backtest_features = predictor.prepare_features(df_backtest.copy()).dropna()
    if df_backtest_features.empty: return pd.DataFrame()

    X_backtest = df_backtest_features[predictor.feature_cols]
    predictions = predictor.model.predict(predictor.scaler.transform(X_backtest))
    df_backtest_features['Prob_Alta'] = [min(0.8, 0.5 + p * 5) if p > 0.05 else max(0.2, 0.5 + p * 5) if p < -0.05 else 0.5 for p in predictions]

    df_backtest_features['Sinal'] = np.where(df_backtest_features['Prob_Alta'] > buy_threshold, 1, np.where(df_backtest_features['Prob_Alta'] < sell_threshold, 0, np.nan))
    df_backtest_features['Sinal'] = df_backtest_features['Sinal'].ffill()
    df_backtest_features['Posicao'] = df_backtest_features['Sinal'].diff()
    
    return dados.join(df_backtest_features[['Posicao']], how='left').fillna(0).infer_objects(copy=False)

def calcular_metricas_performance(dados, capital_inicial=10000, taxa_corretagem=0.0, slippage_percentual=0.0, stop_loss_pct=0.0, take_profit_pct=0.0):
    """Calcula métricas de performance da estratégia"""
    dados = dados.copy()
    
    if 'Close' not in dados.columns or dados.empty:
        return {
            'retorno_total': 0, 'retorno_anualizado': 0, 'volatilidade': 0,
            'sharpe_ratio': 0, 'sortino_ratio': 0, 'calmar_ratio': 0,
            'max_drawdown': 0, 'num_trades': 0,
            'valor_final': capital_inicial, 'win_rate': 0, 'profit_factor': 0
        }
    
    # Simulação de Trades com custos
    cash = float(capital_inicial)
    shares = 0.0
    last_buy_price = 0
    stop_loss_price = 0
    take_profit_price = 0
    portfolio_values = []
    trades_log = []

    for i in range(len(dados)):
        posicao_sinal = dados['Posicao'].iloc[i]
        preco_fechamento = dados['Close'].iloc[i]
        tipo_venda_forçada = None

        # Lógica de Stop-Loss e Take-Profit
        if shares > 0: # Se estiver em uma posição
            if stop_loss_pct > 0 and preco_fechamento <= stop_loss_price:
                posicao_sinal = -1 # Força venda por Stop Loss
                tipo_venda_forçada = 'Venda (Stop Loss)'
            elif take_profit_pct > 0 and preco_fechamento >= take_profit_price:
                posicao_sinal = -1 # Força venda por Take Profit
                tipo_venda_forçada = 'Venda (Take Profit)'
        
        if posicao_sinal == 1 and cash > 0: # Compra
            buy_price = preco_fechamento * (1 + slippage_percentual / 100)
            cash_disponivel = cash - taxa_corretagem
            if cash_disponivel > 0:
                shares_compradas = cash_disponivel / buy_price
                shares += shares_compradas
                cash -= shares_compradas * buy_price
                last_buy_price = buy_price
                trades_log.append({'Data': dados.index[i], 'Tipo': 'Compra', 'Preço': buy_price, 'Ações': shares_compradas, 'Resultado': 0})

                # Define os alvos de stop e take profit
                if stop_loss_pct > 0:
                    stop_loss_price = buy_price * (1 - stop_loss_pct / 100)
                if take_profit_pct > 0:
                    take_profit_price = buy_price * (1 + take_profit_pct / 100)

        elif posicao_sinal == -1 and shares > 0: # Venda
            sell_price = preco_fechamento * (1 - slippage_percentual / 100)
            valor_venda = (shares * sell_price) - taxa_corretagem
            pnl = (sell_price - last_buy_price) * shares
            cash += valor_venda
            
            tipo_venda_final = tipo_venda_forçada if tipo_venda_forçada else 'Venda (Sinal)'
            trades_log.append({'Data': dados.index[i], 'Tipo': tipo_venda_final, 'Preço': sell_price, 'Ações': shares, 'Resultado': pnl})
            shares = 0
            stop_loss_price = 0 # Reseta os alvos
            take_profit_price = 0
        
        current_value = cash + shares * preco_fechamento
        portfolio_values.append(current_value)

    dados['Valor_Portfolio'] = portfolio_values
    
    # Métricas de Performance
    dados['Retorno_Diario'] = dados['Close'].pct_change()
    dados['Retorno_Estrategia'] = dados['Valor_Portfolio'].pct_change().fillna(0)
    
    retorno_total = (dados['Valor_Portfolio'].iloc[-1] / capital_inicial) - 1
    retorno_anualizado = (1 + retorno_total) ** (252 / len(dados)) - 1 if len(dados) > 0 else 0
    volatilidade = dados['Retorno_Estrategia'].std() * np.sqrt(252)
    sharpe_ratio = retorno_anualizado / volatilidade if volatilidade != 0 else 0
    
    peak = dados['Valor_Portfolio'].expanding().max()
    drawdown = (dados['Valor_Portfolio'] - peak) / peak
    max_drawdown = drawdown.min()

    # Sortino e Calmar Ratios
    retornos_negativos = dados['Retorno_Estrategia'][dados['Retorno_Estrategia'] < 0]
    downside_deviation = retornos_negativos.std() * np.sqrt(252)
    sortino_ratio = retorno_anualizado / downside_deviation if downside_deviation != 0 else 0
    calmar_ratio = retorno_anualizado / abs(max_drawdown) if max_drawdown != 0 else 0


    # Novas métricas
    pnl_list = [trade['Resultado'] for trade in trades_log if trade['Tipo'] == 'Venda']
    win_rate = sum(1 for pnl in pnl_list if pnl > 0) / len(pnl_list) if pnl_list else 0
    gross_profit = sum(pnl for pnl in pnl_list if pnl > 0)
    gross_loss = abs(sum(pnl for pnl in pnl_list if pnl < 0))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    
    return {
        'retorno_total': float(retorno_total),
        'retorno_anualizado': float(retorno_anualizado),
        'volatilidade': float(volatilidade),
        'sharpe_ratio': float(sharpe_ratio),
        'sortino_ratio': float(sortino_ratio),
        'calmar_ratio': float(calmar_ratio),
        'max_drawdown': float(max_drawdown),
        'num_trades': len([t for t in trades_log if t['Tipo'] == 'Compra']),
        'valor_final': float(dados['Valor_Portfolio'].iloc[-1]),
        'win_rate': float(win_rate),
        'profit_factor': float(profit_factor),
        'trades_log': trades_log
    }

def plotar_backtest(dados, ticker, estrategia_nome):
    """Plota os resultados do backtest"""
    fig = go.Figure()
    
    # Preço do ativo
    fig.add_trace(go.Scatter(
        x=dados.index,
        y=dados['Close'],
        mode='lines',
        name='Preço',
        line=dict(color='blue')
    ))
    
    # Sinais de compra
    compras = dados[dados['Posicao'] == 1]
    if not compras.empty:
        fig.add_trace(go.Scatter(
            x=compras.index,
            y=compras['Close'],
            mode='markers',
            name='Compra',
            marker=dict(color='green', size=10, symbol='triangle-up')
        ))
    
    # Sinais de venda
    vendas = dados[dados['Posicao'] == -1]
    if not vendas.empty:
        fig.add_trace(go.Scatter(
            x=vendas.index,
            y=vendas['Close'],
            mode='markers',
            name='Venda',
            marker=dict(color='red', size=10, symbol='triangle-down')
        ))
    
    # Médias móveis (se aplicável)
    if 'SMA_Curta' in dados.columns:
        fig.add_trace(go.Scatter(
            x=dados.index,
            y=dados['SMA_Curta'],
            mode='lines',
            name='SMA Curta',
            line=dict(color='orange', dash='dash')
        ))
        fig.add_trace(go.Scatter(
            x=dados.index,
            y=dados['SMA_Longa'],
            mode='lines',
            name='SMA Longa',
            line=dict(color='purple', dash='dash')
        ))
    
    # Bandas de Bollinger (se aplicável)
    if 'Banda_Superior' in dados.columns:
        fig.add_trace(go.Scatter(
            x=dados.index,
            y=dados['Banda_Superior'],
            mode='lines',
            name='Banda Superior',
            line=dict(color='gray', dash='dot')
        ))
        fig.add_trace(go.Scatter(
            x=dados.index,
            y=dados['Banda_Inferior'],
            mode='lines',
            name='Banda Inferior',
            line=dict(color='gray', dash='dot')
        ))
    
    fig.update_layout(
        title=f'Backtest - {estrategia_nome} - {ticker}',
        xaxis_title='Data',
        yaxis_title='Preço (R$)',
        height=600
    )
    
    return fig

def plotar_performance(dados, capital_inicial):
    """Plota a evolução do portfólio"""
    fig = go.Figure()
    
    # Verifica se as colunas necessárias existem
    if 'Valor_Portfolio' not in dados.columns:
        # Recalcula se necessário
        if 'Retorno_Acumulado' in dados.columns:
            dados['Valor_Portfolio'] = capital_inicial * dados['Retorno_Acumulado']
        else:
            # Fallback: usa apenas Buy & Hold
            buy_hold = capital_inicial * (dados['Close'] / dados['Close'].iloc[0])
            fig.add_trace(go.Scatter(
                x=dados.index,
                y=buy_hold,
                mode='lines',
                name='Buy & Hold',
                line=dict(color='blue')
            ))
            fig.update_layout(
                title='Performance: Buy & Hold (Estratégia não disponível)',
                xaxis_title='Data',
                yaxis_title='Valor do Portfólio (R$)',
                height=400
            )
            return fig
    
    # Performance da estratégia
    fig.add_trace(go.Scatter(
        x=dados.index,
        y=dados['Valor_Portfolio'],
        mode='lines',
        name='Estratégia',
        line=dict(color='green')
    ))
    
    # Buy and Hold
    buy_hold = capital_inicial * (dados['Close'] / dados['Close'].iloc[0])
    fig.add_trace(go.Scatter(
        x=dados.index,
        y=buy_hold,
        mode='lines',
        name='Buy & Hold',
        line=dict(color='blue', dash='dash')
    ))
    
    fig.update_layout(
        title='Performance: Estratégia vs Buy & Hold',
        xaxis_title='Data',
        yaxis_title='Valor do Portfólio (R$)',
        height=400
    )
    
    return fig

def plotar_drawdown(dados):
    """Plota o drawdown do portfólio ao longo do tempo."""
    if 'Valor_Portfolio' not in dados.columns:
        return None
    
    peak = dados['Valor_Portfolio'].expanding(min_periods=1).max()
    drawdown = (dados['Valor_Portfolio'] - peak) / peak
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=drawdown.index, y=drawdown, fill='tozeroy', mode='lines', name='Drawdown', line=dict(color='#EF5350')))
    fig.update_layout(
        title='Drawdown do Portfólio',
        yaxis_title='Drawdown',
        yaxis_tickformat='.1%',
        height=300,
        template="plotly_white"
    )
    return fig

def plotar_heatmap_retornos(dados):
    """Plota um heatmap de retornos mensais da estratégia."""
    if 'Retorno_Estrategia' not in dados.columns or dados['Retorno_Estrategia'].empty:
        return None

    retornos = dados['Retorno_Estrategia']
    retornos_mensais = retornos.resample('M').apply(lambda x: (1 + x).prod() - 1)
    
    df_heatmap = pd.DataFrame(retornos_mensais)
    df_heatmap['Ano'] = df_heatmap.index.year
    df_heatmap['Mês'] = df_heatmap.index.month
    
    pivot_table = df_heatmap.pivot_table(index='Ano', columns='Mês', values='Retorno_Estrategia')
    
    # Mapeia números dos meses para nomes em português
    meses_pt = {1: 'Jan', 2: 'Fev', 3: 'Mar', 4: 'Abr', 5: 'Mai', 6: 'Jun', 7: 'Jul', 8: 'Ago', 9: 'Set', 10: 'Out', 11: 'Nov', 12: 'Dez'}
    pivot_table.columns = pivot_table.columns.map(meses_pt)
    
    fig = px.imshow(pivot_table, 
                    text_auto=".2%", 
                    color_continuous_scale='RdYlGn', 
                    title='Retornos Mensais da Estratégia (%)',
                    aspect="auto")
    fig.update_layout(height=400, yaxis_title="Ano", xaxis_title="Mês")
    return fig

def exibir_resumo_performance(metricas):
    """Exibe um resumo visual das métricas de performance."""
    if not metricas or metricas.get('retorno_total') is None:
        st.warning("Não foi possível calcular as métricas de performance.")
        return

    st.markdown("---")
    
    # Resumo principal
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("💰 Valor Final", formatar_real(metricas['valor_final']), f"{metricas['retorno_total']:.2%}")
    with col2:
        st.metric("📈 Retorno Anualizado", f"{metricas['retorno_anualizado']:.2%}")
    with col3:
        st.metric("📉 Max Drawdown", f"{metricas['max_drawdown']:.2%}")

    # Métricas de Risco e Trade
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("⚖️ Sharpe Ratio", f"{metricas['sharpe_ratio']:.2f}", help="Relação risco-retorno (>1 é bom)")
    with col2:
        st.metric("🎯 Sortino Ratio", f"{metricas.get('sortino_ratio', 0):.2f}", help="Sharpe Ratio focado em risco de queda")
    with col3:
        st.metric("📈 Calmar Ratio", f"{metricas.get('calmar_ratio', 0):.2f}", help="Retorno ajustado pelo drawdown")
    with col4:
        st.metric("📊 Volatilidade Anual", f"{metricas['volatilidade']:.2%}")
    with col5:
        st.metric("✅ Taxa de Acerto", f"{metricas.get('win_rate', 0):.1%}", help="Percentual de trades com lucro")

def pagina_backtesting_avancado():
    """Página principal do backtesting avançado"""
    st.header("🧪 Backtesting Avançado")
    
    # Configurações iniciais
    col1, col2 = st.columns(2)
    
    with col1:
        ticker = st.text_input("Ticker", value="PETR4.SA", help="Ex: PETR4.SA, VALE3.SA")
        capital_inicial = st.number_input("Capital Inicial (R$)", value=10000, min_value=1000)
    
    with col2:
        data_inicio = st.date_input(
            "Data Início", 
            value=datetime.now() - timedelta(days=365),
            format="DD/MM/YYYY"
        )
        data_fim = st.date_input(
            "Data Fim", 
            value=datetime.now(),
            format="DD/MM/YYYY"
        )
    
    # Seleção da estratégia
    st.subheader("📈 Estratégia")
    estrategias = {
        "Cruzamento de Médias Móveis": estrategia_media_movel,
        "RSI (Índice de Força Relativa)": estrategia_rsi,
        "Bandas de Bollinger": estrategia_bollinger,
        "MACD Crossover": estrategia_macd,
        "Estratégia com IA (ML)": estrategia_ml
    }
    estrategia_selecionada = st.selectbox("Escolha a estratégia:", list(estrategias.keys()))
    
    # Parâmetros específicos da estratégia
    if estrategia_selecionada == "Cruzamento de Médias Móveis":
        col1, col2 = st.columns(2)
        with col1:
            sma_curta = st.number_input("Período SMA Curta", value=20, min_value=5, max_value=50)
        with col2:
            sma_longa = st.number_input("Período SMA Longa", value=50, min_value=20, max_value=200)
    
    elif estrategia_selecionada == "RSI (Índice de Força Relativa)":
        col1, col2, col3 = st.columns(3)
        with col1:
            periodo_rsi = st.number_input("Período RSI", value=14, min_value=5, max_value=30)
        with col2:
            limite_compra = st.number_input("Limite Compra", value=30, min_value=10, max_value=40)
        with col3:
            limite_venda = st.number_input("Limite Venda", value=70, min_value=60, max_value=90)
    
    elif estrategia_selecionada == "Bandas de Bollinger":
        col1, col2 = st.columns(2)
        with col1:
            periodo_bb = st.number_input("Período", value=20, min_value=10, max_value=50)
        with col2:
            desvios_bb = st.number_input("Desvios Padrão", value=2.0, min_value=1.0, max_value=3.0, step=0.1)
    
    elif estrategia_selecionada == "MACD Crossover":
        col1, col2, col3 = st.columns(3)
        with col1:
            macd_curta = st.number_input("EMA Curta", value=12, min_value=5)
        with col2:
            macd_longa = st.number_input("EMA Longa", value=26, min_value=15)
        with col3:
            macd_sinal = st.number_input("Linha de Sinal", value=9, min_value=5)
    
    elif estrategia_selecionada == "Estratégia com IA (ML)":
        col1, col2 = st.columns(2)
        with col1:
            buy_threshold = st.slider("Confiança Mínima para Compra (%)", 50, 90, 70)
        with col2:
            sell_threshold = st.slider("Confiança Máxima para Venda (%)", 10, 50, 30)
        st.info("Esta estratégia treina um modelo de ML com os 2 primeiros anos dos dados e testa no período restante.")

    # Configurações adicionais
    st.subheader("⚙️ Configurações de Simulação e Custo")
    col1, col2, col3 = st.columns(3)
    with col1:
        taxa_corretagem = st.number_input("Corretagem por Trade (R$)", value=0.0, min_value=0.0, step=0.50, format="%.2f")
    with col2:
        stop_loss_pct = st.number_input("Stop Loss (%)", value=0.0, min_value=0.0, max_value=50.0, step=1.0, format="%.1f", help="Vender se o preço cair X% após a compra. 0 para desativar.")
    with col3:
        take_profit_pct = st.number_input("Take Profit (%)", value=0.0, min_value=0.0, max_value=100.0, step=1.0, format="%.1f", help="Vender se o preço subir X% após a compra. 0 para desativar.")

    col1, col2 = st.columns([1, 2])
    with col1:
        debug_mode = st.checkbox("Modo Debug (mostrar informações detalhadas)")
    with col2:
        st.info("💡 Use Brapi para ações brasileiras (mais rápido e confiável).")
    
    # Botão para executar backtest
    if st.button("🚀 Executar Backtest", type="primary"):
        # Validação básica do ticker
        if not ticker or len(ticker.strip()) < 3:
            st.error("⚠️ Por favor, insira um ticker válido (mínimo 3 caracteres)")
            return
        # Validação das datas
        if data_inicio >= data_fim:
            st.error("⚠️ A data de início deve ser anterior à data de fim")
            return
        # Validação de data futura
        if data_fim > datetime.now().date():
            st.error("⚠️ A data de fim não pode ser no futuro.")
            return
        # Verifica se o período não é muito curto
        dias_periodo = (data_fim - data_inicio).days
        if dias_periodo < 30:
            st.warning("⚠️ Período muito curto. Recomenda-se pelo menos 30 dias para um backtest confiável.")
        try:
            with st.spinner("Carregando dados e executando backtest..."):
                # Baixa dados
                ticker_brapi = ticker.replace('.SA', '')
                dados = download_brapi_data(ticker_brapi, data_inicio, data_fim)
                fonte_nome = "Brapi"
                
                if dados.empty:
                    st.error(f"Não foi possível carregar dados para o ticker informado usando a Brapi.")
                    st.info("💡 **Dicas:**")
                    st.info("• Para Brapi: Use apenas o código (ex: PETR4, VALE3, ITUB4)")
                    st.info("• Verifique se o ticker existe e tem histórico no período selecionado")
                    return
                
                # Corrige estrutura do DataFrame se necessário
                if isinstance(dados.columns, pd.MultiIndex):
                    # Remove o nível superior do MultiIndex
                    dados.columns = dados.columns.droplevel(1)
                
                # Garante que as colunas necessárias existem
                required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
                missing_columns = [col for col in required_columns if col not in dados.columns]
                
                if missing_columns:
                    st.error(f"Colunas necessárias não encontradas: {missing_columns}")
                    if debug_mode:
                        st.write(f"Colunas disponíveis: {list(dados.columns)}")
                    return
                
                # Debug: mostra informações dos dados
                if debug_mode:
                    st.write(f"📊 Fonte: {fonte_nome}")
                    # Formatar datas no padrão brasileiro
                    data_inicio_br = pd.to_datetime(dados.index[0]).strftime('%d/%m/%Y')
                    data_fim_br = pd.to_datetime(dados.index[-1]).strftime('%d/%m/%Y')
                    st.write(f"Dados carregados: {len(dados)} registros de {data_inicio_br} a {data_fim_br}")
                    st.write(f"Colunas: {list(dados.columns)}")
                    
                # Verifica se há dados suficientes
                if len(dados) < 50:
                    st.warning(f"Poucos dados disponíveis ({len(dados)} registros). Recomenda-se pelo menos 50 dias para um backtest confiável.")
                
                # Aplica estratégia
                if estrategia_selecionada == "Cruzamento de Médias Móveis":
                    dados = estrategia_media_movel(dados, sma_curta, sma_longa)
                    estrategia_nome = f"SMA {sma_curta}/{sma_longa}"
                
                elif estrategia_selecionada == "RSI (Índice de Força Relativa)":
                    dados = estrategia_rsi(dados, periodo_rsi, limite_compra, limite_venda)
                    estrategia_nome = f"RSI {periodo_rsi} ({limite_compra}/{limite_venda})"
                
                elif estrategia_selecionada == "Bandas de Bollinger":
                    dados = estrategia_bollinger(dados, periodo_bb, desvios_bb)
                    estrategia_nome = f"Bollinger {periodo_bb} ({desvios_bb}σ)"
                elif estrategia_selecionada == "MACD Crossover":
                    dados = estrategia_macd(dados, macd_curta, macd_longa, macd_sinal)
                    estrategia_nome = f"MACD ({macd_curta},{macd_longa},{macd_sinal})"
                elif estrategia_selecionada == "Estratégia com IA (ML)":
                    dados = estrategia_ml(dados, buy_threshold / 100.0, sell_threshold / 100.0)
                    estrategia_nome = f"IA ({buy_threshold}%/{sell_threshold}%)"

                # Calcula métricas (isso também adiciona as colunas necessárias ao DataFrame original)
                metricas = calcular_metricas_performance(dados, capital_inicial, taxa_corretagem, stop_loss_pct=stop_loss_pct, take_profit_pct=take_profit_pct)
                
                # Verifica se as métricas foram calculadas corretamente
                if debug_mode:
                    st.write("Métricas calculadas:", metricas)
                    st.write(f"Colunas após cálculo de métricas: {list(dados.columns)}")
                
                # Debug: mostra informações da estratégia
                if debug_mode:
                    if 'Sinal' in dados.columns:
                        dias_comprado = dados['Sinal'].sum()
                        st.write(f"Sinais gerados: {dias_comprado} dias em posição comprada de {len(dados)} total")
                        st.write(f"Percentual em posição: {(dias_comprado/len(dados)*100):.1f}%")
                    st.write(f"Trades executados: {int(metricas['num_trades'])}")
                    
                    # Mostra algumas estatísticas dos dados
                    with st.expander("🔍 Debug - Dados da Estratégia"):
                        st.write("Primeiras 5 linhas dos dados processados:")
                        st.dataframe(dados.head())
                        st.write("Colunas disponíveis:", list(dados.columns))
                        if 'Retorno_Estrategia' in dados.columns:
                            st.write(f"Retorno médio diário: {dados['Retorno_Estrategia'].mean():.4f}")
                            st.write(f"Retorno total calculado: {(dados['Retorno_Acumulado'].iloc[-1] - 1):.4f}")
                
                # Exibe resultados
                st.success("✅ Backtest executado com sucesso!")
                
                # Abas para organizar os resultados
                tab1, tab2, tab3 = st.tabs(["📊 Resumo", "📈 Gráficos de Performance", "📋 Log de Trades"])

                with tab1:
                    exibir_resumo_performance(metricas)
                    st.markdown("---")
                    st.subheader("Performance vs Buy & Hold")
                    fig_performance = plotar_performance(dados, capital_inicial)
                    if fig_performance:
                        st.plotly_chart(fig_performance, use_container_width=True)

                with tab2:
                    st.subheader("Sinais da Estratégia no Gráfico")
                    fig_backtest = plotar_backtest(dados, ticker, estrategia_nome)
                    if fig_backtest:
                        st.plotly_chart(fig_backtest, use_container_width=True)
                    
                    st.subheader("Análise de Risco e Retorno")
                    col_g1, col_g2 = st.columns(2)
                    with col_g1:
                        fig_drawdown = plotar_drawdown(dados)
                        if fig_drawdown:
                            st.plotly_chart(fig_drawdown, use_container_width=True)
                    with col_g2:
                        fig_heatmap = plotar_heatmap_retornos(dados)
                        if fig_heatmap:
                            st.plotly_chart(fig_heatmap, use_container_width=True)

                with tab3:
                    st.subheader("Histórico de Trades Executados")
                    trades_log = metricas.get('trades_log', [])
                    if trades_log:
                        df_trades = pd.DataFrame(trades_log)
                        df_trades['Data'] = pd.to_datetime(df_trades['Data']).dt.strftime('%d/%m/%Y')
                        st.dataframe(df_trades, use_container_width=True, hide_index=True)
                    else:
                        st.info("Nenhum trade foi executado.")
                
        except Exception as e:
            st.error(f"Erro ao executar backtest: {str(e)}")
            if debug_mode:
                import traceback
                st.error(f"Detalhes do erro: {traceback.format_exc()}")
            else:
                st.info("💡 Ative o 'Modo Debug' para ver detalhes técnicos do erro.")
    
    # Informações adicionais
    st.markdown("---")
    st.info("""
    💡 **Dicas:**
    - **Sharpe Ratio > 1**: Estratégia com boa relação risco-retorno
    - **Max Drawdown**: Menor é melhor (indica menor risco)
    - **Número de Trades**: Muitos trades podem gerar custos altos
    - Compare sempre com Buy & Hold para avaliar se a estratégia agrega valor
    """)
    
    st.warning("""
    ⚠️ **Aviso:** Resultados passados não garantem resultados futuros. 
    Este é um sistema para fins educacionais e não constitui recomendação de investimento.
    """)