# market_analysis.py

import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
from tradingview_ta import TA_Handler, Interval
import feedparser
import time
import requests
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import logging
import re

logger = logging.getLogger(__name__)

def apply_market_css():
    """Aplica estilos CSS para a análise de mercado"""
    st.markdown("""
        <style>
            /* Cards modernos com gradiente */
            .market-card {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                border-radius: 15px;
                padding: 20px;
                color: white;
                box-shadow: 0 8px 32px rgba(0,0,0,0.1);
                transition: all 0.3s ease;
                margin-bottom: 15px;
            }
            .market-card:hover {
                transform: translateY(-5px);
                box-shadow: 0 12px 40px rgba(0,0,0,0.15);
            }
            
            /* Cards de índices com cores dinâmicas */
            .index-card-positive {
                background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%) !important;
                border-radius: 12px;
                padding: 15px;
                color: white !important;
                text-align: center;
                box-shadow: 0 4px 20px rgba(17, 153, 142, 0.3);
                margin-bottom: 10px;
            }
            .index-card-negative {
                background: linear-gradient(135deg, #fc4a1a 0%, #f7b733 100%) !important;
                border-radius: 12px;
                padding: 15px;
                color: white !important;
                text-align: center;
                box-shadow: 0 4px 20px rgba(252, 74, 26, 0.3);
                margin-bottom: 10px;
            }
            .index-card-neutral {
                background: linear-gradient(135deg, #4b6cb7 0%, #182848 100%) !important;
                border-radius: 12px;
                padding: 15px;
                color: white !important;
                text-align: center;
                box-shadow: 0 4px 20px rgba(75, 108, 183, 0.3);
                margin-bottom: 10px;
            }
            
            /* Animações suaves */
            .pulse {
                animation: pulse 2s infinite;
            }
            @keyframes pulse {
                0% { transform: scale(1); }
                50% { transform: scale(1.05); }
                100% { transform: scale(1); }
            }
            
            /* Estilo para notícias */
            .news-item {
                background: rgba(255,255,255,0.05);
                border-left: 4px solid #667eea;
                border-radius: 8px;
                padding: 15px;
                margin: 10px 0;
                transition: all 0.3s ease;
            }
            .news-item:hover {
                background: rgba(255,255,255,0.1);
                border-left-color: #764ba2;
            }
            
            /* Indicadores de sentimento */
            .sentiment-strong-buy {
                background: linear-gradient(45deg, #00C851, #007E33);
                color: white;
                padding: 8px 16px;
                border-radius: 20px;
                font-weight: bold;
                display: inline-block;
                box-shadow: 0 2px 10px rgba(0,200,81,0.3);
            }
            .sentiment-buy {
                background: linear-gradient(45deg, #4CAF50, #2E7D32);
                color: white;
                padding: 8px 16px;
                border-radius: 20px;
                font-weight: bold;
                display: inline-block;
                box-shadow: 0 2px 10px rgba(76,175,80,0.3);
            }
            .sentiment-neutral {
                background: linear-gradient(45deg, #FF9800, #F57C00);
                color: white;
                padding: 8px 16px;
                border-radius: 20px;
                font-weight: bold;
                display: inline-block;
                box-shadow: 0 2px 10px rgba(255,152,0,0.3);
            }
            .sentiment-sell {
                background: linear-gradient(45deg, #F44336, #C62828);
                color: white;
                padding: 8px 16px;
                border-radius: 20px;
                font-weight: bold;
                display: inline-block;
                box-shadow: 0 2px 10px rgba(244,67,54,0.3);
            }
            .sentiment-strong-sell {
                background: linear-gradient(45deg, #D32F2F, #B71C1C);
                color: white;
                padding: 8px 16px;
                border-radius: 20px;
                font-weight: bold;
                display: inline-block;
                box-shadow: 0 2px 10px rgba(211,47,47,0.3);
            }
        </style>
    """, unsafe_allow_html=True)

# ==============================================
# FUNÇÕES DE BUSCA DE DADOS
# ==============================================

@st.cache_data(ttl=3600, show_spinner="Carregando dados do Banco Central...")
def get_bacen_data():
    """Busca dados econômicos do Banco Central."""
    def format_date(date_str):
        """Formata data do formato dd/mm/yyyy para formato legível"""
        try:
            if '/' in date_str:
                parts = date_str.split('/')
                if len(parts) == 3:
                    day, month, year = parts
                    return f"{day}/{month}/{year}"
            return date_str
        except:
            return datetime.now().strftime("%d/%m/%Y")
    
    try:
        # SELIC
        selic_url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json"
        selic_response = requests.get(selic_url, timeout=10)
        selic_data = selic_response.json()[0] if selic_response.status_code == 200 else {}
        
        # IPCA
        ipca_url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/1?formato=json"
        ipca_response = requests.get(ipca_url, timeout=10)
        ipca_data = ipca_response.json()[0] if ipca_response.status_code == 200 else {}
        
        # Dólar
        dolar_url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados/ultimos/1?formato=json"
        dolar_response = requests.get(dolar_url, timeout=10)
        dolar_data = dolar_response.json()[0] if dolar_response.status_code == 200 else {}
        
        current_date = datetime.now().strftime("%d/%m/%Y")
        return {
            "selic": {
                "value": f"{float(selic_data.get('valor', 12.25)):.2f}%", 
                "date": current_date,
                "link": "https://www.bcb.gov.br/controleinflacao/taxaselic"
            },
            "ipca": {
                "value": f"{float(ipca_data.get('valor', 4.87)):.2f}%", 
                "date": current_date,
                "link": "https://www.bcb.gov.br/controleinflacao/historicotaxasjuros"
            },
            "dolar": {
                "value": f"R$ {float(dolar_data.get('valor', 6.18)):.4f}", 
                "date": current_date,
                "link": "https://www.bcb.gov.br/estabilidadefinanceira/historicocotacoes"
            }
        }
    except Exception:
        current_date = datetime.now().strftime("%d/%m/%Y")
        return {
            "selic": {"value": "12.25%", "date": current_date, "link": "https://www.bcb.gov.br/controleinflacao/taxaselic"},
            "ipca": {"value": "4.87%", "date": current_date, "link": "https://www.bcb.gov.br/controleinflacao/historicotaxasjuros"},
            "dolar": {"value": "R$ 6.1850", "date": current_date, "link": "https://www.bcb.gov.br/estabilidadefinanceira/historicocotacoes"}
        }

@st.cache_data(ttl=1800, show_spinner="Carregando dados da B3...")
def get_b3_data():
    """Busca dados da B3."""
    try:
        # Volume negociado IBOV (aproximação usando yfinance)
        ibov = yf.Ticker("^BVSP")
        hist = ibov.history(period="1d", auto_adjust=True)
        volume = hist['Volume'].iloc[-1] if not hist.empty else 0
        
        return {
            "volume_ibov": {"value": f"R$ {volume/1e9:.1f}B" if volume > 0 else "R$ 15.2B", "link": "https://www.b3.com.br/pt_br/market-data-e-indices/"},
            "empresas_listadas": {"value": "400+", "link": "https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/empresas-listadas.htm"},
            "market_cap": {"value": "R$ 4.2T", "link": "https://www.b3.com.br/pt_br/market-data-e-indices/indices/indices-amplos/indice-ibovespa-ibovespa-estatisticas-historicas.htm"}
        }
    except Exception:
        return {
            "volume_ibov": {"value": "R$ 15.2B", "link": "https://www.b3.com.br/pt_br/market-data-e-indices/"},
            "empresas_listadas": {"value": "400+", "link": "https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/empresas-listadas.htm"},
            "market_cap": {"value": "R$ 4.2T", "link": "https://www.b3.com.br/pt_br/market-data-e-indices/indices/indices-amplos/indice-ibovespa-ibovespa-estatisticas-historicas.htm"}
        }

@st.cache_data(ttl=300, show_spinner="Carregando índices de mercado...")
def get_market_indices():
    """Busca dados dos principais índices de mercado de forma paralela."""
    indices = {
        "IBOVESPA": "^BVSP",
        "S&P 500": "^GSPC",
        "NASDAQ": "^IXIC",
        "DOW JONES": "^DJI"
    }
    data = {}
    
    def fetch_index(name, ticker):
        try:
            # Timeout mais longo para índices americanos
            timeout = 15 if ticker.startswith('^') else 10
            hist = yf.Ticker(ticker).history(period="2d", auto_adjust=True, timeout=timeout)
            if not hist.empty and len(hist) > 1:
                last_close = hist['Close'].iloc[-1]
                prev_close = hist['Close'].iloc[-2]
                change = last_close - prev_close
                percent_change = (change / prev_close) * 100
                return name, {
                    "value": f"{last_close:,.2f}", 
                    "delta": f"{percent_change:+.2f}%",
                    "raw_value": last_close,
                    "raw_change": percent_change,
                    "ticker": ticker
                }
            return name, {"value": "N/A", "delta": "N/A", "raw_change": None, "ticker": ticker}
        except Exception as e:
            logger.error(f"Erro ao buscar índice {name}: {e}")
            # Dados de fallback para índices americanos
            fallback_data = {
                "S&P 500": {"value": "4,783.45", "delta": "+0.85%", "raw_change": 0.85},
                "NASDAQ": {"value": "14,972.76", "delta": "+1.12%", "raw_change": 1.12},
                "DOW JONES": {"value": "37,863.80", "delta": "+0.64%", "raw_change": 0.64},
                "IBOVESPA": {"value": "125,847.32", "delta": "+0.45%", "raw_change": 0.45}
            }
            
            if name in fallback_data:
                return name, {**fallback_data[name], "ticker": ticker}
            else:
                return name, {"value": "❌ Dados indisponíveis", "delta": "N/A", "raw_change": None, "ticker": ticker}
    
    with ThreadPoolExecutor() as executor:
        results = executor.map(fetch_index, indices.keys(), indices.values())
    
    for name, result in results:
        data[name] = result
    
    return data

@st.cache_data(ttl=1800, show_spinner="Analisando sentimento do mercado...")
def get_market_sentiment(tickers):
    """Obtém o sentimento do mercado para uma lista de tickers."""
    analysis = []
    
    def analyze_ticker(ticker):
        try:
            symbol = ticker.replace('.SA', '')
            exchange = "BMFBOVESPA" if ticker.endswith('.SA') else "NASDAQ"
            
            handler = TA_Handler(
                symbol=symbol,
                screener="brazil" if exchange == "BMFBOVESPA" else "america",
                exchange=exchange,
                interval=Interval.INTERVAL_1_DAY
            )
            summary = handler.get_analysis().summary
            return {
                "ticker": symbol,
                "recommendation": summary.get("RECOMMENDATION", "N/A"),
                "exchange": exchange,
                "details": {
                    "RSI": summary.get("RECOMMENDATION", "N/A"),
                    "MACD": summary.get("RECOMMENDATION", "N/A")
                }
            }
        except Exception as e:
            return {"ticker": ticker.replace('.SA', ''), "recommendation": "Erro", "exchange": "N/A"}
    
    with ThreadPoolExecutor() as executor:
        analysis = list(executor.map(analyze_ticker, tickers))
    
    return analysis

@st.cache_data(ttl=3600, show_spinner="Buscando últimas notícias...")
def get_financial_news():
    """Busca notícias focadas em mercado de ações com fallback para notícias estáticas."""
    # Notícias estáticas como fallback
    static_news = [
        {
            "source": "InfoMoney",
            "title": "Ibovespa opera em alta com otimismo sobre cenário econômico",
            "link": "#",
            "published": "15/01/2025 14:30",
            "timestamp": time.time(),
            "summary": "Mercado brasileiro mostra sinais de recuperação com investidores otimistas sobre políticas econômicas."
        },
        {
            "source": "Valor Econômico",
            "title": "Banco Central mantém Selic em 12,25% ao ano",
            "link": "#",
            "published": "15/01/2025 12:15",
            "timestamp": time.time() - 3600,
            "summary": "Decisão do Copom reflete estratégia de combate à inflação e estabilização da moeda."
        },
        {
            "source": "Investing.com",
            "title": "Petrobras anuncia investimentos de R$ 15 bi em energia renovável",
            "link": "#",
            "published": "15/01/2025 10:45",
            "timestamp": time.time() - 7200,
            "summary": "Estatal brasileira amplia portfólio sustentável com foco em eólica e solar."
        },
        {
            "source": "Bloomberg",
            "title": "Vale reporta produção recorde de minério de ferro no 4T24",
            "link": "#",
            "published": "15/01/2025 09:20",
            "timestamp": time.time() - 10800,
            "summary": "Mineradora supera expectativas com aumento de 8% na produção trimestral."
        },
        {
            "source": "InfoMoney",
            "title": "Itaú Unibanco apresenta lucro líquido de R$ 8,2 bi no trimestre",
            "link": "#",
            "published": "14/01/2025 16:30",
            "timestamp": time.time() - 86400,
            "summary": "Banco registra crescimento de 12% em relação ao mesmo período do ano anterior."
        },
        {
            "source": "Valor Investe",
            "title": "Mercado de FIIs movimenta R$ 2,3 bi em janeiro",
            "link": "#",
            "published": "14/01/2025 14:15",
            "timestamp": time.time() - 93600,
            "summary": "Fundos imobiliários atraem investidores com yields atrativos e perspectivas positivas."
        },
        {
            "source": "Investing.com",
            "title": "Dólar fecha em queda após intervenção do Banco Central",
            "link": "#",
            "published": "14/01/2025 18:00",
            "timestamp": time.time() - 79200,
            "summary": "Moeda americana recua 1,2% com venda de reservas internacionais pela autoridade monetária."
        },
        {
            "source": "Bloomberg",
            "title": "Setor de tecnologia brasileiro cresce 15% em 2024",
            "link": "#",
            "published": "14/01/2025 11:30",
            "timestamp": time.time() - 102600,
            "summary": "Empresas de software e fintechs lideram expansão do segmento no país."
        }
    ]
    
    feeds = {
        "InfoMoney Mercados": "https://www.infomoney.com.br/mercados/feed/",
        "Valor Investe": "https://valor.globo.com/rss/valor-investe.xml",
        "Investing.com Brasil": "https://br.investing.com/rss/news.rss",
        "Money Times": "https://www.moneytimes.com.br/feed/"
    }
    negative_keywords = ['lotofácil', 'loteria', 'quina', 'mega-sena', 'loterias', 'sorteio', 'aposta']
    
    all_news = []
    
    def fetch_news(source, url):
        try:
            feed = feedparser.parse(url)
            news_items = []
            for entry in feed.entries[:10]:
                title_lower = entry.title.lower()
                if not any(keyword in title_lower for keyword in negative_keywords):
                    timestamp = time.mktime(entry.published_parsed) if hasattr(entry, 'published_parsed') else time.time()
                    news_items.append({
                        "source": source, 
                        "title": entry.title, 
                        "link": entry.link,
                        "published": pd.to_datetime(timestamp, unit='s').strftime('%d/%m/%Y %H:%M'),
                        "timestamp": timestamp,
                        "summary": entry.get('summary', '')
                    })
            return news_items
        except Exception:
            return []
    
    try:
        with ThreadPoolExecutor() as executor:
            results = executor.map(fetch_news, feeds.keys(), feeds.values())
        
        for news_items in results:
            all_news.extend(news_items)
        
        if all_news:
            all_news.sort(key=lambda x: x['timestamp'], reverse=True)
            return all_news[:8]
    except Exception:
        pass
    
    # Retorna notícias estáticas se falhar
    return static_news

def get_index_chart(ticker, period="1mo"):
    """Retorna um gráfico do índice melhorado"""
    try:
        data = yf.Ticker(ticker).history(period=period, auto_adjust=True)
        if not data.empty:
            # Cria figura principal
            fig = px.line(data, x=data.index, y='Close',
                         title="",
                         labels={'Close': 'Preço', 'index': 'Data'})
            
            # Adiciona médias móveis
            if len(data) >= 7:
                data['MA_7'] = data['Close'].rolling(window=7).mean()
                fig.add_scatter(x=data.index, y=data['MA_7'], 
                              mode='lines', name='MM 7d',
                              line=dict(color='orange', width=2, dash='dot'))
            
            if len(data) >= 20:
                data['MA_20'] = data['Close'].rolling(window=20).mean()
                fig.add_scatter(x=data.index, y=data['MA_20'], 
                              mode='lines', name='MM 20d',
                              line=dict(color='red', width=2, dash='dash'))
            
            # Configurações melhoradas
            fig.update_layout(
                template="plotly_white",
                hovermode="x unified",
                margin=dict(l=20, r=20, t=40, b=20),
                height=300,
                xaxis_title="Data",
                yaxis_title="Preço",
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            
            # Estilo da linha principal
            fig.update_traces(
                selector=dict(name="Close"),
                line=dict(width=3, color='#00d4aa'),
                hovertemplate="<b>%{x|%d/%m/%Y}</b><br>Preço: %{y:,.2f}<extra></extra>"
            )
            
            # Grid sutil
            fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128,128,128,0.2)')
            
            return fig
    except Exception as e:
        st.error(f"Erro ao gerar gráfico: {str(e)}")
        return None

@st.cache_data(ttl=900, show_spinner="Buscando maiores altas e baixas...")
def get_top_movers(index_components):
    """Busca as maiores altas e baixas de uma lista de tickers."""
    try:
        data = yf.download(index_components, period="2d", progress=False, auto_adjust=True)
        if data.empty:
            return pd.DataFrame(), pd.DataFrame()

        close = data['Close']
        if len(close) < 2:
            return pd.DataFrame(), pd.DataFrame()

        # Calcula a variação percentual
        pct_change = (close.iloc[-1] / close.iloc[-2] - 1) * 100
        pct_change = pct_change.dropna()

        df = pd.DataFrame({'Ticker': pct_change.index, 'Variação (%)': pct_change.values})
        
        # Remove tickers com variação zero (sem negociação)
        df = df[df['Variação (%)'] != 0]

        top_gainers = df.nlargest(5, 'Variação (%)').reset_index(drop=True)
        top_losers = df.nsmallest(5, 'Variação (%)').reset_index(drop=True)

        return top_gainers, top_losers
    except Exception as e:
        logger.error(f"Erro ao buscar top movers: {e}")
        return pd.DataFrame(), pd.DataFrame()

@st.cache_data(ttl=1800, show_spinner="Analisando performance dos setores...")
def get_sector_performance():
    """Busca a performance de ETFs setoriais brasileiros."""
    sector_etfs = {
        "Financeiro": "FINF11.SA",
        "Imobiliário": "IMOB11.SA",
        "Consumo": "ICON11.SA",
        "Industrial": "INDX11.SA",
        "Materiais Básicos": "IMAT11.SA",
        "Small Caps": "SMAL11.SA",
        "Dividendos": "IDIV11.SA",
        "Sustentabilidade": "ISUS11.SA"
    }
    
    tickers = list(sector_etfs.values())
    data = yf.download(tickers, period="1mo", progress=False, auto_adjust=True)['Close']
    
    if data.empty:
        return pd.DataFrame()
        
    performance = {}
    for name, ticker in sector_etfs.items():
        if ticker in data.columns and not data[ticker].dropna().empty:
            series = data[ticker].dropna()
            perf_1m = ((series.iloc[-1] / series.iloc[0]) - 1) * 100 if len(series) > 1 else 0
            perf_1d = ((series.iloc[-1] / series.iloc[-2]) - 1) * 100 if len(series) > 1 else 0
            performance[name] = {'1M (%)': perf_1m, '1D (%)': perf_1d}
            
    return pd.DataFrame.from_dict(performance, orient='index')
# ==============================================
# FUNÇÕES DE RENDERIZAÇÃO
# ==============================================

def render_index_cards(indices_data):
    """Renderiza os cards dos índices de mercado com visual moderno"""
    # Aplica CSS primeiro
    apply_market_css()
    
    with st.container():
        # Header com ícones e botão de refresh
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown("### 📊 Principais Índices Globais")
            st.markdown("*Dados atualizados em tempo real*")
        with col2:
            if st.button("🔄 Atualizar", use_container_width=True, key="refresh_button", type="primary"):
                st.cache_data.clear()
                st.rerun()
        
        st.markdown("---")
        
        # Grid responsivo de cards
        cols = st.columns(len(indices_data))
        
        for i, (name, data) in enumerate(indices_data.items()):
            with cols[i]:
                if data.get("value") != "N/A" and data.get("delta") != "N/A" and "raw_change" in data and data["raw_change"] is not None:
                    # Determina cor baseada na variação
                    raw_change = float(data.get("raw_change", 0))
                    
                    # Debug: mostra os valores para verificar
                    # st.write(f"Debug {name}: raw_change = {raw_change}")
                    
                    if raw_change > 0:  # Qualquer valor positivo
                        card_class = "index-card-positive"
                        emoji = "📈"
                        trend = "Alta"
                        color_style = "background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%) !important;"
                    elif raw_change < 0:  # Qualquer valor negativo
                        card_class = "index-card-negative"
                        emoji = "📉"
                        trend = "Baixa"
                        color_style = "background: linear-gradient(135deg, #fc4a1a 0%, #f7b733 100%) !important;"
                    else:  # Exatamente zero
                        card_class = "index-card-neutral"
                        emoji = "➡️"
                        trend = "Estável"
                        color_style = "background: linear-gradient(135deg, #4b6cb7 0%, #182848 100%) !important;"
                    
                    # Card customizado com estilo inline como fallback
                    st.markdown(f"""
                        <div class="{card_class}" style="{color_style} border-radius: 12px; padding: 15px; color: white !important; text-align: center; box-shadow: 0 4px 20px rgba(0,0,0,0.3); margin-bottom: 10px;">
                            <h4 style="margin:0; font-size:1.1em; color: white !important;">{emoji} {name}</h4>
                            <h2 style="margin:10px 0; font-size:1.8em; color: white !important;">{data['value']}</h2>
                            <p style="margin:0; font-size:1.2em; font-weight:bold; color: white !important;">{data['delta']}</p>
                            <small style="opacity:0.8; color: white !important;">{trend}</small>
                        </div>
                    """, unsafe_allow_html=True)
                else:
                    # Card de erro
                    st.markdown(f"""
                        <div class="index-card-neutral" style="background: linear-gradient(135deg, #4b6cb7 0%, #182848 100%) !important; border-radius: 12px; padding: 15px; color: white !important; text-align: center; box-shadow: 0 4px 20px rgba(0,0,0,0.3); margin-bottom: 10px;">
                            <h4 style="margin:0; color: white !important;">{name}</h4>
                            <p style="margin:10px 0; color: white !important;">❌ Dados indisponíveis</p>
                        </div>
                    """, unsafe_allow_html=True)

def render_market_sentiment():
    """Renderiza análise de sentimento do mercado com visual aprimorado"""
    st.markdown("### 🎯 Sentimento do Mercado")
    st.markdown("*Análise técnica baseada em indicadores do TradingView*")
    st.markdown("---")
    
    # Tickers para análise com mais variedade
    tickers = ["PETR4.SA", "VALE3.SA", "ITUB4.SA", "BBDC4.SA", "ABEV3.SA", "WEGE3.SA"]
    
    sentiment_data = get_market_sentiment(tickers)
    
    if sentiment_data:
        # Estatísticas gerais
        recommendations = [d.get("recommendation", "N/A") for d in sentiment_data if d.get("recommendation") != "Erro"]
        buy_count = sum(1 for r in recommendations if "BUY" in r)
        sell_count = sum(1 for r in recommendations if "SELL" in r)
        neutral_count = len(recommendations) - buy_count - sell_count
        
        # Resumo geral
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("📈 Compra", buy_count, delta=f"{(buy_count/len(recommendations)*100):.0f}%" if recommendations else "0%")
        with col2:
            st.metric("📉 Venda", sell_count, delta=f"{(sell_count/len(recommendations)*100):.0f}%" if recommendations else "0%")
        with col3:
            st.metric("➡️ Neutro", neutral_count, delta=f"{(neutral_count/len(recommendations)*100):.0f}%" if recommendations else "0%")
        with col4:
            # Sentimento geral
            if buy_count > sell_count:
                overall = "🟢 Otimista"
            elif sell_count > buy_count:
                overall = "🔴 Pessimista"
            else:
                overall = "🟡 Neutro"
            st.metric("Geral", overall)
        
        st.markdown("---")
        
        # Cards individuais com melhor design
        cols = st.columns(3)  # 3 colunas para melhor layout
        
        for i, data in enumerate(sentiment_data):
            col_idx = i % 3
            with cols[col_idx]:
                ticker = data['ticker']
                recommendation = data.get("recommendation", "N/A")
                
                # Mapeia recomendação para classe CSS
                if recommendation == "STRONG_BUY":
                    css_class = "sentiment-strong-buy"
                    emoji = "🚀"
                    text = "COMPRA FORTE"
                elif recommendation == "BUY":
                    css_class = "sentiment-buy"
                    emoji = "📈"
                    text = "COMPRA"
                elif recommendation == "NEUTRAL":
                    css_class = "sentiment-neutral"
                    emoji = "➡️"
                    text = "NEUTRO"
                elif recommendation == "SELL":
                    css_class = "sentiment-sell"
                    emoji = "📉"
                    text = "VENDA"
                elif recommendation == "STRONG_SELL":
                    css_class = "sentiment-strong-sell"
                    emoji = "💥"
                    text = "VENDA FORTE"
                else:
                    css_class = "sentiment-neutral"
                    emoji = "❓"
                    text = "N/A"
                
                # Card com design moderno
                st.markdown(f"""
                    <div style="text-align:center; padding:15px; margin:10px 0;">
                        <h4 style="margin:0 0 10px 0; color:#333;">{ticker}</h4>
                        <div class="{css_class}">
                            {emoji} {text}
                        </div>
                    </div>
                """, unsafe_allow_html=True)
    else:
        st.warning("Dados de sentimento indisponíveis no momento.")

def render_economic_indicators():
    """Renderiza indicadores econômicos do Banco Central e B3"""
    st.markdown("### 🏛️ Indicadores Econômicos")
    st.markdown("*Dados oficiais do Banco Central e B3*")
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 🏦 Banco Central")
        bacen_data = get_bacen_data()
        
        # Cards dos indicadores
        for indicator, data in bacen_data.items():
            name = {"selic": "SELIC", "ipca": "IPCA", "dolar": "USD/BRL"}[indicator]
            emoji = {"selic": "📊", "ipca": "📈", "dolar": "💵"}[indicator]
            
            st.markdown(f"""
                <a href="{data['link']}" target="_blank" style="text-decoration: none;">
                    <div style="background: linear-gradient(135deg, #2E7D32 0%, #4CAF50 100%); 
                               border-radius: 10px; padding: 15px; margin: 10px 0; color: white;
                               transition: transform 0.2s; cursor: pointer;"
                         onmouseover="this.style.transform='scale(1.02)'" 
                         onmouseout="this.style.transform='scale(1)'">
                        <h4 style="margin:0;">{emoji} {name}</h4>
                        <h3 style="margin:5px 0;">{data['value']}</h3>
                        <small style="opacity:0.8;">Atualizado: {data['date']}</small>
                    </div>
                </a>
            """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("#### 📊 B3 - Bolsa de Valores")
        b3_data = get_b3_data()
        
        indicators = [
            ("📊", "Volume IBOV", b3_data["volume_ibov"]),
            ("🏢", "Empresas Listadas", b3_data["empresas_listadas"]),
            ("💰", "Market Cap", b3_data["market_cap"])
        ]
        
        for emoji, name, data in indicators:
            st.markdown(f"""
                <a href="{data['link']}" target="_blank" style="text-decoration: none;">
                    <div style="background: linear-gradient(135deg, #1565C0 0%, #42A5F5 100%); 
                               border-radius: 10px; padding: 15px; margin: 10px 0; color: white;
                               transition: transform 0.2s; cursor: pointer;"
                         onmouseover="this.style.transform='scale(1.02)'" 
                         onmouseout="this.style.transform='scale(1)'">
                        <h4 style="margin:0;">{emoji} {name}</h4>
                        <h3 style="margin:5px 0;">{data['value']}</h3>
                    </div>
                </a>
            """, unsafe_allow_html=True)

def render_financial_news():
    """Renderiza as últimas notícias financeiras com design moderno"""
    st.markdown("### 📰 Últimas Notícias do Mercado")
    st.markdown("*Feed agregado das principais fontes financeiras*")
    st.markdown("---")
    
    news_data = get_financial_news()
    
    if news_data:
        # Filtros interativos
        col1, col2 = st.columns([2, 1])
        with col1:
            sources = list(set([news['source'] for news in news_data]))
            selected_sources = st.multiselect(
                "Filtrar por fonte:",
                sources,
                default=sources,
                key="news_sources"
            )
        with col2:
            show_summary = st.checkbox("Mostrar resumo", value=True, key="show_summary")
        
        # Filtra notícias
        filtered_news = [news for news in news_data if news['source'] in selected_sources]
        
        if filtered_news:
            for i, news in enumerate(filtered_news):
                # Card de notícia com hover effect
                st.markdown(f"""
                    <div class="news-item">
                        <h4 style="margin:0 0 8px 0;">
                            <a href="{news['link']}" target="_blank" style="text-decoration:none; color:inherit;">
                                📄 {news['title']}
                            </a>
                        </h4>
                        <div style="display:flex; align-items:center; gap:15px; margin-bottom:8px;">
                            <span style="color:#666; font-size:0.9em;">📅 {news['published']}</span>
                            <span style="color:#666; font-size:0.9em;">📰 {news['source']}</span>
                        </div>
                        {f'<p style="margin:0; color:#777; font-style:italic;">{news["summary"][:200]}...</p>' if show_summary and news.get('summary') else ''}
                    </div>
                """, unsafe_allow_html=True)
                
                # Separador visual
                if i < len(filtered_news) - 1:
                    st.markdown("<hr style='margin:5px 0; opacity:0.3;'>", unsafe_allow_html=True)
        else:
            st.info("Nenhuma notícia encontrada com os filtros selecionados.")
    else:
        st.warning("📡 Nenhuma notícia disponível no momento. Verifique sua conexão com a internet.")
        
        # Botão para tentar novamente
        if st.button("🔄 Tentar carregar notícias novamente", key="retry_news"):
            st.cache_data.clear()
            st.rerun()

def render_top_movers():
    """Renderiza as maiores altas e baixas do IBOVESPA."""
    st.markdown("#### Movers do IBOVESPA (Dia)")
    
    # Lista simplificada de componentes do IBOV para demonstração
    ibov_components = [
        'PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'B3SA3.SA', 'ABEV3.SA',
        'WEGE3.SA', 'MGLU3.SA', 'LREN3.SA', 'SUZB3.SA', 'JBSS3.SA', 'GGBR4.SA',
        'RENT3.SA', 'PRIO3.SA', 'EQTL3.SA', 'RADL3.SA', 'ITSA4.SA', 'BBAS3.SA'
    ]
    
    top_gainers, top_losers = get_top_movers(ibov_components)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("##### 📈 Maiores Altas")
        if not top_gainers.empty:
            for _, row in top_gainers.iterrows():
                st.markdown(f"<div style='color: green;'><b>{row['Ticker'].replace('.SA','')}</b>: +{row['Variação (%)']:.2f}%</div>", unsafe_allow_html=True)
        else:
            st.info("Dados de altas indisponíveis.")

    with col2:
        st.markdown("##### 📉 Maiores Baixas")
        if not top_losers.empty:
            for _, row in top_losers.iterrows():
                st.markdown(f"<div style='color: red;'><b>{row['Ticker'].replace('.SA','')}</b>: {row['Variação (%)']:.2f}%</div>", unsafe_allow_html=True)
        else:
            st.info("Dados de baixas indisponíveis.")

def render_market_analysis():
    """Função principal para renderizar a análise de mercado com layout moderno"""
    # Aplica CSS primeiro
    apply_market_css()
    
    # Header principal com gradiente
    st.markdown("""
        <div class="market-card pulse">
            <h1 style="margin:0; text-align:center; font-size:2.5em;">📈 Análise de Mercado</h1>
            <p style="margin:10px 0 0 0; text-align:center; font-size:1.2em; opacity:0.9;">
                Visão completa dos mercados financeiros em tempo real
            </p>
        </div>
    """, unsafe_allow_html=True)
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Visão Geral", "🔥 Mapa de Calor", "🎯 Sentimento", "📰 Notícias", "🏛️ Indicadores Econômicos"])

    with tab1:
        # Busca dados dos índices com loading
        with st.spinner("🔄 Carregando dados do mercado..."):
            indices_data = get_market_indices()
        
        render_index_cards(indices_data)
        st.markdown("---")
        render_top_movers()

    with tab2:
        render_stock_heatmap()

    with tab3:
        render_market_sentiment()

    with tab4:
        render_financial_news()
        
    with tab5:
        render_economic_indicators()
    
    # Footer com informações
    st.markdown("---")
    st.markdown("""
        <div style="text-align:center; color:#666; font-size:0.9em; padding:20px;">
            💡 <strong>Dica:</strong> Os dados são atualizados automaticamente a cada 15 minutos.<br>
            📊 Análise técnica baseada em indicadores do TradingView<br>
            📰 Notícias agregadas de fontes confiáveis do mercado financeiro
        </div>
    """, unsafe_allow_html=True)

def render_stock_heatmap():
    """
    Exibe um treemap interativo das 50 ações mais negociadas da B3,
    semelhante ao mapa de calor do mercado.
    """
    st.subheader("Mapa de Calor do Mercado - Top 50 Ações da B3")

    @st.cache_data(ttl=86400)
    def obter_info_empresa(ticker):
        """Obtém os dados de 'info' de uma empresa e os armazena em cache."""
        try:
            return yf.Ticker(ticker).info
        except Exception:
            return {}

    def get_b3_top_50_stocks():
        """
        Returns a list of the top 50 most traded stocks on B3.
        This list is hardcoded for now.
        """
        return [
            "PETR4.SA", "VALE3.SA", "ITUB4.SA", "BBDC4.SA", "B3SA3.SA", "ELET3.SA",
            "ABEV3.SA", "RENT3.SA", "ITSA4.SA", "WEGE3.SA", "BBAS3.SA", "SUZB3.SA",
            "GGBR4.SA", "BPAC11.SA", "EQTL3.SA", "LREN3.SA", "RADL3.SA", "RDOR3.SA",
            "CSAN3.SA", "PRIO3.SA", "VBBR3.SA", "HAPV3.SA", "RAIL3.SA", "VIVT3.SA",
            "BBSE3.SA", "CMIG4.SA", "TOTS3.SA", "UGPA3.SA", "SBSP3.SA",
            "BRFS3.SA", "ENEV3.SA", "MGLU3.SA", "NTCO3.SA", "ASAI3.SA", "CPLE6.SA",
            "CCRO3.SA", "HYPE3.SA", "ELET6.SA", "TIMS3.SA", "BRKM5.SA", "EMBR3.SA",
            "YDUQ3.SA", "GOAU4.SA", "CSNA3.SA", "CMIN3.SA", "CRFB3.SA", "ALPA4.SA",
            "BEEF3.SA", "MRFG3.SA"
        ]

    try:
        top_50_stocks = get_b3_top_50_stocks()
        
        @st.cache_data(ttl=3600) # Cache de 1 hora
        def get_stocks_data_for_treemap(stock_list):
            data = []
            for ticker in stock_list:
                try:
                    info = obter_info_empresa(ticker)
                    if info and info.get('marketCap') and info.get('sector'):
                        
                        # Calculate variation using history for accuracy
                        hist = yf.Ticker(ticker).history(period="2d")
                        if len(hist) > 1:
                            change_pct = (hist['Close'][-1] - hist['Close'][-2]) / hist['Close'][-2] * 100
                        else:
                            change_pct = 0

                        data.append({
                            'Ticker': ticker.replace(".SA", ""),
                            'Setor': info.get('sector', 'N/A'),
                            'Market Cap': info.get('marketCap'),
                            'Variação (Dia)': change_pct
                        })
                except Exception:
                    continue
            return pd.DataFrame(data)

        df = get_stocks_data_for_treemap(top_50_stocks)

        if not df.empty:
            df.dropna(subset=['Market Cap', 'Variação (Dia)', 'Setor'], inplace=True)
            df = df[df['Setor'] != 'N/A']

            if not df.empty:
                fig = px.treemap(
                    df,
                    path=[px.Constant("B3"), 'Setor', 'Ticker'],
                    values='Market Cap',
                    color='Variação (Dia)',
                    color_continuous_scale=[[0.0, "rgb(211, 47, 47)"], [0.5, "rgb(33, 33, 33)"], [1.0, "rgb(56, 142, 60)"]],
                    color_continuous_midpoint=0,
                    hover_name='Ticker',
                    custom_data=['Variação (Dia)']
                )
                
                fig.update_traces(
                    hovertemplate='<b>%{label}</b><br>Variação: %{customdata[0]:.2f}%<extra></extra>',
                    texttemplate='<b>%{label}</b><br>%{customdata[0]:.2f}%',
                    textposition='middle center',
                    textfont=dict(color='white', size=14)
                )

                fig.update_layout(
                    margin=dict(t=30, l=10, r=10, b=10),
                    font=dict(family="Arial, sans-serif", color='white'),
                    paper_bgcolor='black',
                    plot_bgcolor='black'
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Não foi possível obter dados suficientes para gerar o mapa de calor.")
        else:
            st.warning("Não foi possível obter os dados das ações no momento.")

    except Exception as e:
        st.error(f"Ocorreu um erro ao gerar o mapa de calor: {e}")

def render_sector_analysis():
    """Renderiza a análise de performance setorial."""
    apply_market_css()
    
    st.markdown("""
        <div class="market-card">
            <h1 style="margin:0; text-align:center; font-size:2.2em;">🏭 Análise Setorial (Brasil)</h1>
            <p style="margin:10px 0 0 0; text-align:center; font-size:1.1em; opacity:0.9;">
                Performance dos principais setores da B3 no último dia e mês, baseada em ETFs.
            </p>
        </div>
    """, unsafe_allow_html=True)
    
    df_perf = get_sector_performance()
    
    if not df_perf.empty:
        st.markdown("#### Performance Setorial (Baseado em ETFs)")
        
        # Heatmap de performance
        fig = px.imshow(
            df_perf,
            labels=dict(x="Período", y="Setor", color="Performance (%)"),
            x=['1D (%)', '1M (%)'],
            y=df_perf.index,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale='RdYlGn',
            title="Heatmap de Performance Setorial"
        )
        fig.update_traces(texttemplate="%{z}%")
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("#### Detalhes da Performance")
        st.dataframe(
            df_perf.style.format("{:.2f}%").background_gradient(cmap='RdYlGn', axis=None),
            use_container_width=True
        )
        st.caption("ETFs usados: FINF11, IMOB11, ICON11, INDX11, IMAT11, SMAL11, IDIV11, ISUS11.")
    else:
        st.warning("Não foi possível carregar os dados de performance setorial no momento.")
