import streamlit as st
import math
import pandas as pd
from datetime import datetime
import yfinance as yf
import logging

# Importa cliente Brapi e configurações
try:
    from brapi_client import brapi_client, get_brapi_info
    BRAPI_AVAILABLE = True
except ImportError:
    BRAPI_AVAILABLE = False
    def get_brapi_info(ticker):
        return {}

# Importa configurações
try:
    from config import CACHE_CONFIG, API_CONFIG, DATA_FILES
except ImportError:
    # Fallback se config não existir
    CACHE_CONFIG = {'cotacoes': 300, 'dividendos': 3600, 'fundamentals': 1800}
    API_CONFIG = {'timeout': 10, 'max_retries': 3}
    DATA_FILES = {'dividendos_recebidos': 'dividendos_recebidos.csv'}

# Cria diretório de logs se não existir
import os
os.makedirs('logs', exist_ok=True)

# Configuração de logging melhorada
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# Importa o gerenciador de banco de dados
try:
    from database import DatabaseManager
    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False
    st.error("Módulo de banco de dados não encontrado. A aplicação não pode funcionar.")

# Função para inicializar o DB com cache do Streamlit
@st.cache_resource
def get_db_manager():
    db = DatabaseManager()
    db.init_database_if_needed()
    return db

# Limpa o cache se necessário
if 'db_cache_cleared' not in st.session_state:
    get_db_manager.clear()
    st.session_state.db_cache_cleared = True

# Obtém a instância única do gerenciador de banco de dados
if DATABASE_AVAILABLE:
    db_manager = get_db_manager()

# Modo profissional ativado
PROFESSIONAL_MODE = True

# Professional imports
try:
    from config.database import get_db, engine, Base
    from services.cache_service import cache
    from services.security_service import security
    from services.rate_limiter import rate_limiter
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    PROFESSIONAL_FEATURES = True
except ImportError as e:
    import logging
    logger = logging.getLogger(__name__)
    logger.warning(f"Professional features not available: {e}")
    PROFESSIONAL_FEATURES = False

# Importa análise de mercado
try:
    from market_analysis import render_market_analysis
    MARKET_ANALYSIS_AVAILABLE = True
except ImportError:
    MARKET_ANALYSIS_AVAILABLE = False
    def render_market_analysis():
        st.error("Módulo de análise de mercado não disponível")

# Importa calculadora de renda fixa
try:
    from renda_fixa_calculator import render_renda_fixa_calculator
    RENDA_FIXA_AVAILABLE = True
except ImportError:
    RENDA_FIXA_AVAILABLE = False
    def render_renda_fixa_calculator():
        st.error("Módulo da calculadora de renda fixa não disponível")

# Importa calculadora de juros compostos
try:
    from juros_compostos_calculator import render_juros_compostos_calculator
    JUROS_COMPOSTOS_AVAILABLE = True
except ImportError:
    JUROS_COMPOSTOS_AVAILABLE = False
    def render_juros_compostos_calculator():
        st.error("Módulo da calculadora de juros compostos não disponível")

# Importa calculadora de juros compostos
try:
    from juros_compostos_calculator import render_juros_compostos_calculator
    JUROS_COMPOSTOS_AVAILABLE = True
except ImportError:
    JUROS_COMPOSTOS_AVAILABLE = False
    def render_juros_compostos_calculator():
        st.error("Módulo da calculadora de juros compostos não disponível")

# Importa funções do dashboard
try:
    from dashboard_utils import _gerar_analise_inteligente_carteira
except ImportError:
    def _gerar_analise_inteligente_carteira(posicao_atual_df, dados_carteira):
        return None

# Importa funções de alocação
try:
    from alocacao_utils import (
        salvar_alocacao_ideal_usuario, 
        salvar_aporte_historico, 
        carregar_historico_aportes,
        calcular_distribuicao_aporte_inteligente
    )
except ImportError:
    def salvar_alocacao_ideal_usuario(email_usuario, df_alocacao):
        st.error("Função de alocação não disponível")
    def salvar_aporte_historico(email_usuario, valor, distribuicao, tipo="Aporte Manual"):
        return False
    def carregar_historico_aportes(email_usuario):
        return pd.DataFrame()
    def calcular_distribuicao_aporte_inteligente(*args, **kwargs):
        return None



logger = logging.getLogger(__name__)
import os
import smtplib
from email.mime.text import MIMEText
import feedparser
from tradingview_ta import TA_Handler, Interval, get_multiple_analysis
import time
import requests
import plotly.express as px
import numpy as np # Added for numerical operations in backtesting
import bcrypt # Importa bcrypt para hash de senhas
import locale
try:
    try:
        import sklearn
        from ml_penalties import ml_calculator # Importa o sistema de ML para penalidades
        ML_AVAILABLE = True
    except ImportError:
        ML_AVAILABLE = False
        class DummyMLCalculator:
            def __init__(self):
                self.is_trained = False
            def train_model(self):
                return False
            def predict_performance_probability(self, ticker):
                return 0.5
            def calculate_ml_penalty(self, ticker, base_penalty=0.1):
                return base_penalty
        ml_calculator = DummyMLCalculator()
except Exception as e:
    ML_AVAILABLE = False
    class DummyMLCalculator:
        def __init__(self):
            self.is_trained = False
        def train_model(self):
            return False
        def predict_performance_probability(self, ticker):
            return 0.5
        def calculate_ml_penalty(self, ticker, base_penalty=0.1):
            return base_penalty
    ml_calculator = DummyMLCalculator()

# Configura locale para formato brasileiro
try:
    locale.setlocale(locale.LC_ALL, 'pt_BR.UTF-8')
except:
    try:
        locale.setlocale(locale.LC_ALL, 'Portuguese_Brazil.1252')
    except:
        pass

@st.cache_data(ttl=CACHE_CONFIG.get('cotacoes', 300))
def obter_dados_ativo(ticker, usar_brapi=True):
    """Obtém dados de um ativo usando Brapi ou Yahoo Finance"""
    def normalize_timezone(series):
        if hasattr(series, 'index') and hasattr(series.index, 'tz') and series.index.tz is not None:
            return series.tz_localize(None)
        return series
    
    def validar_ticker(ticker):
        return bool(ticker and isinstance(ticker, str) and len(ticker) > 0)
    
    if not validar_ticker(ticker):
        return {}
    
    try:
        if usar_brapi and BRAPI_AVAILABLE:
            # Tenta primeiro com Brapi
            info = get_brapi_info(ticker)
            if info and info.get('currentPrice'):
                return info
        
        # Fallback para Yahoo Finance
        ticker_obj = yf.Ticker(ticker)
        info = ticker_obj.info
        
        # Adiciona dividendos se não existir
        if 'dividendos' not in info:
            try:
                dividendos = ticker_obj.dividends
                info['dividendos'] = normalize_timezone(dividendos)
            except (ConnectionError, TimeoutError) as e:
                logger.warning(f"Erro de conexão ao buscar dividendos para {ticker}: {e}")
                info['dividendos'] = pd.Series()
            except Exception as e:
                logger.error(f"Erro inesperado ao buscar dividendos para {ticker}: {e}")
                info['dividendos'] = pd.Series()
        
        return info
    except (ConnectionError, TimeoutError) as e:
        logger.warning(f"Erro de conexão para {ticker}: {e}")
        return {}
    except Exception as e:
        logger.error(f"Erro inesperado ao obter dados para {ticker}: {e}")
        return {}

def formatar_real(valor):
    """Formata valor em real brasileiro."""
    try:
        if pd.isna(valor) or valor is None or valor == 0:
            return "R$ 0,00"
        
        # Converte para float se necessário
        valor = float(valor)
        
        # Formata com separadores brasileiros
        if valor >= 1000:
            # Para valores >= 1000: R$ 1.234.567,89
            partes = f"{valor:.2f}".split('.')
            inteira = partes[0]
            decimal = partes[1]
            
            # Adiciona pontos a cada 3 dígitos
            inteira_formatada = ""
            for i, digito in enumerate(reversed(inteira)):
                if i > 0 and i % 3 == 0:
                    inteira_formatada = "." + inteira_formatada
                inteira_formatada = digito + inteira_formatada
            
            return f"R$ {inteira_formatada},{decimal}"
        else:
            # Para valores < 1000: R$ 123,45
            return f"R$ {valor:.2f}".replace('.', ',')
            
    except:
        return f"R$ {valor}" if valor else "R$ 0,00"

# --- Funções de Análise ---

def calcular_preco_justo_graham(info: dict, taxa_crescimento_anual: float, y_bond_yield: float):
    """[MODELO 1] Calcula o preço justo de uma ação usando a fórmula de Benjamin Graham."""
    try:
        ticker = info.get('symbol')

        lpa = info.get('trailingEps')
        preco_atual = info.get('currentPrice') or info.get('regularMarketPrice')

        if lpa is None:
            return {"erro": f"Não foi possível encontrar o Lucro Por Ação (LPA) para o ticker {ticker}. "
                            f"Isso pode ocorrer se o ativo for um ETF, FII, BDR ou empresa sem lucro reportado nos últimos 12 meses."}

        if lpa <= 0:
            return {"erro": f"O modelo de Graham não se aplica a empresas com lucro negativo. LPA atual: {lpa}"}

        if preco_atual is None:
             return {"erro": f"Não foi possível encontrar o preço atual para o ticker {ticker}."}

        # Fórmula de Graham Revisada: Preço Justo = (LPA * (8.5 + 2g) * 4.4) / Y
        preco_justo = (lpa * (8.5 + 2 * taxa_crescimento_anual) * 4.4) / y_bond_yield

        resultado = {
            "ticker": ticker,
            "modelo": "Preço Justo de Graham",
            "valor_calculado": preco_justo,
            "preco_atual": preco_atual,
            "lpa_ultimos_12m": lpa,
            "bond_yield_usado_%": y_bond_yield,
            "taxa_crescimento_usada_%": taxa_crescimento_anual
        }

        margem_seguranca = ((preco_justo - preco_atual) / preco_atual) * 100
        resultado["margem_seguranca_%"] = margem_seguranca
        
        return resultado

    except Exception as e:
        return {"erro": "Dados indisponíveis no momento, tente novamente mais tarde."}

def calcular_numero_graham(info: dict):
    """[MODELO 2] Calcula o Número de Graham para uma ação."""
    try:
        ticker = info.get('symbol')
        lpa = info.get('trailingEps')
        vpa = info.get('bookValue')
        preco_atual = info.get('currentPrice') or info.get('regularMarketPrice')

        if lpa is None or vpa is None:
            return {"erro": f"Não foi possível obter LPA ou VPA para '{ticker}'. O dado pode não estar disponível."}

        if lpa <= 0 or vpa <= 0:
            return {"erro": f"O Número de Graham não se aplica a empresas com LPA ou VPA negativos. LPA: {lpa:.2f}, VPA: {vpa:.2f}"}

        numero_graham = math.sqrt(22.5 * lpa * vpa)

        resultado = {
            "ticker": ticker,
            "modelo": "Número de Graham (Valor)",
            "valor_calculado": numero_graham,
            "preco_atual": preco_atual,
            "lpa_ultimos_12m": lpa,
            "vpa": vpa
        }

        margem_seguranca = ((numero_graham - preco_atual) / preco_atual) * 100
        resultado["margem_seguranca_%"] = margem_seguranca

        return resultado
    except (KeyError, ValueError, TypeError) as e:
        logger.error(f"Erro nos dados para Número Graham {ticker}: {e}")
        return {"erro": f"Erro nos dados: {str(e)}"}
    except Exception as e:
        logger.error(f"Erro inesperado em Número Graham {ticker}: {e}")
        return {"erro": f"Erro inesperado: {str(e)}"}

def calcular_preco_teto_bazin(info: dict):
    """[MODELO 3] Calcula o Preço-Teto de Bazin, usando a média dos dividendos dos últimos 5 anos."""
    try:
        ticker = info.get('symbol')
        dividendos_hist = info.get('dividendos')
        preco_atual = info.get('currentPrice') or info.get('regularMarketPrice')

        if dividendos_hist is None or (hasattr(dividendos_hist, 'empty') and dividendos_hist.empty):
            return {"erro": f"O modelo de Bazin não se aplica. A empresa '{ticker}' não tem histórico de dividendos."}

        # Garante que os datetimes sejam timezone-naive para evitar erros de comparação.
        # Faz uma cópia para não modificar o objeto original em cache.
        dividendos_hist_naive = dividendos_hist.copy()
        if dividendos_hist_naive.index.tz is not None:
            dividendos_hist_naive.index = dividendos_hist_naive.index.tz_localize(None)

        # Calcula a média dos dividendos dos últimos 5 anos
        hoje = pd.to_datetime('today').normalize() # .normalize() zera a hora e mantém naive
        cinco_anos_atras = hoje - pd.DateOffset(years=5)
        
        dividendos_periodo = dividendos_hist_naive[dividendos_hist_naive.index >= cinco_anos_atras]
        
        if len(dividendos_periodo) == 0:
            return {"erro": f"Não há dividendos suficientes nos últimos 5 anos para '{ticker}'."}
        
        dividendo_medio_anual = dividendos_periodo.sum() / 5
        dividend_yield_desejado = 0.06  # 6% ao ano
        preco_teto = dividendo_medio_anual / dividend_yield_desejado
        
        resultado = {
            "ticker": ticker,
            "modelo": "Preço-Teto de Bazin",
            "valor_calculado": preco_teto,
            "preco_atual": preco_atual,
            "dividendo_medio_anual": dividendo_medio_anual,
            "dividend_yield_desejado_%": dividend_yield_desejado * 100
        }
        
        margem_seguranca = ((preco_teto - preco_atual) / preco_atual) * 100
        resultado["margem_seguranca_%"] = margem_seguranca
        
        return resultado
        
    except Exception as e:
        logger.error(f"Erro em Preço-Teto Bazin {ticker}: {e}")


def calcular_preco_teto_fii(info: dict, dy_desejado: float):
    """[MODELO 4] Calcula o Preço-Teto para FIIs com base no DY desejado."""
    try:
        ticker = info.get('symbol')
        preco_atual = info.get('currentPrice') or info.get('regularMarketPrice')
        
        # yfinance's trailingAnnualDividendRate is the sum of dividends over the past 12 months.
        dividendo_anual = info.get('trailingAnnualDividendRate')

        if dividendo_anual is None or dividendo_anual <= 0:
            return {"erro": f"Não foi possível encontrar o dividendo anualizado para '{ticker}'. O modelo não pode ser aplicado."}
        
        if dy_desejado <= 0:
            return {"erro": "O Dividend Yield desejado deve ser maior que zero."}

        preco_teto = dividendo_anual / (dy_desejado / 100.0)

        resultado = {
            "ticker": ticker, "modelo": "Preço-Teto por DY", "valor_calculado": preco_teto,
            "preco_atual": preco_atual, "dividendo_anual_pago": dividendo_anual, "dy_desejado_%": dy_desejado
        }

        margem_seguranca = ((preco_teto - preco_atual) / preco_atual) * 100
        resultado["margem_seguranca_%"] = margem_seguranca
        return resultado
    except (KeyError, ValueError, TypeError, ZeroDivisionError) as e:
        return {"erro": f"Erro nos dados: {str(e)}"}
    except Exception as e:
        return {"erro": f"Erro inesperado: {str(e)}"}

def calcular_yield_on_cost(info: dict, preco_compra: float):
    """[MODELO 5] Calcula o Yield on Cost baseado no preço de compra original."""
    try:
        ticker = info.get('symbol')
        preco_atual = info.get('currentPrice') or info.get('regularMarketPrice')
        dividendo_anual = info.get('trailingAnnualDividendRate')

        if dividendo_anual is None or dividendo_anual <= 0:
            return {"erro": f"Não foi possível encontrar o dividendo anualizado para '{ticker}'. O YoC não pode ser calculado."}
        
        if preco_compra <= 0:
            return {"erro": "O preço de compra deve ser maior que zero."}

        # YoC = (Dividendo Anual Atual / Preço de Compra Original) * 100
        yield_on_cost = (dividendo_anual / preco_compra) * 100
        
        # DY atual para comparação
        dy_atual = (dividendo_anual / preco_atual) * 100 if preco_atual > 0 else 0
        
        # Crescimento dos dividendos em relação ao investimento original
        crescimento_dividendos = yield_on_cost - dy_atual

        resultado = {
            "ticker": ticker,
            "modelo": "Yield on Cost (YoC)",
            "valor_calculado": yield_on_cost,
            "preco_compra_original": preco_compra,
            "preco_atual": preco_atual,
            "dividendo_anual_atual": dividendo_anual,
            "dy_atual_%": dy_atual,
            "crescimento_dividendos_%": crescimento_dividendos
        }

        return resultado
    except (KeyError, ValueError, TypeError, ZeroDivisionError) as e:
        return {"erro": f"Erro nos dados: {str(e)}"}
    except Exception as e:
        return {"erro": f"Erro inesperado: {str(e)}"}

@st.cache_resource(ttl=3600) # Cache o objeto Ticker por 1 hora
def _get_yf_ticker_resource(ticker: str):
    """
    Cria e armazena em cache um objeto yfinance Ticker.
    Este objeto é um recurso e será reutilizado.
    """
    return yf.Ticker(ticker)

@st.cache_data(ttl=3600) # Cache de 1 hora
def obter_dados_acao(ticker: str):
    """
    Busca e valida os dados de uma ação usando a biblioteca yfinance.
    """
    try:
        ticker_obj = yf.Ticker(ticker)
        ticker_obj = _get_yf_ticker_resource(ticker) # Obtenha o recurso Ticker cacheado
        # A chamada .info é a principal. Se falhar, o ticker provavelmente não existe.
        info = ticker_obj.info
        # Validação: um ticker válido deve retornar um dicionário de informações com um preço.
        if not info or (info.get('currentPrice') is None and info.get('regularMarketPrice') is None):
             return {"erro": f"Não foi possível encontrar dados para o ticker '{ticker}'. Verifique se o ticker está correto ou se há dados de preço disponíveis."}

        # Busca os outros dados necessários
        historico_precos = ticker_obj.history(period="max")
        dividendos = ticker_obj.dividends
        balance_sheet = ticker_obj.balance_sheet
        financials = ticker_obj.financials

        # Ensure these are DataFrames and not empty before storing
        if not isinstance(balance_sheet, pd.DataFrame) or balance_sheet.empty:
            balance_sheet = pd.DataFrame()
        if not isinstance(financials, pd.DataFrame) or financials.empty:
            financials = pd.DataFrame()


        # Estrutura os dados no formato esperado pelo resto da aplicação
        dados = {
            'symbol': info.get('symbol'),
            'longName': info.get('longName') or info.get('shortName'),
            'quoteType': info.get('quoteType'),
            'currentPrice': info.get('currentPrice') or info.get('regularMarketPrice'),
            'trailingEps': info.get('trailingEps'),
            'bookValue': info.get('bookValue'),
            'dividendYield': info.get('dividendYield'),
            'trailingAnnualDividendRate': info.get('trailingAnnualDividendRate'),
            'trailingPE': info.get('trailingPE'),
            'priceToBook': info.get('priceToBook'),
            'returnOnEquity': info.get('returnOnEquity'),
            'enterpriseValue': info.get('enterpriseValue'),
            'ebitda': info.get('ebitda'),
            'historico_precos': historico_precos.rename(columns={'Close': 'Close'}), # Garante nome da coluna
            'dividendos': dividendos.rename("Dividends"), # Garante nome da série
            'balance_sheet': balance_sheet,
            'quarterly_balance_sheet': ticker_obj.quarterly_balance_sheet, # Adicionado para dados trimestrais
            'financials': financials,
            'quarterly_financials': ticker_obj.quarterly_financials, # Adicionado para dados trimestrais
        }
        return dados

    except (ConnectionError, TimeoutError) as e:
        logger.error(f"Erro de conexão ao buscar dados para {ticker}: {e}")
        return {"erro": "Erro de conexão. Verifique sua internet e tente novamente."}
    except (KeyError, ValueError, TypeError) as e:
        logger.error(f"Erro nos dados para {ticker}: {e}")
        return {"erro": f"Erro nos dados do ticker: {str(e)}"}
    except Exception as e:
        logger.error(f"Erro inesperado ao obter dados para {ticker}: {e}")
        return {"erro": f"Erro inesperado: {str(e)}"}

def analise_saude_financeira(dados_acao: dict):
    """Calcula um score de saúde financeira para a empresa."""
    score, max_score, justificativas = 0, 100, []

    # 1. Lucratividade (até 30 pontos)
    roe = dados_acao.get('returnOnEquity')
    if roe is not None:
        if roe > 0.20: score += 30; justificativas.append(f"✅ ROE Excelente ({roe:.1%})")
        elif roe > 0.10: score += 15; justificativas.append(f"✅ ROE Bom ({roe:.1%})")
        else: justificativas.append(f"⚠️ ROE baixo ou negativo ({roe:.1%})")
    else: justificativas.append("⚪ ROE não disponível")

    # 2. Endividamento (até 30 pontos)
    debt_to_equity = dados_acao.get('debtToEquity')
    if debt_to_equity is not None:
        if debt_to_equity < 0.5: score += 30; justificativas.append(f"✅ Dívida/PL Baixa ({debt_to_equity:.2f})")
        elif debt_to_equity < 1.0: score += 15; justificativas.append(f"✅ Dívida/PL Controlada ({debt_to_equity:.2f})")
        else: justificativas.append(f"⚠️ Dívida/PL Alta ({debt_to_equity:.2f})")
    else: justificativas.append("⚪ Dívida/PL não disponível")

    # 3. Valuation (até 20 pontos)
    pe = dados_acao.get('trailingPE')
    if pe is not None and pe > 0:
        if pe < 15: score += 20; justificativas.append(f"✅ P/L atrativo ({pe:.2f})")
        elif pe < 25: score += 10; justificativas.append(f"✅ P/L razoável ({pe:.2f})")
        else: justificativas.append(f"⚠️ P/L elevado ({pe:.2f})")
    else: justificativas.append("⚪ P/L não disponível ou negativo")

    # 4. Dividendos (até 20 pontos)
    dy = dados_acao.get('dividendYield')
    if dy is not None and dy > 0:
        if dy > 0.05: score += 20; justificativas.append(f"✅ Dividend Yield alto ({dy:.1%})")
        elif dy > 0.02: score += 10; justificativas.append(f"✅ Paga dividendos ({dy:.1%})")
    else: justificativas.append("⚪ Não paga dividendos ou dado indisponível")

    score_final = int((score / max_score) * 100)
    if score_final >= 75: nivel, cor = "Excelente", "green"
    elif score_final >= 50: nivel, cor = "Boa", "blue"
    elif score_final >= 25: nivel, cor = "Regular", "orange"
    else: nivel, cor = "Fraca", "red"
    return {"score": score_final, "nivel": nivel, "cor": cor, "justificativas": justificativas}

@st.cache_data(ttl=3600)
def obter_comparacao_setor(ticker_principal, setor):
    """Busca dados de concorrentes do mesmo setor para comparação."""
    concorrentes_map = {
        'Financial Services': ['ITUB4.SA', 'BBDC4.SA', 'SANB11.SA', 'BBAS3.SA'],
        'Basic Materials': ['VALE3.SA', 'GGBR4.SA', 'CSNA3.SA', 'SUZB3.SA'],
        'Energy': ['PETR4.SA', 'PRIO3.SA', 'UGPA3.SA', 'RRRP3.SA'],
        'Utilities': ['ELET3.SA', 'CMIG4.SA', 'CPLE6.SA', 'SBSP3.SA'],
        'Technology': ['AAPL', 'MSFT', 'GOOGL', 'NVDA'],
        'Consumer Cyclical': ['MGLU3.SA', 'VVAR3.SA', 'LREN3.SA', 'AMZN']
    }
    if setor not in concorrentes_map:
        return pd.DataFrame(), "Setor não mapeado para comparação."

    tickers_para_buscar = [t for t in concorrentes_map[setor] if t != ticker_principal][:3]
    tickers_para_buscar.insert(0, ticker_principal)

    dados_comparativos = []
    for ticker in tickers_para_buscar:
        try:
            info = obter_dados_acao(ticker)
            if "erro" not in info:
                dados_comparativos.append({
                    'Ticker': ticker.replace('.SA', ''),
                    'P/L': info.get('trailingPE'),
                    'P/VP': info.get('priceToBook'),
                    'DY (%)': (info.get('dividendYield') or 0) * 100,
                    'ROE (%)': (info.get('returnOnEquity') or 0) * 100,
                    'Dív/PL': info.get('debtToEquity')
                })
        except Exception: continue

    if not dados_comparativos:
        return pd.DataFrame(), "Não foi possível obter dados dos concorrentes."

    df = pd.DataFrame(dados_comparativos).set_index('Ticker')
    return df.round(2), None

def exibir_resultados_comparativos(resultados: list):
    """Exibe os resultados dos diferentes modelos em colunas para comparação."""
    st.subheader("Painel de Análise Comparativa")
    
    sucessos = [r for r in resultados if "erro" not in r]
    erros = [r for r in resultados if "erro" in r]

    if not sucessos:
        st.error("Nenhum modelo pôde ser aplicado com sucesso para este ticker.")
    else:
        cols = st.columns(len(sucessos))
        for i, res in enumerate(sucessos):
            with cols[i]:
                st.subheader(res['modelo'])
                if res['modelo'] == "Yield on Cost (YoC)":
                    st.metric(
                        label="Yield on Cost",
                        value=f"{res['valor_calculado']:.2f}%",
                        delta=f"{res['crescimento_dividendos_%']:+.2f}% vs DY Atual",
                        delta_color="normal"
                    )
                    st.metric(label="DY Atual", value=f"{res['dy_atual_%']:.2f}%")
                else:
                    st.metric(
                        label="Valor Calculado",
                        value=formatar_real(res['valor_calculado']),
                        delta=f"{res['margem_seguranca_%']:.2f}% vs Preço Atual",
                        delta_color="normal"
                    )
                    st.metric(label="Preço Atual", value=formatar_real(res['preco_atual']))
                
                with st.expander("Detalhes"):
                    details_to_show = res.copy()
                    for key in ['ticker', 'modelo', 'valor_calculado', 'preco_atual', 'margem_seguranca_%', 'erro']:
                        details_to_show.pop(key, None)

                    if not details_to_show:
                        st.text("Nenhum detalhe adicional para este modelo.")
                    
                    for chave, valor in details_to_show.items():
                        label = chave.replace('_', ' ').replace('%', '').title()
                        if chave.endswith("_%"):
                            st.markdown(f"**{label}:** `{valor:.2f}%`")
                        elif isinstance(valor, float) and 'preco' in chave.lower():
                            st.markdown(f"**{label}:** `{formatar_real(valor)}`")
                        elif isinstance(valor, float) and 'dividendo' in chave.lower():
                            st.markdown(f"**{label}:** `{formatar_real(valor)}`")
                        elif isinstance(valor, float):
                            st.markdown(f"**{label}:** `{valor:.2f}`")
                        else:
                            st.markdown(f"**{label}:** `{valor}`")

    for erro in erros:
        st.warning(f"**Modelo {erro.get('modelo', '')} não aplicável:** {erro['erro']}")

def exibir_indicadores_chave(dados_acao: dict):
    """Exibe um painel com os principais indicadores fundamentalistas."""
    st.subheader("Indicadores Fundamentais")

    def get_financial_metric(dataframe, key):
        if dataframe is None or dataframe.empty or key not in dataframe.index:
            return None
        value = dataframe.loc[key, dataframe.columns[0]]
        return value if pd.notna(value) else None

    balance_sheet = dados_acao.get('balance_sheet')
    financials = dados_acao.get('financials')
    dy = dados_acao.get('dividendYield')
    total_debt = get_financial_metric(balance_sheet, 'Total Liab')
    total_equity = get_financial_metric(balance_sheet, 'Total Stockholder Equity')
    debt_to_equity_calculado = None
    if total_debt is not None and total_equity is not None and total_equity > 0:
        debt_to_equity_calculado = total_debt / total_equity

    net_income = get_financial_metric(financials, 'Net Income')
    roe_calculado = None
    if net_income is not None and total_equity is not None and total_equity > 0:
        roe_calculado = net_income / total_equity

    enterprise_value = dados_acao.get('enterpriseValue')
    ebitda = dados_acao.get('ebitda')
    ev_ebitda_calculado = None
    if enterprise_value is not None and ebitda is not None and ebitda > 0:
        ev_ebitda_calculado = enterprise_value / ebitda

    indicadores = {
        "P/L (Preço/Lucro)": dados_acao.get('trailingPE'),
        "P/VP (Preço/Valor Pat.)": dados_acao.get('priceToBook'),
        "Dividend Yield": dy,
        "ROE (Retorno/Pat. Líq.)": roe_calculado,
        "Dív. Bruta/Patrimônio": debt_to_equity_calculado,
        "EV/EBITDA": ev_ebitda_calculado
    }

    indicadores_validos = {k: v for k, v in indicadores.items() if pd.notna(v)}

    if not indicadores_validos:
        st.info("Não há indicadores fundamentalistas disponíveis para este ticker.")
        return

    cols = st.columns(len(indicadores_validos))
    for i, (nome, valor) in enumerate(indicadores_validos.items()):
        with cols[i]:
            if "Yield" in nome:
                # O Dividend Yield já vem em formato decimal (ex: 0.0345 para 3.45%)
                # Não precisamos multiplicar por 100 novamente
                st.metric(label=nome, value=f"{valor:.2f}%")
            elif "ROE" in nome:
                st.metric(label=nome, value=f"{valor*100:.2f}%")
            else:
                st.metric(label=nome, value=f"{valor:.2f}")

def exibir_grafico_precos_interativo(historico_completo: pd.DataFrame, ticker_symbol: str):
    """Exibe um gráfico de preços com seletor de período, usando dados já carregados."""
    display_ticker = ticker_symbol.replace(".SA", "")
    st.subheader(f"Histórico de Preços - {display_ticker}")
    
    periodos = ["1M", "6M", "1A", "5A", "Máx"]
    periodo_selecionado = st.radio("Selecione o Período:", periodos, horizontal=True, index=2, key=f"periodo_{ticker_symbol}")
    
    if historico_completo.empty:
        st.warning("Não há dados de histórico de preços para exibir.")
        return

    hoje = pd.to_datetime('today').tz_localize(None)
    historico_completo.index = historico_completo.index.tz_localize(None)

    if periodo_selecionado == "1M":
        historico_filtrado = historico_completo[historico_completo.index > hoje - pd.DateOffset(months=1)]
    elif periodo_selecionado == "6M":
        historico_filtrado = historico_completo[historico_completo.index > hoje - pd.DateOffset(months=6)]
    elif periodo_selecionado == "1A":
        historico_filtrado = historico_completo[historico_completo.index > hoje - pd.DateOffset(years=1)]
    elif periodo_selecionado == "5A":
        historico_filtrado = historico_completo[historico_completo.index > hoje - pd.DateOffset(years=5)]
    else: # "Máx"
        historico_filtrado = historico_completo
        
    st.line_chart(historico_filtrado['Close'])

def exibir_grafico_dividendos(dados_acao: dict):
    """Exibe um gráfico com o histórico de dividendos, se houver."""
    dividendos = dados_acao.get('dividendos')
    ticker_symbol = dados_acao.get('symbol', '')
    if dividendos is not None and not dividendos.empty:
        display_ticker = ticker_symbol.replace(".SA", "")
        st.subheader(f"Histórico de Dividendos - {display_ticker}")
        st.bar_chart(dividendos)

@st.cache_data(ttl=900) # Cache de 15 minutos para dados mais voláteis
def obter_analise_tecnica_tradingview(ticker: str):
    """Obtém a análise técnica resumida do TradingView."""
    try:
        # O TradingView para ativos brasileiros não usa '.SA' e precisa da exchange
        symbol = ticker.replace('.SA', '')
        exchange = "BMFBOVESPA"
        screener = "brazil"

        # Para tickers não brasileiros, a lógica pode precisar de ajuste (ex: EUA)
        if not ticker.endswith('.SA'):
            exchange = "NASDAQ" # Pode ser 'NYSE', 'AMEX', etc.
            screener = "america"

        handler = TA_Handler(
            symbol=symbol,
            screener=screener,
            exchange=exchange,
            interval=Interval.INTERVAL_1_DAY # Análise diária
        )
        
        analysis = handler.get_analysis()
        return {
            "recomendacao": analysis.summary.get('RECOMMENDATION'),
            "contadores": analysis.summary
        }
    except Exception as e:
        return {"erro": "Dados indisponíveis no momento, tente novamente mais tarde."}

@st.cache_data(ttl=3600) # Cache for 1 hour
def filtrar_acoes_por_criterios_teva():
    """
    Busca e filtra ações brasileiras com base nos critérios de elegibilidade
    do índice Teva Ações Fundamentos.
    """
    eligible_stocks = []
    exclusion_reasons = {} # To store reasons why a stock was excluded

    # Lista de tickers a serem considerados, baseada na composição do AUVG11, em ordem.
    brazilian_tickers_to_check = [
        "ITUB4.SA", "BBDC4.SA", "SBSP3.SA", "B3SA3.SA", "ITSA4.SA", "WEGE3.SA",
        "BBAS3.SA", "ABEV3.SA", "BPAC11.SA", "PRIO3.SA", "BBSE3.SA", "TOTS3.SA",
        "BBDC3.SA", "CMIG4.SA", "TIMS3.SA", "ITUB3.SA", "EGIE3.SA", "ISAE4.SA",
        "CMIN3.SA", "CPFE3.SA", "SAPR11.SA", "CXSE3.SA", "CYRE3.SA", "POMO4.SA",
        "CSMG3.SA", "DIRR3.SA", "CURY3.SA", "ODPV3.SA", "UNIP6.SA", "FRAS3.SA",
        "INTB3.SA", "ABCB4.SA", "LEVE3.SA", "SAPR4.SA"
    ]

    excluded_sectors = ["Retail", "Consumer Cyclical", "Consumer Defensive", "Restaurants", "Food & Beverage", "Airlines", "Transportation", "Travel Services"]

    today = datetime.now()
    
    for ticker in brazilian_tickers_to_check:
        reasons_for_exclusion_this_ticker = []
        try:
            dados_acao = obter_dados_acao(ticker)
            if "erro" in dados_acao:
                reasons_for_exclusion_this_ticker.append(f"Erro ao obter dados: {dados_acao['erro']}")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            info = dados_acao
            history_df = dados_acao['historico_precos']
            financials_annual = dados_acao['financials']
            balance_sheet_annual = dados_acao['balance_sheet']

            # --- CRITÉRIOS DE ELEGIBILIDADE ---

            # 1. TIPOS DE ATIVOS E LIQUIDEZ
            # 1.1 Listada por ao menos 5 anos (using pd.DateOffset for precision)
            if history_df.empty or history_df.index.min() > (today - pd.DateOffset(years=5)):
                reasons_for_exclusion_this_ticker.append("Não listada por 5 anos.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # 1.2 Volume mensal de negociação > R$ 100mm nos últimos 2 meses
            # 1.3 Negociação em 100% dos dias de negociação no mês anterior
            
            # Ensure history_df index is timezone-naive for comparison
            # This check is already done in obter_dados_acao for history_df, but good to re-confirm
            # Get data for the last 3 months to ensure we have 2 full months
            end_date_liquidez = today.date() # Use date only for comparison
            start_date_liquidez = (today - pd.DateOffset(months=3)).date() # ~3 months
            
            # Ensure history_df index is timezone-naive for comparison
            if history_df.index.tz is not None:
                history_df.index = history_df.index.tz_localize(None)

            recent_history = history_df[(history_df.index.date >= start_date_liquidez) & (history_df.index.date <= end_date_liquidez)]
            
            if recent_history.empty:
                reasons_for_exclusion_this_ticker.append("Histórico recente vazio para liquidez.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # Calculate daily traded value
            recent_history['TradedValue'] = recent_history['Volume'] * recent_history['Close']

            # Check for 100% trading days in the last full month
            last_full_month_end = (today.replace(day=1) - pd.DateOffset(days=1)).date()
            last_full_month_start = last_full_month_end.replace(day=1) # Start of the month
            
            trading_days_in_month = pd.bdate_range(start=last_full_month_start, end=last_full_month_end)
            actual_trading_days = recent_history[(recent_history.index.date >= last_full_month_start) & (recent_history.index.date <= last_full_month_end)].index.normalize().unique()
            
            if len(actual_trading_days) < len(trading_days_in_month):
                reasons_for_exclusion_this_ticker.append("Não negociou em 100% dos dias do último mês.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # Check monthly volume for the last two full months
            # Get the last two full months
            second_last_month_end = last_full_month_start - pd.DateOffset(days=1)
            second_last_month_start = second_last_month_end.replace(day=1)

            monthly_volumes = {}
            for month_start, month_end in [(last_full_month_start, last_full_month_end), (second_last_month_start, second_last_month_end)]:
                month_data = recent_history[(recent_history.index.date >= month_start) & (recent_history.index.date <= month_end)]
                if not month_data.empty:
                    # Ensure 'TradedValue' column exists before summing
                    if 'TradedValue' in month_data.columns:
                        monthly_volumes[month_start.strftime('%Y-%m')] = month_data['TradedValue'].sum()
                    else:
                        monthly_volumes[month_start.strftime('%Y-%m')] = 0 # No traded value data
                else:
                    monthly_volumes[month_start.strftime('%Y-%m')] = 0

            if len(monthly_volumes) < 2 or any(vol < 100_000_000 for vol in monthly_volumes.values()):
                reasons_for_exclusion_this_ticker.append("Volume mensal insuficiente nos últimos 2 meses.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # 2. CAPITALIZAÇÃO DE MERCADO E FREE FLOAT
            market_cap = info.get('marketCap')
            float_shares = info.get('floatShares')
            shares_outstanding = info.get('sharesOutstanding')
            
            if market_cap is None or market_cap < 3_000_000_000:
                reasons_for_exclusion_this_ticker.append("Capitalização de mercado inferior a R$ 3bi.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue
            
            # Common issue with yfinance data for non-US stocks
            if float_shares is None or shares_outstanding is None or shares_outstanding == 0 or pd.isna(float_shares) or pd.isna(shares_outstanding):
                reasons_for_exclusion_this_ticker.append("Dados de free float ausentes ou inválidos.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            free_float_percent = (float_shares / shares_outstanding) * 100
            if free_float_percent < 15:
                reasons_for_exclusion_this_ticker.append("Free float inferior a 15%.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # 3. CLASSIFICAÇÃO SETORIAL
            sector = info.get('sector')
            if sector and any(ex_sector in sector for ex_sector in excluded_sectors):
                reasons_for_exclusion_this_ticker.append(f"Setor excluído: {sector}.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # 4. QUALIDADE (Não implementável via yfinance de forma confiável)
            # "São inelegíveis empresas inadimplentes da entrega dos informes periódicos regulatórios.
            # Também são inelegíveis empresas em recuperação judicial ou extrajudicial."
            # This requires specific data feeds not available via yfinance. Skipping this check.
            # reasons_for_exclusion_this_ticker.append("Critério de Qualidade (Regulatório/Recuperação Judicial) não verificável via yfinance.")

            # 5. FUNDAMENTOS
            # 5.1 Lucro Líquido positivo nos 5 anos anteriores
            if financials_annual.empty or financials_annual.index.empty or 'Net Income' not in financials_annual.index:
                reasons_for_exclusion_this_ticker.append("Dados financeiros anuais ausentes ou sem Lucro Líquido.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue
            
            net_income_series = financials_annual.loc['Net Income']
            # Ensure net_income_series is a Series of values, not a DataFrame or single value
            if isinstance(net_income_series, pd.DataFrame):
                if not net_income_series.empty:
                    net_income_series = net_income_series.iloc[0] # Assuming it's a single row DataFrame
                else:
                    reasons_for_exclusion_this_ticker.append("Lucro Líquido anual vazio após seleção.")
                    exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                    continue
            elif not isinstance(net_income_series, pd.Series): # If it's a single value, convert to Series
                net_income_series = pd.Series([net_income_series])

            net_income_5y = net_income_series.head(5) # Get last 5 annual net incomes
            
            if net_income_5y.empty or net_income_5y.isna().any() or (net_income_5y <= 0).any():
                reasons_for_exclusion_this_ticker.append("Lucro Líquido não positivo nos últimos 5 anos ou dados ausentes.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # 5.2 Endividamento Líquido / EBIT < 3x (não para Bancos e Seguradoras)
            is_bank_or_insurance = (sector and ("Financial Services" in sector or "Banks" in sector or "Insurance" in sector))
            
            if not is_bank_or_insurance:
                total_debt = None
                if 'Total Debt' in balance_sheet_annual.index and not balance_sheet_annual.empty:
                    series = balance_sheet_annual.loc['Total Debt']
                    if not series.empty:
                        total_debt = series.iloc[0]

                cash_equivalents = None
                if 'Cash And Cash Equivalents' in balance_sheet_annual.index and not balance_sheet_annual.empty:
                    series = balance_sheet_annual.loc['Cash And Cash Equivalents']
                    if not series.empty:
                        cash_equivalents = series.iloc[0]

                ebit = None
                if 'EBIT' in financials_annual.index and not financials_annual.empty:
                    series = financials_annual.loc['EBIT']
                    if not series.empty:
                        ebit = series.iloc[0]

                if total_debt is None or cash_equivalents is None or ebit is None or ebit <= 0:
                    reasons_for_exclusion_this_ticker.append("Dados para Endividamento Líquido/EBIT ausentes ou EBIT negativo.")
                    exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                    continue
                
                net_debt = total_debt - cash_equivalents
                if net_debt / ebit >= 3:
                    reasons_for_exclusion_this_ticker.append("Endividamento Líquido/EBIT >= 3x.")
                    exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                    continue

            # 5.3 ROE > 10%
            # Using LTM ROE from info, if available. Otherwise, calculate from annual.
            roe = info.get('returnOnEquity') # This is often LTM ROE
            if roe is None:
                net_income_ltm = info.get('netIncomeToCommon') # LTM Net Income (from info)
                total_equity = None
                if 'Total Stockholder Equity' in balance_sheet_annual.index and not balance_sheet_annual.empty:
                    series = balance_sheet_annual.loc['Total Stockholder Equity']
                    if not series.empty:
                        total_equity = series.iloc[0]

                if net_income_ltm is not None and total_equity is not None and total_equity > 0:
                    roe = net_income_ltm / total_equity
                
            if roe is None or pd.isna(roe) or roe < 0.10: # 10% (Added pd.isna check)
                reasons_for_exclusion_this_ticker.append("ROE inferior a 10% ou dados ausentes.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # 5.4 Margem Líquida > 8%
            net_income_ltm = info.get('netIncomeToCommon')
            total_revenue_ltm = info.get('totalRevenue')
            
            if pd.isna(net_income_ltm) or pd.isna(total_revenue_ltm) or total_revenue_ltm <= 0:
                reasons_for_exclusion_this_ticker.append("Dados para Margem Líquida ausentes ou Receita Líquida negativa.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue
            
            net_margin = net_income_ltm / total_revenue_ltm
            if net_margin < 0.08: # 8%
                reasons_for_exclusion_this_ticker.append("Margem Líquida inferior a 8%.")
                exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
                continue

            # If all criteria pass
            eligible_stocks.append({
                "ticker": ticker,
                "longName": info.get('longName') or ticker.replace('.SA', ''),
                "currentPrice": info.get('currentPrice') or info.get('regularMarketPrice'),
                "marketCap": market_cap,
                "freeFloatPercent": free_float_percent,
                "sector": sector,
                "netIncome5Y": net_income_5y.tolist(), # Ensure it's a list for display
                "roe": roe,
                "netMargin": net_margin
            })

        except Exception as e:
            reasons_for_exclusion_this_ticker.append(f"Erro inesperado durante a análise: {e}")
            exclusion_reasons[ticker] = reasons_for_exclusion_this_ticker
            continue
            
    # A ordenação por capitalização de mercado foi removida para manter a ordem da lista original.
    # eligible_stocks.sort(key=lambda x: x.get('marketCap', 0), reverse=True)
    return eligible_stocks, exclusion_reasons # Return both the list and the reasons

def iniciar_analise():
    """Pega o valor do widget de input, valida e o define como o ticker a ser analisado."""
    ticker_input = st.session_state.get("ticker_input_key", "").strip().upper()
    
    st.session_state.ticker_analisado = ""
    st.session_state.ticker_foi_ajustado = False
    if 'input_error' in st.session_state:
        del st.session_state.input_error

    ticker_para_analise = ticker_input
    if ticker_input:
        if ticker_input[-1].isdigit() and '.' not in ticker_input:
            ticker_para_analise = f"{ticker_input}.SA"
            st.session_state.ticker_foi_ajustado = True

    st.session_state.ticker_analisado = ticker_para_analise

# --- Funções de Usuário ---
USERS_FILE = "usuarios.csv"
def salvar_usuario(email, senha, nome, data_nascimento):
    """Salva um novo usuário no banco de dados de forma segura."""
    if not DATABASE_AVAILABLE:
        st.error("Banco de dados indisponível.")
        return False
    
    # A nova função create_user agora lida com a verificação de e-mail existente
    # e retorna o ID do usuário se for bem-sucedida, ou None se falhar.
    user_id = db_manager.create_user(email, senha, nome, data_nascimento)
    
    if user_id:
        # Opcional: Log de auditoria, se você tiver essa função
        # db_manager.log_audit(user_id, "CREATE_USER", "usuarios", ip_address=st.session_state.get('client_ip'))
        return True
    else:
        # A falha pode ser por e-mail duplicado ou outro erro de DB
        # A mensagem de "e-mail já cadastrado" será tratada na página de criação de conta
        return False

def autenticar_usuario(email, senha):
    """Autentica um usuário comparando a senha com o hash no banco de dados."""
    print("--- Tentando autenticar ---")
    print(f"E-mail recebido: {email}")

    if not DATABASE_AVAILABLE:
        st.error("Banco de dados indisponível.")
        return False

    user_data = db_manager.get_user_by_email(email)
    if not user_data:
        print("Usuário NÃO encontrado no banco de dados.")
        return False
    
    print("Usuário encontrado no banco de dados.")
    
    try:
        # Pega a senha hash do banco de dados
        senha_hash_salva = user_data['senha_hash']
        print(f"Hash salvo no banco: {senha_hash_salva}")
        
        # Codifica a senha digitada e o hash salvo para bytes, como o bcrypt espera
        senha_digitada_bytes = senha.encode('utf-8')
        senha_hash_salva_bytes = senha_hash_salva.encode('utf-8')
        
        print("Verificando a correspondência da senha...")
        # Compara as senhas
        if bcrypt.checkpw(senha_digitada_bytes, senha_hash_salva_bytes):
            print(">>> SUCESSO: Senha corresponde!")
            return True
        else:
            print(">>> FALHA: Senha NÃO corresponde.")
            return False
            
    except Exception as e:
        print(f"!!! ERRO durante a verificação da senha: {e}")
        return False

def obter_dados_usuario(email):
    """Obtém os dados de um usuário do banco de dados."""
    if not DATABASE_AVAILABLE:
        return None
    user_data = db_manager.get_user_by_email(email)
    return dict(user_data) if user_data else None

def enviar_email(destinatario, assunto, corpo):
    try:
        import os
        
        # Tenta pegar credenciais de diferentes fontes
        remetente = None
        senha_email = None
        
        # 1. Variáveis de ambiente
        remetente = os.getenv("SENDER_EMAIL")
        senha_email = os.getenv("SENDER_PASSWORD")
        
        # 2. Streamlit secrets
        if not remetente or not senha_email:
            try:
                remetente = st.secrets["email_credentials"]["sender_email"]
                senha_email = st.secrets["email_credentials"]["sender_password"]
            except:
                pass
        
        if not remetente or not senha_email:
            st.warning("⚠️ Credenciais de e-mail não configuradas. Configure em .streamlit/secrets.toml")
            return False, "Credenciais não configuradas"
        
        # Debug das credenciais (sem expor a senha)
        st.info(f"📧 Tentando enviar e-mail de {remetente} para {destinatario}...")
        
        # Valida formato do e-mail
        if '@' not in destinatario or '@' not in remetente:
            st.error("❌ Formato de e-mail inválido")
            return False, "Formato de e-mail inválido"
        
        msg = MIMEText(corpo, 'plain', 'utf-8')
        msg["Subject"] = assunto
        msg["From"] = remetente
        msg["To"] = destinatario

        # Configuração SMTP mais robusta
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
                server.set_debuglevel(0)  # Desabilita debug para produção
                server.login(remetente, senha_email)
                server.sendmail(remetente, destinatario, msg.as_string())
        except smtplib.SMTPAuthenticationError as auth_error:
            # Erro específico de autenticação
            if "Username and Password not accepted" in str(auth_error):
                st.error("❌ Credenciais inválidas. Verifique se a senha de app está correta.")
                return False, "Credenciais inválidas"
            else:
                st.error(f"❌ Erro de autenticação: {str(auth_error)}")
                return False, f"Erro de autenticação: {str(auth_error)}"
        
        st.success("✅ E-mail enviado com sucesso!")
        return True, None
        
    except smtplib.SMTPAuthenticationError:
        st.error("❌ Erro de autenticação. Verifique as credenciais de e-mail.")
        return False, "Erro de autenticação"
    except smtplib.SMTPException as e:
        st.error(f"❌ Erro SMTP: {str(e)}")
        return False, f"Erro SMTP: {str(e)}"
    except Exception as e:
        st.error(f"❌ Erro inesperado ao enviar e-mail: {str(e)}")
        return False, str(e)

def pagina_login():
    st.subheader("Login")
    
    # Aviso sobre conta de teste
    st.info("📝 **Conta de Teste Disponível:**\n\n📧 **E-mail:** teste@dinheirosmart.com\n\n🔑 **Senha:** teste123")
    
    with st.form("form_login"):
        email = st.text_input("E-mail", value="teste@dinheirosmart.com", key="login_email", autocomplete="email")
        senha = st.text_input("Senha", value="teste123", type="password", key="login_senha", autocomplete="current-password")
        submit = st.form_submit_button("Entrar", use_container_width=True)
        if submit:
            if autenticar_usuario(email, senha):
                dados_usuario = obter_dados_usuario(email)
                st.session_state.usuario_logado = dados_usuario
                st.rerun()
            else:
                st.error("E-mail ou senha incorretos.")

    if st.button("Criar nova conta"):
        st.session_state.auth_page = "criar_conta"
        st.rerun()
    if st.button("Esqueci minha senha"):
        st.session_state.auth_page = "recuperar_senha"
        st.rerun()

def pagina_criar_conta():
    st.subheader("Criar Nova Conta")
    with st.form("form_criar_conta", clear_on_submit=True):
        nome = st.text_input("Nome Completo", key="create_name")
        data_nascimento = st.date_input("Data de Nascimento", min_value=datetime(1920, 1, 1), max_value=datetime.now(), key="create_dob", format="DD/MM/YYYY")
        email = st.text_input("E-mail", key="create_email")
        senha = st.text_input("Senha", type="password", key="create_password")
        senha2 = st.text_input("Confirme a senha", type="password", key="create_confirm_password")
        submit = st.form_submit_button("Criar Conta", use_container_width=True)
        if submit:
            hoje = datetime.now().date()
            idade = hoje.year - data_nascimento.year - ((hoje.month, hoje.day) < (data_nascimento.month, data_nascimento.day))

            if not nome or not email or not senha:
                st.error("Preencha todos os campos.")
            elif idade < 18:
                st.error("Você deve ter 18 anos ou mais para criar uma conta.")
            elif senha != senha2:
                st.error("As senhas não coincidem.")
            elif salvar_usuario(email, senha, nome, data_nascimento):
                st.toast("Conta criada com sucesso! Faça seu login.", icon="✅")
                st.session_state.auth_page = "login"
                st.rerun()
            else:
                st.warning("Este e-mail já está cadastrado.")
    if st.button("Voltar para Login"):
        st.session_state.auth_page = "login"
        st.rerun()

def pagina_recuperar_senha():
    st.subheader("Recuperar Senha")
    email = st.text_input("Digite seu e-mail para recuperar a senha", key="recuperar_email")
    if st.button("Enviar E-mail de Recuperação", use_container_width=True):
        if not os.path.exists(USERS_FILE):
            st.error("Nenhuma conta cadastrada no sistema.")
            return
        df = pd.read_csv(USERS_FILE)
        if email in df["email"].values:
            # NUNCA envie a senha ou o hash por e-mail.
            corpo_email = "Olá,\n\nRecebemos uma solicitação de recuperação de senha para sua conta. Se foi você, por favor, tente fazer login novamente ou crie uma nova conta se necessário.\n\nPor motivos de segurança, nunca enviamos senhas por e-mail.\n\nAtenciosamente,\nSua Ferramenta de Análise Fundamentalista"
            sucesso, erro = enviar_email(destinatario=email, assunto="Recuperação de Senha - Análise Fundamentalista", corpo=corpo_email)
            if sucesso:
                st.success("Um e-mail com instruções foi enviado para sua caixa de entrada.")
            # A mensagem de erro já é tratada dentro de enviar_email, ou será a genérica.
        else:
            st.error("E-mail não encontrado em nossa base de dados.")
    if st.button("Voltar para Login"):
        st.session_state.auth_page = "login"
        st.rerun()

# --- Funções da Carteira ---
CARTEIRA_FILE = "carteira.csv"

def adicionar_ativo_carteira(carteira_id, ticker, quantidade, preco_compra, data_compra, tipo):
    """Adiciona um novo ativo ao banco de dados."""
    return db_manager.add_transaction(carteira_id, ticker, quantidade, preco_compra, data_compra, tipo)

def carregar_carteira_usuario(carteira_id):
    """Carrega os ativos da carteira de um usuário específico do banco de dados."""
    return db_manager.get_carteira_transacoes(carteira_id)

def atualizar_ativo_carteira(transacao_id, ticker, quantidade, preco_compra, data_compra, tipo):
    """Atualiza uma transação existente no banco de dados."""
    return db_manager.update_transaction(transacao_id, ticker, quantidade, preco_compra, data_compra, tipo)

def remover_ativo_carteira(transacao_id):
    """Remove uma transação do banco de dados."""
    return db_manager.delete_transaction(transacao_id)

def criar_card_metrica_moderno(titulo, valor, icone, cor, delta=None, delta_cor="normal"):
    """Cria um card moderno e visual para exibir métricas no dashboard."""
    delta_html = ""
    if delta:
        cor_delta = "#28a745" if delta_cor == "normal" else "#dc3545" if delta_cor == "inverse" else "#6c757d"
        delta_html = f"<div style='font-size: 1rem; color: {cor_delta}; margin-top: 5px;'>{delta}</div>"
    
    return f"""
    <div style='
        background: linear-gradient(135deg, {cor}20, {cor}05);
        border-left: 5px solid {cor};
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.05);
        height: 150px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    '>
        <div>
            <span style='font-size: 1.5rem; margin-right: 10px;'>{icone}</span>
            <span style='color: #4A5568; font-size: 1rem; font-weight: 500;'>{titulo}</span>
        </div>
        <div>
            <div style='font-size: 2rem; font-weight: bold; color: {cor};'>{valor}</div>
            {delta_html}
        </div>
    </div>
    """

@st.cache_data(ttl=1800)
def calcular_metricas_avancadas_dashboard(posicao_atual_df, dados_carteira):
    """Calcula métricas avançadas para o dashboard, como ROI e DY médio."""
    if posicao_atual_df.empty: return {}
    
    metricas = {}
    if dados_carteira.get('total_investido', 0) > 0:
        roi = ((dados_carteira['valor_atual_total'] - dados_carteira['total_investido']) / dados_carteira['total_investido'])
        metricas['roi_total'] = roi
    
    dy_ponderado = 0
    valor_total_dy = 0
    setores = set()
    
    for _, row in posicao_atual_df.iterrows():
        try:
            info = obter_info_empresa(row['ticker'])
            dy = info.get('dividendYield', 0) or 0
            setor = info.get('sector', 'Outros')
            setores.add(setor)
            if dy > 0:
                dy_ponderado += dy * row['Valor Atual']
                valor_total_dy += row['Valor Atual']
        except: continue
    
    if valor_total_dy > 0:
        metricas['dy_medio'] = (dy_ponderado / valor_total_dy)
    
    metricas['num_setores'] = len(setores)
    return metricas

@st.cache_data(ttl=3600)
def criar_treemap_carteira(posicao_atual_df, color_metric='Valor Atual', color_scale='RdYlGn'):
    """Cria um gráfico Treemap da carteira, agrupado por setores, com mais opções de visualização."""
    if posicao_atual_df.empty:
        return None

    dados_treemap = []
    for _, row in posicao_atual_df.iterrows():
        try:
            info = obter_info_empresa(row['ticker'])
            setor = info.get('sector', 'Outros')
            
            # Adiciona mais métricas para o hover e coloração
            dados_treemap.append({
                'ticker': row['ticker'].replace('.SA', ''),
                'setor': setor,
                'valor': row['Valor Atual'],
                'dy': (info.get('dividendYield') or 0) * 100,
                'pl': info.get('trailingPE'),
                'pvp': info.get('priceToBook'),
                'roe': (info.get('returnOnEquity') or 0) * 100,
                'lucro_prejuizo': row.get('Lucro/Prejuízo', 0)
            })
        except Exception as e:
            logger.warning(f"Não foi possível obter dados para o treemap do ticker {row['ticker']}: {e}")
            dados_treemap.append({
                'ticker': row['ticker'].replace('.SA', ''),
                'setor': 'Outros',
                'valor': row['Valor Atual'],
                'dy': 0, 'pl': None, 'pvp': None, 'roe': 0,
                'lucro_prejuizo': row.get('Lucro/Prejuízo', 0)
            })

    if not dados_treemap:
        return None

    df_treemap = pd.DataFrame(dados_treemap)

    # Mapeia o nome da métrica para a coluna correspondente
    metric_map = {
        'Valor Atual': 'valor',
        'Dividend Yield (%)': 'dy',
        'P/L': 'pl',
        'P/VP': 'pvp',
        'ROE (%)': 'roe',
        'Lucro/Prejuízo': 'lucro_prejuizo'
    }
    color_column = metric_map.get(color_metric, 'valor')

    # Lida com valores nulos ou infinitos na coluna de cor
    df_treemap[color_column] = pd.to_numeric(df_treemap[color_column], errors='coerce').fillna(0)

    # Cria colunas de exibição para o tooltip para evitar 'NaN'
    df_treemap['pl_display'] = df_treemap['pl'].apply(lambda x: f'{x:.2f}' if pd.notna(x) else 'N/A')
    df_treemap['pvp_display'] = df_treemap['pvp'].apply(lambda x: f'{x:.2f}' if pd.notna(x) else 'N/A')

    fig = px.treemap(
        df_treemap,
        path=[px.Constant("Carteira"), 'setor', 'ticker'],
        values='valor',
        color=color_column,
        color_continuous_scale=color_scale,
        title=f"🌳 Distribuição da Carteira por Setor e Ativo (Cor por: {color_metric})",
        custom_data=['ticker', 'setor', 'valor', 'dy', 'pl_display', 'pvp_display', 'roe', 'lucro_prejuizo']
    )

    # Tooltip mais informativo
    fig.update_traces(
        hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br><br>" +
                      "<b>Posição:</b> %{customdata[2]:,.2f} BRL<br>" +
                      "<b>DY:</b> %{customdata[3]:.2f}%<br>" +
                      "<b>P/L:</b> %{customdata[4]}<br>" +
                      "<b>P/VP:</b> %{customdata[5]}<br>" +
                      "<b>ROE:</b> %{customdata[6]:.2f}%<br>" +
                      "<b>Lucro/Prejuízo:</b> %{customdata[7]:,.2f} BRL<extra></extra>"
    )

    fig.update_layout(
        height=600,
        title_font_size=20,
        font=dict(family="Arial, sans-serif", size=12, color="RebeccaPurple"),
        coloraxis_colorbar=dict(
            title=color_metric
        )
    )
    return fig

@st.cache_data(ttl=3600)
def criar_grafico_risco_retorno(posicao_atual_df):
    """Cria um gráfico de bolhas de Risco (Volatilidade) vs. Retorno."""
    if posicao_atual_df.empty: return None
    
    dados_grafico = []
    for _, row in posicao_atual_df.iterrows():
        try:
            hist = yf.Ticker(row['ticker']).history(period="1y")
            if hist.empty or len(hist) < 50: continue
            retornos = hist['Close'].pct_change().dropna()
            retorno_anual = (retornos.mean() * 252) * 100
            volatilidade = (retornos.std() * np.sqrt(252)) * 100
            dados_grafico.append({
                'ticker': row['ticker'].replace('.SA', ''), 'retorno': retorno_anual,
                'volatilidade': volatilidade, 'valor': row['Valor Atual']
            })
        except: continue
    
    if not dados_grafico: return None
    
    df_grafico = pd.DataFrame(dados_grafico)
    fig = px.scatter(
        df_grafico, x='volatilidade', y='retorno', size='valor', color='retorno',
        hover_name='ticker', title="⚖️ Risco (Volatilidade) vs. Retorno dos Ativos (1 Ano)",
        labels={'volatilidade': 'Volatilidade Anual (%)', 'retorno': 'Retorno Anual (%)'},
        color_continuous_scale='RdYlGn'
    )
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.add_vline(x=df_grafico['volatilidade'].mean(), line_dash="dash", line_color="gray", annotation_text="Média Vol.")
    fig.update_layout(height=500, title_font_size=18, showlegend=False)
    return fig

def verificar_alertas_inteligentes(posicao_atual_df, alocacao_ideal_df, dados_carteira):
    """Verifica a carteira em busca de alertas proativos."""
    alertas = []
    valor_total = dados_carteira.get('valor_atual_total', 0)
    if valor_total == 0: return []

    # Alerta de concentração
    concentracao_max = posicao_atual_df['Valor Atual'].max() / valor_total * 100
    if concentracao_max > 30:
        ticker_concentrado = posicao_atual_df.loc[posicao_atual_df['Valor Atual'].idxmax(), 'ticker']
        alertas.append(f"⚠️ **Atenção:** Alta concentração em **{ticker_concentrado.replace('.SA','')}** ({concentracao_max:.1f}% da carteira).")

    # Alerta de diversificação
    if len(posicao_atual_df) < 5:
        alertas.append(f"ℹ️ **Dica:** Sua carteira tem poucos ativos ({len(posicao_atual_df)}). Considere diversificar mais para reduzir riscos.")

    # Alerta de rebalanceamento
    if not alocacao_ideal_df.empty:
        desvio_total = 0
        for _, row in posicao_atual_df.iterrows():
            ideal_row = alocacao_ideal_df[alocacao_ideal_df['ticker'] == row['ticker']]
            if not ideal_row.empty:
                peso_ideal = ideal_row.iloc[0]['percentual_alvo']
                peso_atual = (row['Valor Atual'] / valor_total) * 100
                desvio_total += abs(peso_atual - peso_ideal)
        if desvio_total / 2 > 10: # Se o desvio total for maior que 10%
            alertas.append("⚖️ **Rebalanceamento:** Sua carteira parece estar desalinhada do seu alvo ideal. Considere rebalancear.")
    
    return alertas

@st.cache_data(ttl=3600)
def obter_noticias_mercado_geral():
    """Obtém notícias gerais de economia e mercado financeiro."""
    feeds = {
        'Economia Brasil': 'https://news.google.com/rss/search?q=economia+brasil&hl=pt-BR&gl=BR&ceid=BR:pt-419',
        'Bolsa de Valores': 'https://news.google.com/rss/search?q=ibovespa&hl=pt-BR&gl=BR&ceid=BR:pt-419'
    }
    noticias = []
    for categoria, url in feeds.items():
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:3]: # 3 notícias por categoria
                noticias.append({
                    'categoria': categoria, 'titulo': entry.title, 'link': entry.link,
                    'fonte': entry.get('source', {}).get('title', 'Google News')
                })
        except: continue
    return noticias

def criar_grafico_sparkline(historico_30d: pd.Series):
    """Cria um mini gráfico (sparkline) para a tendência de preços."""
    if historico_30d is None or historico_30d.empty or historico_30d.isna().all():
        return None
    
    import plotly.graph_objects as go
    
    # Define a cor da linha com base na tendência
    cor_linha = '#6c757d' # Cinza padrão para neutro
    cor_preenchimento = 'rgba(108, 117, 125, 0.2)' # Cinza com opacidade
    
    if len(historico_30d.dropna()) > 1:
        primeiro_valor = historico_30d.dropna().iloc[0]
        ultimo_valor = historico_30d.dropna().iloc[-1]
        if ultimo_valor > primeiro_valor:
            cor_linha = '#28a745' # Verde para alta
            cor_preenchimento = 'rgba(40, 167, 69, 0.2)' # Verde com opacidade
        elif ultimo_valor < primeiro_valor:
            cor_linha = '#dc3545' # Vermelho para baixa
            cor_preenchimento = 'rgba(220, 53, 69, 0.2)' # Vermelho com opacidade

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=historico_30d.index,
            y=historico_30d,
            mode='lines',
            line=dict(color=cor_linha, width=2),
            fill='tozeroy',
            fillcolor=cor_preenchimento
        )
    )
    fig.update_layout(
        height=60, margin=dict(l=0, r=0, t=2, b=2),
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        showlegend=False, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)'
    )
    return fig

@st.cache_data(ttl=86400)
def obter_info_empresa(ticker):
    """Obtém os dados de 'info' de uma empresa e os armazena em cache."""
    try:
        return yf.Ticker(ticker).info
    except Exception:
        return {}

@st.cache_data(ttl=3600)
def obter_noticias_ativos(tickers: list):
    """Busca notícias para uma lista de tickers usando o RSS do Google News."""
    noticias_por_ticker = {}
    for ticker in tickers:
        try:
            # Remove .SA para uma busca mais eficaz no Google News Brasil
            search_term = ticker.replace('.SA', '')
            rss_url = f"https://news.google.com/rss/search?q={search_term}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            
            feed = feedparser.parse(rss_url)
            
            if feed.entries:
                lista_noticias = []
                for entry in feed.entries[:3]: # Pega as 3 primeiras notícias
                    # Converte o 'published_parsed' (time.struct_time) para um timestamp Unix
                    published_timestamp = time.mktime(entry.published_parsed) if hasattr(entry, 'published_parsed') else None
                    
                    noticia = {
                        'title': entry.title,
                        'link': entry.link,
                        'publisher': entry.get('source', {}).get('title', 'Google News'),
                        'providerPublishTime': published_timestamp
                    }
                    lista_noticias.append(noticia)
                
                noticias_por_ticker[ticker] = lista_noticias
        except Exception:
            # Em caso de falha para um ticker, continua para o próximo
            continue
    return noticias_por_ticker

@st.cache_data(ttl=86400) # Cache CDI data for a day
def obter_dados_cdi(start_date, end_date):
    """
    Busca a série histórica do CDI no webservice do Banco Central.
    Retorna uma série normalizada (base 100).
    """
    try:
        # Formata as datas para a API do BCB
        start_str = pd.to_datetime(start_date).strftime('%d/%m/%Y')
        end_str = pd.to_datetime(end_date).strftime('%d/%m/%Y')

        # Código da série do CDI diário no SGS é 12
        url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial={start_str}&dataFinal={end_str}"

        # Adiciona o header 'Accept' para evitar o erro 406 Not Acceptable da API do BCB
        headers = {'Accept': 'application/json'}
        # Adiciona um timeout para evitar que a aplicação trave e melhora o feedback
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status() # Lança um erro para status HTTP 4xx/5xx

        data = response.json()
        if not data:
            st.warning(f"A API do Banco Central não retornou dados do CDI para o período de {start_str} a {end_str}.")
            return pd.Series(dtype=float)

        cdi_df = pd.DataFrame(data)
        cdi_df['data'] = pd.to_datetime(cdi_df['data'], format='%d/%m/%Y')
        cdi_df['valor'] = pd.to_numeric(cdi_df['valor'])

        cdi_df.set_index('data', inplace=True)

        # A API retorna a taxa percentual ao dia. Precisamos converter para fator.
        cdi_df['fator'] = 1 + (cdi_df['valor'] / 100)

        # Calcula o acumulado
        cdi_acumulado = cdi_df['fator'].cumprod()

        # Normaliza para base 100
        return 100 * (cdi_acumulado / cdi_acumulado.iloc[0])
    except requests.exceptions.RequestException as e:
        st.warning(f"Falha na comunicação com a API do Banco Central para obter o CDI. Verifique sua conexão ou tente mais tarde. Erro: {e}")
        return pd.Series(dtype=float)
    except Exception as e:
        st.warning(f"Ocorreu um erro inesperado ao processar os dados do CDI. Erro: {e}")
        return pd.Series(dtype=float)

def gerar_grafico_evolucao_patrimonio(email_usuario, indices_selecionados=None):
    """Gera um gráfico de linha mostrando a evolução do patrimônio da carteira.
    Retorna o objeto Plotly Figure ou None em caso de erro/dados vazios.
    """
    # Para gráfico de evolução, usa a primeira carteira do usuário
    user_id = st.session_state.usuario_logado['id']
    carteiras = db_manager.get_user_carteiras(user_id)
    if not carteiras:
        return None
    carteira_id = carteiras[0]['id']
    transacoes_df = carregar_carteira_usuario(carteira_id)
    if transacoes_df.empty:
        return None

    if indices_selecionados is None:
        indices_selecionados = []

    # Garante que 'data_compra' é datetime e timezone-naive
    transacoes_df['data_compra'] = pd.to_datetime(transacoes_df['data_compra']).dt.normalize()
    transacoes_df.sort_values(by='data_compra', inplace=True)
    
    if 'tipo' not in transacoes_df.columns:
        transacoes_df['tipo'] = 'Compra'
    transacoes_df['tipo'] = transacoes_df['tipo'].fillna('Compra')

    start_date = transacoes_df['data_compra'].min()
    end_date = pd.to_datetime('today').normalize()
    tickers = transacoes_df['ticker'].unique().tolist()
    
    if start_date > end_date:
        # st.warning("Data de transação futura detectada. Gráfico de evolução não pode ser gerado.")
        return None

    try:
        # Baixa os dados de preços para todos os tickers no período
        precos_hist_raw = yf.download(tickers, start=start_date, end=end_date, progress=False)
        if precos_hist_raw.empty:
            # st.warning("Não há dados de preços históricos para os tickers no período selecionado.")
            return None
        
        # Garante que o índice de datas seja timezone-naive para evitar erros de comparação
        if precos_hist_raw.index.tz is not None:
            precos_hist_raw.index = precos_hist_raw.index.tz_localize(None)
        precos_hist_raw.index = precos_hist_raw.index.normalize() # Normaliza para apenas a data

        # Tenta usar 'Adj Close', se não disponível, tenta 'Close'
        precos_hist = None
        if 'Adj Close' in precos_hist_raw.columns:
            precos_hist = precos_hist_raw['Adj Close']
        elif 'Close' in precos_hist_raw.columns:
            precos_hist = precos_hist_raw['Close']
        
        if precos_hist is None or precos_hist.empty:
            # st.warning("Não há dados de preços ajustados ou de fechamento para os tickers no período selecionado.")
            return None

        # Se for um único ticker, precos_hist será uma Series, converte para DataFrame
        if isinstance(precos_hist, pd.Series):
            precos_hist = precos_hist.to_frame(name=tickers[0])

        # Preenche valores ausentes (feriados, fins de semana) com o último preço válido
        precos_hist.ffill(inplace=True)

        datas_range = pd.date_range(start=start_date, end=end_date)
        posicao_df = pd.DataFrame(0.0, index=datas_range, columns=tickers)
        custo_acumulado_df = pd.DataFrame(0.0, index=datas_range, columns=tickers)

        custo_total_ticker = {ticker: 0.0 for ticker in tickers}
        qtd_total_ticker = {ticker: 0.0 for ticker in tickers}

        for index, row in transacoes_df.iterrows():
            data_transacao, ticker = row['data_compra'], row['ticker']
            quantidade, preco = row['quantidade'], row['preco_compra']
            
            if row['tipo'] == 'Compra':
                posicao_df.loc[data_transacao:, ticker] += quantidade
                custo_a_adicionar = quantidade * preco
                custo_acumulado_df.loc[data_transacao:, ticker] += custo_a_adicionar
                
                custo_total_ticker[ticker] += custo_a_adicionar
                qtd_total_ticker[ticker] += quantidade
            else: # Venda
                preco_medio_antes_venda = (custo_total_ticker[ticker] / qtd_total_ticker[ticker]) if qtd_total_ticker[ticker] > 0 else 0
                custo_a_remover = quantidade * preco_medio_antes_venda
                
                posicao_df.loc[data_transacao:, ticker] -= quantidade
                custo_acumulado_df.loc[data_transacao:, ticker] -= custo_a_remover

                custo_total_ticker[ticker] -= custo_a_remover
                qtd_total_ticker[ticker] -= quantidade

        posicao_df = posicao_df.reindex(precos_hist.index, method='ffill').fillna(0)
        custo_acumulado_df = custo_acumulado_df.reindex(precos_hist.index, method='ffill').fillna(0)

        patrimonio_df = posicao_df * precos_hist
        evolucao_df = pd.DataFrame({'Patrimônio': patrimonio_df.sum(axis=1), 'Custo Total': custo_acumulado_df.sum(axis=1)})
        evolucao_df = evolucao_df[evolucao_df.sum(axis=1) > 0]

        if evolucao_df.empty: return None
        
        # --- Normalização e Comparação com Índices ---
        df_comparativo = pd.DataFrame(index=evolucao_df.index)
        
        # Normaliza o patrimônio da carteira
        patrimonio_series = evolucao_df['Patrimônio']
        df_comparativo['Minha Carteira'] = 100 * (patrimonio_series / patrimonio_series.iloc[0])

        # Normaliza o custo total, se houver
        custo_series = evolucao_df['Custo Total']
        if not custo_series.empty and custo_series.iloc[0] > 0:
            df_comparativo['Custo Total (Normalizado)'] = 100 * (custo_series / custo_series.iloc[0])

        INDICES_TICKERS = {
            "IBOV": "^BVSP",
            "S&P 500 (SPX)": "^GSPC",
            "SMLL": "SMAL11.SA",
            "IDIV": "IDIV11.SA",
            "IVVB11": "IVVB11.SA"
        }

        for indice in indices_selecionados:
            try:
                if indice == "CDI":
                    dados_indice = obter_dados_cdi(start_date, end_date)
                    if not dados_indice.empty:
                        df_comparativo[indice] = dados_indice.reindex(df_comparativo.index, method='ffill')
                else:
                    ticker = INDICES_TICKERS.get(indice)
                    if not ticker: continue
                    
                    dados_completo = yf.download(ticker, start=start_date, end=end_date, progress=False, auto_adjust=True)
                    
                    if dados_completo.empty:
                        st.warning(f"Não foi possível carregar dados históricos para o índice {indice} ({ticker}). Verifique o período selecionado ou a disponibilidade do ticker.")
                        continue

                    dados_indice_series = None
                    if 'Adj Close' in dados_completo.columns:
                        dados_indice_series = dados_completo['Adj Close']
                    elif 'Close' in dados_completo.columns: # Fallback to 'Close' if 'Adj Close' is not there
                        dados_indice_series = dados_completo['Close']
                    
                    # If yfinance returned a DataFrame (e.g., with multi-index columns for a single ticker),
                    # we select the first column to ensure we have a Series.
                    if isinstance(dados_indice_series, pd.DataFrame):
                        if not dados_indice_series.empty:
                            dados_indice_series = dados_indice_series.iloc[:, 0]
                        else:
                            dados_indice_series = pd.Series(dtype=float) # Treat empty DataFrame as empty Series

                    if dados_indice_series is None or dados_indice_series.empty:
                        st.warning(f"Não foi possível encontrar dados de fechamento (Adj Close ou Close) para o índice {indice} ({ticker}).")
                        continue

                    if dados_indice_series.index.tz is not None:
                        dados_indice_series.index = dados_indice_series.index.tz_localize(None)
                    
                    # Ensure the series is aligned with the main portfolio history index
                    dados_indice_reindexed = dados_indice_series.reindex(df_comparativo.index, method='ffill').bfill()
                    
                    if dados_indice_reindexed.empty or dados_indice_reindexed.iloc[0] == 0 or pd.isna(dados_indice_reindexed.iloc[0]):
                        st.warning(f"Dados insuficientes ou inválidos para normalizar o índice {indice} ({ticker}).")
                        continue

                    df_comparativo[indice] = 100 * (dados_indice_reindexed / dados_indice_reindexed.iloc[0])
            except Exception as e:
                st.warning(f"Ocorreu um erro inesperado ao carregar os dados para o índice {indice}: {e}")

        fig = px.line(df_comparativo.dropna(how='all', axis=1), title="Rentabilidade da Carteira vs. Índices (Base 100)",
                      labels={"value": "Performance (Base 100)", "index": "Data", "variable": "Ativo"})
        fig.update_layout(hovermode="x unified")
        return fig
    except Exception as e:
        # Em caso de qualquer erro inesperado, retorna None para não quebrar a aplicação.
        # O erro agora é exibido para o usuário para facilitar a depuração.
        st.error(f"Ocorreu um erro crítico ao gerar o gráfico de evolução do patrimônio: {e}")
        return None

def verificar_e_enviar_alertas(email_usuario, dados_carteira):
    """Verifica se algum preço-alvo foi atingido e envia e-mail."""
    if dados_carteira.get("erro"): return

    alertas_df = carregar_alertas_usuario(email_usuario)
    alertas_ativos = alertas_df[alertas_df['status'] == 'ativo']
    if alertas_ativos.empty: return

    posicao_atual_df = dados_carteira.get("posicao_atual_df")
    if posicao_atual_df is None or posicao_atual_df.empty: return

    merged_df = pd.merge(alertas_ativos, posicao_atual_df[['ticker', 'Preço Atual']], on='ticker', how='inner')

    for index, row in merged_df.iterrows():
        if pd.notna(row['Preço Atual']) and row['Preço Atual'] >= row['preco_alvo']:
            ticker, preco_alvo, preco_atual = row['ticker'], row['preco_alvo'], row['Preço Atual']
            assunto = f"🔔 Alerta de Preço Atingido: {ticker}"
            corpo = f"Olá,\n\nSeu alerta de preço para o ativo {ticker} foi atingido.\n\nPreço Alvo: R$ {preco_alvo:,.2f}\nPreço Atual: R$ {preco_atual:,.2f}\n\nAtenciosamente,\nSua Ferramenta de Análise Fundamentalista"
            sucesso, erro_msg = enviar_email(email_usuario, assunto, corpo)
            if sucesso:
                st.toast(f"E-mail de alerta para {ticker} enviado!", icon="📧")
                df_geral = pd.read_csv(ALERTAS_FILE)
                df_geral.loc[(df_geral['email_usuario'] == email_usuario) & (df_geral['ticker'] == ticker), 'status'] = 'enviado'
                df_geral.to_csv(ALERTAS_FILE, index=False)

@st.cache_data(ttl=1800) # Cache de 30 minutos
def obter_preco_atual_cached(ticker: str):
    """Obtém o preço de fechamento mais recente para um único ticker."""
    try:
        dados = yf.Ticker(ticker).history(period='1d')
        if dados.empty:
            return None
        return dados['Close'].iloc[-1] if not dados['Close'].empty else None
    except Exception:
        return None

def obter_dividendos_investpy(ticker: str):
    """Tenta buscar dividendos usando investpy."""
    try:
        import investpy
        ticker_clean = ticker.replace('.SA', '')
        
        # Busca informações da empresa
        dividends = investpy.get_stock_dividends(stock=ticker_clean, country='brazil')
        
        if not dividends.empty:
            # Converte para o formato esperado
            dividends['Date'] = pd.to_datetime(dividends['Date'])
            dividends.set_index('Date', inplace=True)
            return dividends['Dividend']
        
        return pd.Series(dtype=float)
    except Exception:
        return pd.Series(dtype=float)

def obter_dividendos_yahoo_query(ticker: str):
    """Tenta buscar dividendos usando yahooquery."""
    try:
        from yahooquery import Ticker
        yq_ticker = Ticker(ticker)
        dividends = yq_ticker.dividend_history
        
        if isinstance(dividends, pd.DataFrame) and not dividends.empty:
            dividends.index = pd.to_datetime(dividends.index)
            return dividends['dividends']
        
        return pd.Series(dtype=float)
    except Exception:
        return pd.Series(dtype=float)

def obter_splits_conhecidos(ticker: str):
    """Dados de splits conhecidos para ações específicas."""
    import json
    
    try:
        with open('splits_conhecidos.json', 'r') as f:
            splits_conhecidos = json.load(f)
    except FileNotFoundError:
        return pd.Series(dtype=float)
    
    if ticker in splits_conhecidos:
        data_dict = splits_conhecidos[ticker]
        dates = pd.to_datetime(list(data_dict.keys()))
        values = list(data_dict.values())
        return pd.Series(values, index=dates)
    
    return pd.Series(dtype=float)

def obter_dividendos_historicos_conhecidos(ticker: str):
    """Dados históricos conhecidos para ações específicas."""
    import json
    
    try:
        with open('dividendos_conhecidos.json', 'r') as f:
            dados_conhecidos = json.load(f)
    except FileNotFoundError:
        return pd.Series(dtype=float)
    
    if ticker in dados_conhecidos:
        data_dict = dados_conhecidos[ticker]
        dates = pd.to_datetime(list(data_dict.keys()))
        values = list(data_dict.values())
        return pd.Series(values, index=dates)
    
    return pd.Series(dtype=float)

@st.cache_data(ttl=CACHE_CONFIG.get('dividendos', 3600))
def obter_dividendos_historicos_cached(ticker: str):
    """Obtém o histórico de dividendos para um único ticker usando múltiplas fontes."""
    def normalize_timezone(series):
        if hasattr(series, 'index') and hasattr(series.index, 'tz') and series.index.tz is not None:
            return series.tz_localize(None)
        return series
    
    def validar_ticker(ticker):
        return bool(ticker and isinstance(ticker, str) and len(ticker) > 0)
    
    if not validar_ticker(ticker):
        return pd.Series(dtype=float)
    
    # Tentativa 1: dados conhecidos
    dividends = obter_dividendos_historicos_conhecidos(ticker)
    if not dividends.empty:
        return normalize_timezone(dividends)
    
    # Tentativa 2: investpy
    try:
        dividends = obter_dividendos_investpy(ticker)
        if not dividends.empty:
            return normalize_timezone(dividends)
    except Exception as e:
        logger.warning(f"Erro investpy para {ticker}: {e}")
    
    # Tentativa 3: yahooquery
    try:
        dividends = obter_dividendos_yahoo_query(ticker)
        if not dividends.empty:
            return normalize_timezone(dividends)
    except Exception as e:
        logger.warning(f"Erro yahooquery para {ticker}: {e}")
    
    # Tentativa 4: yfinance tradicional
    try:
        dividends_hist = yf.Ticker(ticker).dividends
        return normalize_timezone(dividends_hist)
    except (ConnectionError, TimeoutError) as e:
        logger.warning(f"Erro de conexão yfinance para {ticker}: {e}")
    except Exception as e:
        logger.error(f"Erro inesperado yfinance para {ticker}: {e}")
    
    return pd.Series(dtype=float)

def _consolidar_posicao_atual(carteira_df):
    """Consolida as transações para obter a posição atual e o preço médio."""
    compras_df = carteira_df[carteira_df['tipo'] == 'Compra'].copy()
    vendas_df = carteira_df[carteira_df['tipo'] == 'Venda'].copy()

    # Agrupar compras para calcular preço médio
    if not compras_df.empty:
        # O custo total de uma compra não muda com o split. O ajuste de preço médio será feito depois, considerando as bonificações.
        compras_df['Custo Total Individual'] = compras_df['quantidade'] * compras_df['preco_compra']
        compras_agrupadas = compras_df.groupby('ticker').agg(
            qtd_comprada=('quantidade', 'sum'),
            custo_total_compras=('Custo Total Individual', 'sum')
        ).reset_index()
        compras_agrupadas['preco_medio_ponderado'] = compras_agrupadas['custo_total_compras'] / compras_agrupadas['qtd_comprada']
    else:
        compras_agrupadas = pd.DataFrame(columns=['ticker', 'qtd_comprada', 'custo_total_compras', 'preco_medio_ponderado'])

    # Agrupar vendas
    if not vendas_df.empty:
        vendas_agrupadas = vendas_df.groupby('ticker').agg(
            qtd_vendida=('quantidade', 'sum')
        ).reset_index()
    else:
        vendas_agrupadas = pd.DataFrame(columns=['ticker', 'qtd_vendida'])

    # Merge para obter posição atual
    carteira_consolidada = pd.merge(compras_agrupadas, vendas_agrupadas, on='ticker', how='outer').fillna(0).infer_objects(copy=False)
    
    # Bonificações calculadas de forma otimizada
    carteira_consolidada['bonificacoes_recebidas'] = carteira_consolidada['ticker'].apply(
        lambda ticker: _calcular_bonificacoes_por_ticker(carteira_df, ticker)
    )
    
    # A quantidade atual deve incluir as bonificações (que têm custo zero)
    # A quantidade comprada e vendida refere-se apenas às transações do usuário
    carteira_consolidada['quantidade_atual'] = (carteira_consolidada['qtd_comprada'] + carteira_consolidada['bonificacoes_recebidas']) - carteira_consolidada['qtd_vendida']
    
    # Filtra apenas os ativos que o usuário ainda possui
    posicao_atual_df = carteira_consolidada[carteira_consolidada['quantidade_atual'] > 0.0001].copy()
    
    return posicao_atual_df, compras_agrupadas

def _calcular_lucro_prejuizo_realizado(carteira_df, compras_agrupadas):
    """Calcula o lucro e prejuízo realizados a partir das vendas."""
    vendas_df = carteira_df[carteira_df['tipo'] == 'Venda'].copy()
    if vendas_df.empty or compras_agrupadas.empty:
        return 0.0, 0.0

    vendas_com_custo = pd.merge(
        vendas_df,
        compras_agrupadas[['ticker', 'preco_medio_ponderado']],
        on='ticker',
        how='inner'
    )
    
    if vendas_com_custo.empty:
        return 0.0, 0.0

    vendas_com_custo['lucro_realizado_individual'] = \
        (vendas_com_custo['quantidade'] * vendas_com_custo['preco_compra']) - \
        (vendas_com_custo['quantidade'] * vendas_com_custo['preco_medio_ponderado'])

    lucros = vendas_com_custo[vendas_com_custo['lucro_realizado_individual'] > 0]['lucro_realizado_individual'].sum()
    prejuizos = vendas_com_custo[vendas_com_custo['lucro_realizado_individual'] < 0]['lucro_realizado_individual'].sum()
    
    return lucros, prejuizos

def _calcular_dividendos_por_ticker(carteira_df):
    """Calcula o total de dividendos recebidos para cada ativo na carteira (últimos 2 anos)."""
    dividendos_por_ticker = {}
    all_tickers = carteira_df['ticker'].unique().tolist()
    
    # Limita cálculo aos últimos 2 anos
    data_limite = pd.to_datetime('today') - pd.DateOffset(years=2)

    for ticker in all_tickers:
        total_dividendos_ticker = 0.0
        dividends_hist = obter_dividendos_historicos_cached(ticker)
        if dividends_hist.empty:
            dividendos_por_ticker[ticker] = 0.0
            continue

        transacoes_ticker = carteira_df[carteira_df['ticker'] == ticker].sort_values('data_compra')

        for div_date, div_amount in dividends_hist.items():
            div_date_naive = pd.to_datetime(div_date).tz_localize(None)
            
            # Só considera dividendos dos últimos 2 anos
            if div_date_naive < data_limite:
                continue
                
            posicao_acumulada = 0
            for _, transacao in transacoes_ticker.iterrows():
                transacao_data = pd.to_datetime(transacao['data_compra'])
                if transacao['tipo'] == 'Compra' and transacao_data <= div_date_naive:
                    posicao_acumulada += transacao['quantidade']
                elif transacao['tipo'] == 'Venda' and transacao_data < div_date_naive:
                    posicao_acumulada -= transacao['quantidade']
            
            if posicao_acumulada > 0 and div_amount > 0.0001:
                total_dividendos_ticker += posicao_acumulada * div_amount
        
        dividendos_por_ticker[ticker] = total_dividendos_ticker
    
    return dividendos_por_ticker

def _calcular_bonificacoes_por_ticker(carteira_df, ticker):
    """Calcula bonificações (splits) para um ticker específico."""
    def normalize_timezone(series):
        if hasattr(series, 'index') and hasattr(series.index, 'tz') and series.index.tz is not None:
            return series.tz_localize(None)
        return series
    
    def validar_ticker(ticker):
        return bool(ticker and isinstance(ticker, str) and len(ticker) > 0)
    
    if not validar_ticker(ticker):
        return 0
    
    total_acoes_bonificadas = 0
    
    # Primeiro tenta dados conhecidos
    splits = obter_splits_conhecidos(ticker)
    
    if splits.empty:
        try:
            ticker_obj = yf.Ticker(ticker)
            splits = ticker_obj.splits
        except (ConnectionError, TimeoutError) as e:
            logger.warning(f"Erro de conexão ao buscar splits para {ticker}: {e}")
            return 0
        except Exception as e:
            logger.error(f"Erro inesperado ao buscar splits para {ticker}: {e}")
            return 0
    
    if not splits.empty:
        splits = normalize_timezone(splits)
        transacoes_ticker = carteira_df[carteira_df['ticker'] == ticker].sort_values('data_compra')
        
        for split_date, split_ratio in splits.items():
            split_date_naive = pd.to_datetime(split_date)
            posicao_acumulada = 0
            
            for _, transacao in transacoes_ticker.iterrows():
                transacao_data = pd.to_datetime(transacao['data_compra'])
                
                if transacao['tipo'] == 'Compra' and transacao_data < split_date_naive:
                    posicao_acumulada += transacao['quantidade']
                elif transacao['tipo'] == 'Venda' and transacao_data < split_date_naive:
                    posicao_acumulada -= transacao['quantidade']
            
            if posicao_acumulada > 0:
                acoes_bonificadas = posicao_acumulada * (split_ratio - 1)
                total_acoes_bonificadas += acoes_bonificadas
    
    return total_acoes_bonificadas

def _calcular_bonificacoes_recebidas(carteira_df, email_usuario):
    """Calcula bonificações (splits) recebidas."""
    total_acoes_bonificadas = 0
    all_tickers = carteira_df['ticker'].unique().tolist()
    
    for ticker in all_tickers:
        bonificacoes = _calcular_bonificacoes_por_ticker(carteira_df, ticker)
        total_acoes_bonificadas += bonificacoes
    
    return int(total_acoes_bonificadas)

# --- Funções de Alertas ---
ALERTAS_FILE = "alertas.csv"

def carregar_alertas_usuario(email_usuario):
    """Carrega todos os alertas de um usuário."""
    if not os.path.exists(ALERTAS_FILE):
        return pd.DataFrame(columns=['email_usuario', 'ticker', 'preco_alvo', 'status'])
    df = pd.read_csv(ALERTAS_FILE)
    return df[df['email_usuario'] == email_usuario].copy()

def salvar_alerta(email_usuario, ticker, preco_alvo):
    """Salva ou atualiza um alerta de preço para um usuário e ticker."""
    if not os.path.exists(ALERTAS_FILE):
        df = pd.DataFrame(columns=['email_usuario', 'ticker', 'preco_alvo', 'status'])
    else:
        df = pd.read_csv(ALERTAS_FILE)

    filtro = (df['email_usuario'] == email_usuario) & (df['ticker'] == ticker)
    alerta_existente = df[filtro]

    if preco_alvo > 0:
        if not alerta_existente.empty:
            df.loc[alerta_existente.index[0], 'preco_alvo'] = preco_alvo
            df.loc[alerta_existente.index[0], 'status'] = 'ativo'
        else:
            novo_alerta = pd.DataFrame([{'email_usuario': email_usuario, 'ticker': ticker, 'preco_alvo': preco_alvo, 'status': 'ativo'}])
            df = pd.concat([df, novo_alerta], ignore_index=True)
        st.toast(f"Alerta para {ticker} salvo em R$ {preco_alvo:.2f}!", icon="🔔")
    else:
        if not alerta_existente.empty:
            df.drop(alerta_existente.index, inplace=True)
            st.toast(f"Alerta para {ticker} removido.", icon="🗑️")

    df.to_csv(ALERTAS_FILE, index=False)
    st.rerun()

def salvar_alocacao_ideal(email_usuario, ticker, percentual):
    """Salva alocação ideal para um ticker individual"""
    arquivo = "alocacao_ideal.csv"
    
    # Carregar dados existentes
    if os.path.exists(arquivo):
        df = pd.read_csv(arquivo)
    else:
        df = pd.DataFrame(columns=['email_usuario', 'ticker', 'percentual_alvo'])
    
    # Atualizar ou adicionar
    filtro = (df['email_usuario'] == email_usuario) & (df['ticker'] == ticker)
    if filtro.any():
        df.loc[filtro, 'percentual_alvo'] = percentual
    else:
        novo_registro = pd.DataFrame([{
            'email_usuario': email_usuario,
            'ticker': ticker,
            'percentual_alvo': percentual
        }])
        df = pd.concat([df, novo_registro], ignore_index=True)
    
    # Salvar
    df.to_csv(arquivo, index=False)

def calcular_dados_carteira(carteira_id):
    """
    Calcula todas as métricas da carteira, orquestrando funções auxiliares para
    maior clareza e utilizando cache granular para otimização.
    """
    carteira_df = carregar_carteira_usuario(carteira_id)
    if carteira_df.empty:
        return {"erro": "Carteira vazia"}

    try:
        # --- 1. Preparação ---
        carteira_df['data_compra'] = pd.to_datetime(carteira_df['data_compra'])
        carteira_df = carteira_df[carteira_df['data_compra'] <= pd.to_datetime('today')].copy()
        if carteira_df.empty:
            return {"erro": "Nenhuma transação encontrada até a data de hoje."}
        if 'tipo' not in carteira_df.columns:
            carteira_df['tipo'] = 'Compra'
        carteira_df['tipo'] = carteira_df['tipo'].fillna('Compra')

        # --- 2. Cálculos Principais ---
        posicao_atual_df, compras_agrupadas = _consolidar_posicao_atual(carteira_df)
        lucros_realizados, prejuizos_realizados = _calcular_lucro_prejuizo_realizado(carteira_df, compras_agrupadas)
        dividendos_por_ticker = _calcular_dividendos_por_ticker(carteira_df)
        total_dividendos = sum(dividendos_por_ticker.values())
        total_bonificacoes = posicao_atual_df['bonificacoes_recebidas'].sum() if 'bonificacoes_recebidas' in posicao_atual_df.columns else 0

        # --- 3. Cálculos de Mercado (Cotação Atual) ---
        if not posicao_atual_df.empty:
            # Usa a função de cache granular para obter preços
            precos_atuais = {ticker: obter_preco_atual_cached(ticker) for ticker in posicao_atual_df['ticker']}
            posicao_atual_df['Preço Atual'] = posicao_atual_df['ticker'].map(precos_atuais)
            
            # Ajustes manuais desabilitados temporariamente para melhorar performance

            # Avisa sobre tickers sem preço
            ativos_sem_preco = posicao_atual_df[posicao_atual_df['Preço Atual'].isna()]
            if not ativos_sem_preco.empty:
                st.warning(f"Não foi possível obter a cotação atual para: {', '.join(ativos_sem_preco['ticker'].tolist())}. Estes ativos não serão considerados nos totais de mercado.")

            # Calcula Custo Total Posição (Custo das ações compradas que ainda estão em carteira)
            posicao_atual_df['Custo Total Posição'] = (posicao_atual_df['qtd_comprada'] - posicao_atual_df['qtd_vendida']) * posicao_atual_df['preco_medio_ponderado']

            # Recalcula o Preço Médio Ponderado para refletir as bonificações (que têm custo zero)
            posicao_atual_df['preco_medio_ponderado'] = posicao_atual_df['Custo Total Posição'] / posicao_atual_df['quantidade_atual'].replace(0, 1)

            posicao_atual_df['Valor Atual'] = posicao_atual_df['quantidade_atual'] * posicao_atual_df['Preço Atual']
            posicao_atual_df['Lucro/Prejuízo Não Realizado'] = posicao_atual_df['Valor Atual'] - posicao_atual_df['Custo Total Posição']
            posicao_atual_df['Variação (%)'] = (posicao_atual_df['Lucro/Prejuízo Não Realizado'] / posicao_atual_df['Custo Total Posição'].replace(0, 1)) * 100
            
            # Calcula o preço médio líquido descontando dividendos
            posicao_atual_df['dividendos_recebidos'] = posicao_atual_df['ticker'].map(dividendos_por_ticker).fillna(0)
            # Limita dividendos por ação para evitar valores absurdos
            posicao_atual_df['dividendos_por_acao'] = (posicao_atual_df['dividendos_recebidos'] / posicao_atual_df['quantidade_atual'].replace(0, 1)).clip(upper=posicao_atual_df['preco_medio_ponderado'] * 0.5)
            posicao_atual_df['preco_medio_liquido'] = posicao_atual_df['preco_medio_ponderado'] - posicao_atual_df['dividendos_por_acao']
            
            total_investido = posicao_atual_df['Custo Total Posição'].sum()
            valor_atual_total = posicao_atual_df['Valor Atual'].sum()
            lucro_nao_realizado_total = posicao_atual_df['Lucro/Prejuízo Não Realizado'].sum()
        else:
            total_investido, valor_atual_total, lucro_nao_realizado_total = 0.0, 0.0, 0.0

        # --- 4. Retorno dos Dados ---
        return {
            "carteira_df": carteira_df,
            "posicao_atual_df": posicao_atual_df,
            "total_investido": total_investido,
            "valor_atual_total": valor_atual_total,
            "lucro_nao_realizado_total": lucro_nao_realizado_total,
            "lucros_realizados_total": lucros_realizados,
            "prejuizos_realizados_total": prejuizos_realizados,
            "total_dividendos_recebidos": total_dividendos,
            "total_bonificacoes_recebidas": total_bonificacoes,
            "erro": None
        }
    except Exception as e:
        st.error(f"Erro ao calcular dados da carteira: {e}")
        return {"erro": "Dados indisponíveis no momento, tente novamente mais tarde."}

def pagina_carteira():
    """Renderiza a página da carteira do usuário com suporte a múltiplas carteiras."""
    st.header("💼 Minha Carteira de Ativos")
    email_usuario = st.session_state.usuario_logado['email']
    user_id = st.session_state.usuario_logado['id']

    # --- GERENCIAMENTO DE CARTEIRAS ---
    carteiras = db_manager.get_user_carteiras(user_id)
    if not carteiras:
        st.info("Criando sua primeira carteira...")
        db_manager.create_carteira(user_id, "Carteira Principal")
        st.rerun()

    lista_carteiras = {c['nome']: c['id'] for c in carteiras}
    
    if 'carteira_selecionada_id' not in st.session_state or st.session_state.carteira_selecionada_id not in lista_carteiras.values():
        st.session_state.carteira_selecionada_id = next(iter(lista_carteiras.values()))

    nome_carteira_selecionada = st.selectbox(
        "Selecione a Carteira:",
        options=lista_carteiras.keys(),
        index=list(lista_carteiras.values()).index(st.session_state.carteira_selecionada_id)
    )
    st.session_state.carteira_selecionada_id = lista_carteiras[nome_carteira_selecionada]
    carteira_id_atual = st.session_state.carteira_selecionada_id

    with st.expander("➕ Criar ou Gerenciar Carteiras"):
        col1, col2 = st.columns(2)
        with col1:
            with st.form("form_nova_carteira"):
                st.markdown("**Criar Nova Carteira**")
                novo_nome = st.text_input("Nome da carteira")
                if st.form_submit_button("Criar"):
                    if novo_nome and novo_nome not in lista_carteiras:
                        db_manager.create_carteira(user_id, novo_nome)
                        st.success(f"Carteira '{novo_nome}' criada!")
                        st.rerun()
                    else:
                        st.error("Nome inválido ou já existente.")
        with col2:
            st.markdown(f"**Gerenciar '{nome_carteira_selecionada}'**")
            if len(lista_carteiras) > 1:
                if st.button("🗑️ Excluir Carteira Selecionada", use_container_width=True, type="secondary"):
                    db_manager.delete_carteira(carteira_id_atual)
                    st.warning(f"Carteira '{nome_carteira_selecionada}' excluída.")
                    del st.session_state.carteira_selecionada_id
                    st.rerun()
            else:
                st.info("Você não pode excluir sua única carteira.")

    st.markdown("---")

    if 'editing_transaction_id' in st.session_state and st.session_state.editing_transaction_id is not None:
        transaction_id = st.session_state.editing_transaction_id
        try:
            carteira_df = carregar_carteira_usuario(carteira_id_atual)
            transaction_data = carteira_df[carteira_df['id'] == transaction_id].iloc[0]
        except (IndexError, KeyError):
            st.error("Não foi possível encontrar a transação para editar.")
            del st.session_state.editing_transaction_id
            st.rerun()
            return

        st.subheader("📝 Editando Transação")
        with st.form("form_edit_ativo"):
            st.info(f"Editando a transação do ativo **{transaction_data['ticker']}** de {pd.to_datetime(transaction_data['data_compra']).strftime('%d/%m/%Y')}.")
            
            cols = st.columns([1, 2, 1, 1, 1])
            with cols[0]:
                tipo_transacao_edit = transaction_data.get('tipo', 'Compra')
                edit_tipo = st.selectbox("Tipo", ["Compra", "Venda"], index=["Compra", "Venda"].index(tipo_transacao_edit))
            with cols[1]:
                edit_ticker = st.text_input("Ticker", value=transaction_data['ticker']).upper()
            with cols[2]:
                edit_quantidade = st.number_input("Quantidade", value=float(transaction_data['quantidade']), min_value=0.00001, format="%.5f")
            with cols[3]:
                edit_preco = st.number_input("Preço (un.)", value=float(transaction_data['preco_compra']), min_value=0.01, format="%.2f")
            with cols[4]:
                edit_data_str = st.text_input("Data (DD/MM/AAAA)", value=pd.to_datetime(transaction_data['data_compra']).strftime("%d/%m/%Y"))

            c1, c2 = st.columns(2)
            if c1.form_submit_button("Salvar Alterações", use_container_width=True, type="primary"):
                try:
                    edit_data = pd.to_datetime(edit_data_str, format="%d/%m/%Y").date()
                    if edit_data > datetime.now().date():
                        st.error("A data não pode ser futura.")
                        return
                except ValueError:
                    st.error("Formato de data inválido. Use DD/MM/AAAA (ex: 01/01/2024)")
                    return
                
                ticker_final = edit_ticker
                if '.' not in ticker_final and any(char.isdigit() for char in ticker_final):
                    ticker_final = f"{ticker_final}.SA"
                
                sucesso = atualizar_ativo_carteira(transaction_id, ticker_final, edit_quantidade, edit_preco, edit_data, edit_tipo)
                if sucesso:
                    st.toast("Transação atualizada com sucesso!", icon="✅")
                    del st.session_state.editing_transaction_id
                    st.rerun()
                else:
                    st.error("Falha ao atualizar a transação.")

            if c2.form_submit_button("Cancelar", use_container_width=True):
                del st.session_state.editing_transaction_id
                st.rerun()
        return

    # Adapta a chamada da função para passar o ID da carteira selecionada
    
    # Importação via Excel
    with st.expander("📊 Importar Carteira via Excel", expanded=False):
        st.info("Faça upload de uma planilha Excel (.xlsx) com as colunas: **Ticker**, **Tipo**, **Quantidade**, **Preço**, **Data**")
        
        uploaded_file = st.file_uploader("Escolha o arquivo Excel", type=['xlsx'], key="upload_carteira")
        
        if uploaded_file is not None:
            try:
                df_excel = pd.read_excel(uploaded_file)
                
                # Verifica se tem as colunas necessárias
                colunas_necessarias = ['Ticker', 'Tipo', 'Quantidade', 'Preço', 'Data']
                if all(col in df_excel.columns for col in colunas_necessarias):
                    st.write("**Preview dos dados:**")
                    st.dataframe(df_excel.head())
                    
                    if st.button("Importar Transações", type="primary"):
                        sucessos = 0
                        erros = 0
                        
                        erros_detalhados = []
                        
                        for idx, row in df_excel.iterrows():
                            try:
                                ticker = str(row['Ticker']).upper().strip()
                                if '.' not in ticker and any(char.isdigit() for char in ticker):
                                    ticker = f"{ticker}.SA"
                                
                                tipo = str(row['Tipo']).strip()
                                quantidade = float(row['Quantidade'])
                                
                                # Trata formato brasileiro de preço (R$ 70,00)
                                preco_str = str(row['Preço']).replace('R$', '').replace(' ', '').replace(',', '.').strip()
                                preco = float(preco_str)
                                
                                data = pd.to_datetime(row['Data']).date()
                                
                                if tipo in ['Compra', 'Venda'] and quantidade > 0 and preco > 0:
                                    adicionar_ativo_carteira(email_usuario, ticker, quantidade, preco, data, tipo)
                                    sucessos += 1
                                else:
                                    erros += 1
                                    erros_detalhados.append(f"Linha {idx+2}: Dados inválidos - Tipo: {tipo}, Qtd: {quantidade}, Preço: {preco}")
                            except Exception as e:
                                erros += 1
                                erros_detalhados.append(f"Linha {idx+2}: {str(e)}")
                        
                        if sucessos > 0:
                            st.success(f"✅ {sucessos} transações importadas com sucesso!")
                        if erros > 0:
                            st.warning(f"⚠️ {erros} transações com erro foram ignoradas.")
                            with st.expander("Ver detalhes dos erros"):
                                for erro in erros_detalhados:
                                    st.write(f"- {erro}")
                        
                        if sucessos > 0:
                            st.rerun()
                else:
                    st.error(f"❌ Planilha deve conter as colunas: {', '.join(colunas_necessarias)}")
                    st.write("**Colunas encontradas:**", list(df_excel.columns))
            except Exception as e:
                st.error(f"❌ Erro ao ler arquivo: {e}")
        
        st.markdown("**Exemplo de formato da planilha:**")
        exemplo_df = pd.DataFrame({
            'Ticker': ['PETR4', 'VALE3.SA', 'ITUB4'],
            'Tipo': ['Compra', 'Compra', 'Venda'],
            'Quantidade': [100, 200, 50],
            'Preço': ['R$ 25,50', 'R$ 65,30', '32.10'],
            'Data': ['2024-01-15', '2024-02-20', '2024-03-10']
        })
        st.dataframe(exemplo_df, use_container_width=True)
    
    # Botão para limpar carteira (apenas para testes)
    with st.expander("⚠️ Limpar Dados da Carteira ", expanded=False):
        st.warning("Esta ação irá remover TODAS as transações, o histórico de aportes, a alocação ideal e os alertas de preço. Use com cuidado!")
        if st.button("🗑️ Limpar Todos os Dados da Carteira", type="secondary"):
            try:
                user_id = st.session_state.usuario_logado['id']
                email_usuario = st.session_state.usuario_logado['email']
                carteiras = db_manager.get_user_carteiras(user_id)
                
                if carteiras:
                    # 1. Limpa as transações da primeira carteira do usuário
                    carteira_id_para_limpar = carteiras[0]['id']
                    db_manager.delete_all_transacoes_from_carteira(carteira_id_para_limpar)
                    
                    # 2. Limpar a alocação ideal do CSV
                    ALOCACAO_FILE = "alocacao_ideal.csv"
                    if os.path.exists(ALOCACAO_FILE):
                        try:
                            df_alocacao = pd.read_csv(ALOCACAO_FILE)
                            if 'email_usuario' in df_alocacao.columns:
                                df_alocacao_limpo = df_alocacao[df_alocacao['email_usuario'] != email_usuario]
                                df_alocacao_limpo.to_csv(ALOCACAO_FILE, index=False)
                        except pd.errors.EmptyDataError:
                            pass

                    # 3. Limpar o histórico de aportes
                    HISTORICO_APORTES_FILE = "historico_aportes.csv"
                    if os.path.exists(HISTORICO_APORTES_FILE):
                        try:
                            df_aportes = pd.read_csv(HISTORICO_APORTES_FILE)
                            if 'email_usuario' in df_aportes.columns:
                                df_aportes_limpo = df_aportes[df_aportes['email_usuario'] != email_usuario]
                                df_aportes_limpo.to_csv(HISTORICO_APORTES_FILE, index=False)
                        except pd.errors.EmptyDataError:
                            pass
                            
                    # 4. Limpar os alertas de preço
                    ALERTAS_FILE = "alertas.csv"
                    if os.path.exists(ALERTAS_FILE):
                        try:
                            df_alertas = pd.read_csv(ALERTAS_FILE)
                            if 'email_usuario' in df_alertas.columns:
                                df_alertas_limpo = df_alertas[df_alertas['email_usuario'] != email_usuario]
                                df_alertas_limpo.to_csv(ALERTAS_FILE, index=False)
                        except pd.errors.EmptyDataError:
                            pass

                    st.toast("Todos os dados da sua carteira foram removidos com sucesso.", icon="✅")
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.warning("Nenhuma carteira encontrada para limpar.")
            except Exception as e:
                st.error(f"Ocorreu um erro ao limpar a carteira: {e}")

    
    with st.form("form_add_ativo", clear_on_submit=True):
        st.subheader("Adicionar Nova Transação")
        col1, col2, col3, col4, col5 = st.columns([1, 2, 1, 1, 1])
        with col1:
            tipo_transacao = st.selectbox("Tipo", ["Compra", "Venda"], key="tipo_transacao")
        with col2:
            ticker_input = st.text_input("Nome da Ação", placeholder="PETR4, VALE3, AAPL...", help="💡 Digite apenas o código da ação").upper()
        with col3:
            quantidade = st.number_input("Quantidade", min_value=0.00001, format="%.5f")
        with col4:
            preco_compra = st.number_input("Preço (un.)", min_value=0.01, format="%.2f")
        with col5:
            data_compra_str = st.text_input("Data (DD/MM/AAAA)", value=datetime.now().strftime("%d/%m/%Y"), placeholder="01/01/2024")
        
        if st.form_submit_button("Adicionar à Carteira", use_container_width=True):
            if ticker_input and quantidade > 0 and preco_compra > 0 and data_compra_str:
                try:
                    data_compra = pd.to_datetime(data_compra_str, format="%d/%m/%Y").date()
                    if data_compra > datetime.now().date():
                        st.error("A data não pode ser futura.")
                        return
                except ValueError:
                    st.error("Formato de data inválido. Use DD/MM/AAAA (ex: 01/01/2024)")
                    return
                
                ticker_final = ticker_input
                if '.' not in ticker_final and any(char.isdigit() for char in ticker_final):
                    ticker_final = f"{ticker_final}.SA"
                
                with st.spinner(f"Validando o ticker {ticker_final}..."):
                    dados_validacao = yf.Ticker(ticker_final).history(period="1d")
                
                if dados_validacao.empty:
                    st.error(f"O ticker '{ticker_final}' parece ser inválido ou não possui dados recentes.")
                else:
                    adicionar_ativo_carteira(carteira_id_atual, ticker_final, quantidade, preco_compra, data_compra, tipo_transacao)
                    st.success(f"{tipo_transacao} de {ticker_final} adicionada com sucesso!")
                    st.rerun()
            else:
                st.error("Por favor, preencha todos os campos corretamente.")

    st.markdown("---")
    st.subheader("Composição Atual")
    
    with st.spinner("Atualizando dados da carteira..."):
        dados_carteira = calcular_dados_carteira(carteira_id_atual)
        verificar_e_enviar_alertas(email_usuario, dados_carteira)

    if dados_carteira.get("erro") == "Carteira vazia":
        st.info("Sua carteira está vazia. Adicione uma transação acima.")
    elif dados_carteira.get("erro"):
        st.error(f"Ocorreu um erro ao carregar sua carteira: {dados_carteira['erro']}")
    else:
        c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
        with c1:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Custo da Carteira</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(dados_carteira['total_investido'])}</div>", unsafe_allow_html=True)
        with c2:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Valor Atual</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(dados_carteira['valor_atual_total'])}</div>", unsafe_allow_html=True)
        with c3:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Lucro Não Realizado</div>", unsafe_allow_html=True)
            posicao_atual_df = dados_carteira.get('posicao_atual_df')
            if posicao_atual_df is not None and not posicao_atual_df.empty and 'Lucro/Prejuízo Não Realizado' in posicao_atual_df.columns:
                lucros_positivos = posicao_atual_df[posicao_atual_df['Lucro/Prejuízo Não Realizado'] > 0]['Lucro/Prejuízo Não Realizado'].sum()
                st.markdown(f"<div style='text-align:center; color:green; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(lucros_positivos)}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div style='text-align:center; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>R$ 0,00</div>", unsafe_allow_html=True)
        with c4:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Prejuízo Não Realizado</div>", unsafe_allow_html=True)
            posicao_atual_df = dados_carteira.get('posicao_atual_df')
            if posicao_atual_df is not None and not posicao_atual_df.empty and 'Lucro/Prejuízo Não Realizado' in posicao_atual_df.columns:
                prejuizos_negativos = posicao_atual_df[posicao_atual_df['Lucro/Prejuízo Não Realizado'] < 0]['Lucro/Prejuízo Não Realizado'].sum()
                st.markdown(f"<div style='text-align:center; color:red; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(abs(prejuizos_negativos))}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div style='text-align:center; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>R$ 0,00</div>", unsafe_allow_html=True)
        with c5:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Lucro Realizado</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; color:green; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(dados_carteira['lucros_realizados_total'])}</div>", unsafe_allow_html=True)
        with c6:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Prejuízo Realizado</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; color:red; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(abs(dados_carteira['prejuizos_realizados_total']))}</div>", unsafe_allow_html=True)
        with c7:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Dividendos Recebidos</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; color:blue; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(dados_carteira['total_dividendos_recebidos'])}</div>", unsafe_allow_html=True)
        
        # Adiciona linha para bonificações se houver
        if dados_carteira.get('total_bonificacoes_recebidas', 0) > 0:
            st.markdown("---")
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Bonificações Recebidas**")
                st.markdown(f"<div style='color:orange; font-size:1.3rem; font-weight:600;'>{dados_carteira['total_bonificacoes_recebidas']:,.0f} ações</div>", unsafe_allow_html=True)
            with c2:
                st.markdown("**Observação**")
                st.info("As bonificações são ações extras recebidas através de desdobramentos (splits). Elas não alteram o valor total investido, apenas aumentam a quantidade de ações.")

        posicao_atual_df = dados_carteira['posicao_atual_df']
        if not posicao_atual_df.empty:
            st.subheader("Distribuição da Carteira")
            if dados_carteira['valor_atual_total'] > 0:
                posicao_atual_df['% Atual'] = (posicao_atual_df['Valor Atual'] / dados_carteira['valor_atual_total']) * 100
                
                # Distribuição por setores
                st.markdown("### 📈 Distribuição por Setores")
                setores = {}
                for _, row in posicao_atual_df.iterrows():
                    ticker = row['ticker']
                    try:
                        info = yf.Ticker(ticker).info
                        setor = info.get('sector', 'Outros')
                        valor = row['Valor Atual']
                        setores[setor] = setores.get(setor, 0) + valor
                    except:
                        setores['Outros'] = setores.get('Outros', 0) + row['Valor Atual']
                
                if setores:
                    # Calcula percentuais
                    total_valor = sum(setores.values())
                    setores_percent = {k: (v/total_valor)*100 for k, v in setores.items()}
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        # Gráfico de pizza por setores
                        fig_setores = px.pie(
                            values=list(setores_percent.values()),
                            names=list(setores_percent.keys()),
                            title='Distribuição por Setores',
                            hole=.3
                        )
                        st.plotly_chart(fig_setores, use_container_width=True)
                    
                    with col2:
                        # Tabela de setores
                        st.markdown("**Detalhamento por Setor:**")
                        for setor, percentual in sorted(setores_percent.items(), key=lambda x: x[1], reverse=True):
                            st.write(f"• {setor}: {percentual:.1f}%")
                
                st.markdown("### 💼 Distribuição por Ativos")
                # Coleta todos os tickers únicos para garantir cores consistentes
                all_tickers_in_charts = set(posicao_atual_df['ticker'].tolist())
                col1, col2 = st.columns(2)
                with col1:
                    alocacao_ideal_df = carregar_alocacao_ideal_usuario(email_usuario)
                    tickers_atuais = posicao_atual_df['ticker'].tolist()
                    alocacao_ideal_filtrada = alocacao_ideal_df[alocacao_ideal_df['ticker'].isin(tickers_atuais)]
                    all_tickers_in_charts.update(alocacao_ideal_filtrada['ticker'].tolist())

                    # Get sorted list of tickers for category_orders
                    sorted_tickers_for_charts = sorted(list(all_tickers_in_charts))
                    # Cria um mapa de cores consistente para todos os tickers relevantes
                    color_palette = px.colors.qualitative.Dark24 # Paleta com 24 cores distintas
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
                    st.plotly_chart(fig_pie_atual, use_container_width=True, key=f"carteira_pie_chart_atual_{email_usuario}_carteira")

                alocacao_ideal_df = carregar_alocacao_ideal_usuario(email_usuario)
                with col2:
                    # Filtra a alocação ideal para conter apenas tickers que o usuário ainda possui
                    tickers_atuais = posicao_atual_df['ticker'].tolist()
                    alocacao_ideal_filtrada = alocacao_ideal_df[alocacao_ideal_df['ticker'].isin(tickers_atuais)]
                    if not alocacao_ideal_filtrada.empty and alocacao_ideal_filtrada['percentual_alvo'].sum() > 0:
                        fig_pie_ideal = px.pie(alocacao_ideal_filtrada.sort_values(by="ticker"),
                            values='percentual_alvo',
                            names='ticker',
                            title='Distribuição Ideal',
                            category_orders={"ticker": sorted_tickers_for_charts},
                            hole=.3,
                            color='ticker',
                            color_discrete_map=ticker_color_map
                        )
                        st.plotly_chart(fig_pie_ideal, use_container_width=True, key=f"carteira_pie_chart_ideal_{email_usuario}_carteira")
                    else:
                        st.markdown("<div style='text-align: center; padding-top: 80px;'>Defina sua alocação ideal para visualizar o gráfico.</div>", unsafe_allow_html=True)

            with st.expander("Alocação Ideal da Carteira (Automática)", expanded=True):
                st.info("💡 A alocação ideal é calculada automaticamente com base na sua carteira atual e dados fundamentalistas.")
                
                # Opções de cálculo
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("📊 Redistribuição Básica", use_container_width=True, help="Cálculo baseado em dados fundamentais básicos"):
                        distribuicao_automatica = _calcular_distribuicao_automatica(posicao_atual_df, dados_carteira)
                        
                        if distribuicao_automatica:
                            # Salva automaticamente a distribuição calculada
                            for ticker, percentual in distribuicao_automatica.items():
                                salvar_alocacao_ideal(email_usuario, ticker, percentual)
                            
                            st.success("✅ Alocação básica calculada!")
                            st.rerun()
                        else:
                            st.warning("Não foi possível calcular a distribuição básica.")
                
                # Lógica para o botão de Redistribuição por IA
                with col2:
                    if st.button("🧠 Redistribuição por IA", use_container_width=True, help="Cálculo avançado com análise inteligente e ML"):
                        with st.spinner("Analisando carteira com IA e ML..."):
                            if ML_AVAILABLE and not ml_calculator.is_trained:
                                st.info("Treinando modelo de ML para análise de performance...")
                                ml_calculator.train_model()
                            elif not ML_AVAILABLE:
                                st.warning("Funcionalidade ML não disponível. Instale scikit-learn: pip install scikit-learn")
                            
                            resultado_ia = _calcular_distribuicao_ia(posicao_atual_df)
                        
                        if resultado_ia:
                            # Armazena preview específico para a carteira atual
                            preview_key = f"alocacao_preview_{carteira_id_atual}"
                            st.session_state[preview_key] = resultado_ia
                            st.rerun()
                        else:
                            st.warning("Não foi possível calcular a distribuição por IA.")
                
                # Seção de pré-visualização da alocação da IA
                preview_key = f"alocacao_preview_{carteira_id_atual}"
                if preview_key in st.session_state and st.session_state[preview_key] is not None:
                    preview = st.session_state[preview_key]
                    distribuicao_sugerida = preview.get('distribuicao', {}) if isinstance(preview, dict) else {}
                    justificativas = preview.get('justificativas', {}) if isinstance(preview, dict) else {}

                    if distribuicao_sugerida:  # Só mostra se há distribuição
                        st.subheader("📊 Pré-visualização da Alocação Sugerida pela IA")
                        
                        for ticker, percentual in distribuicao_sugerida.items():
                            with st.container(border=True):
                                st.markdown(f"**{ticker.replace('.SA', '')}**: {percentual:.1f}%")
                                with st.expander("Ver justificativa do score"):
                                    for reason in justificativas.get(ticker, ["N/A"]):
                                        st.markdown(f"- {reason}")
                        
                        st.markdown("---")
                        c1, c2 = st.columns(2)
                        with c1:
                            if st.button("✅ Confirmar e Salvar Alocação", use_container_width=True, type="primary", key="confirmar_alocacao_ia"):
                                try:
                                    df_para_salvar = pd.DataFrame(list(distribuicao_sugerida.items()), columns=['ticker', 'percentual_alvo'])
                                    sucesso = salvar_alocacao_ideal_usuario(email_usuario, df_para_salvar) # A função já exibe st.error em caso de falha.
                                    if sucesso:
                                        st.success("✅ Alocação salva com sucesso!")
                                    
                                    # Limpa o estado da pré-visualização e recarrega a página para remover a seção de preview.
                                    if preview_key in st.session_state:
                                        del st.session_state[preview_key]
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Ocorreu um erro crítico ao salvar a alocação: {e}")
                                    # Garante que o preview seja limpo mesmo em caso de erro inesperado para não travar a tela.
                                    if preview_key in st.session_state:
                                        del st.session_state[preview_key]
                                    st.rerun()

                        with c2:
                            if st.button("❌ Cancelar", use_container_width=True, key="cancelar_alocacao_ia"):
                                if preview_key in st.session_state:
                                    del st.session_state[preview_key]
                                st.rerun()
                        
                        # Botão de emergência se a pré-visualização não sumir
                        if st.button("🗑️ Limpar Pré-visualização ", key="limpar_preview_emergencia"):
                            for key in list(st.session_state.keys()):
                                if 'alocacao' in key.lower():
                                    del st.session_state[key]
                            st.rerun()
                    else:
                        # Remove preview vazio
                        if preview_key in st.session_state:
                            del st.session_state[preview_key]
                            st.rerun()

                # Só carrega a alocação ideal salva se não estiver mostrando preview
                if not st.session_state.get(preview_key):
                    # Carrega a alocação ideal salva
                    alocacao_ideal_df = carregar_alocacao_ideal_usuario(email_usuario)
                    
                    if not alocacao_ideal_df.empty:
                        if '% Atual' not in posicao_atual_df.columns:
                            if dados_carteira['valor_atual_total'] > 0:
                                posicao_atual_df['% Atual'] = (posicao_atual_df['Valor Atual'] / dados_carteira['valor_atual_total']) * 100
                            else:
                                posicao_atual_df['% Atual'] = 0

                        alocacao_df_merged = pd.merge(posicao_atual_df[['ticker', '% Atual', 'Valor Atual']], alocacao_ideal_df, on='ticker', how='left').fillna(0)

                        st.markdown("**Comparação: Atual vs Ideal**")
                        ch1, ch2, ch3, ch4 = st.columns([2, 2, 2, 3])
                        ch1.markdown("**Ativo**"); ch2.markdown("**% Atual**"); ch3.markdown("**% Ideal**"); ch4.markdown("**Ajuste Necessário (R$)**")

                        for index, row in alocacao_df_merged.iterrows():
                            c1, c2, c3, c4 = st.columns([2, 2, 2, 3])
                            c1.write(f"**{row['ticker'].replace('.SA', '')}**")
                            c2.write(f"{row['% Atual']:.1f}%")
                            c3.write(f"{row['percentual_alvo']:.1f}%")

                            valor_total_carteira = dados_carteira['valor_atual_total']
                            if valor_total_carteira > 0 and pd.notna(row.get('Valor Atual')):
                                valor_alvo_ativo = valor_total_carteira * (row['percentual_alvo'] / 100.0)
                                ajuste_necessario = valor_alvo_ativo - row['Valor Atual']
                                
                                cor = "green" if ajuste_necessario > 0 else "red" if ajuste_necessario < 0 else "gray"
                                sinal = "Comprar" if ajuste_necessario > 0 else "Vender" if ajuste_necessario < 0 else "gray"
                                
                                if sinal == "Manter":
                                    texto_ajuste = f"<div style='color:{cor}; text-align: left;'>R$ 0,00</div>"
                                else:
                                    texto_ajuste = f"<div style='color:{cor}; text-align: left;'>{sinal} {formatar_real(abs(ajuste_necessario))}</div>"
                                c4.markdown(texto_ajuste, unsafe_allow_html=True)
                            else:
                                c4.write("N/A")
                        
                        # Mostra a distribuição atual se existir
                        if not alocacao_ideal_df.empty:
                            st.markdown("**Distribuição Atual:**")
                            for _, row in alocacao_ideal_df.iterrows():
                                st.write(f"• {row['ticker'].replace('.SA', '')}: {row['percentual_alvo']:.1f}%")                
                # Seção de análise ML
                with st.expander("🤖 Análise de Performance por ML", expanded=False):
                    st.info("Esta análise usa machine learning para prever a probabilidade de performance futura das ações.")
                    
                    if st.button("Analisar Performance com ML", use_container_width=True, disabled=not ML_AVAILABLE):
                        with st.spinner("Executando análise de ML..."):
                            if not ML_AVAILABLE:
                                st.error("Funcionalidade ML não disponível. Instale scikit-learn: pip install scikit-learn")
                                return
                            
                            if not ml_calculator.is_trained:
                                st.info("Treinando modelo de ML...")
                                success = ml_calculator.train_model()
                                if not success:
                                    st.error("Não foi possível treinar o modelo de ML.")
                                    return
                            
                            st.subheader("Probabilidades de Performance Positiva")
                            
                            for _, row in posicao_atual_df.iterrows():
                                ticker = row['ticker']
                                try:
                                    prob = ml_calculator.predict_performance_probability(ticker)
                                    penalty = ml_calculator.calculate_ml_penalty(ticker)
                                    
                                    col1, col2, col3 = st.columns(3)
                                    col1.write(f"**{ticker.replace('.SA', '')}**")
                                    
                                    # Cor baseada na probabilidade
                                    cor = "green" if prob > 0.6 else "orange" if prob > 0.4 else "red"
                                    col2.markdown(f"<span style='color:{cor}'>{prob:.1%}</span>", unsafe_allow_html=True)
                                    
                                    # Penalidade
                                    cor_penalty = "red" if penalty > 0.2 else "orange" if penalty > 0.1 else "green"
                                    col3.markdown(f"<span style='color:{cor_penalty}'>Penalidade: {penalty:.1%}</span>", unsafe_allow_html=True)
                                    
                                except Exception as e:
                                    st.warning(f"Erro na análise ML para {ticker}: {e}")
                            
                            st.markdown("---")
                            st.markdown("**Legenda:**")
                            st.markdown("🟢 **Verde**: Alta probabilidade de performance positiva (>60%)")
                            st.markdown("🟡 **Laranja**: Probabilidade moderada (40-60%)")
                            st.markdown("🔴 **Vermelho**: Baixa probabilidade (<40%)")
                            st.markdown("**Penalidade**: Fator de redução aplicado na distribuição por IA")

            # Seção de Aporte Inteligente
            with st.expander("💰 Calculadora de Aporte Inteligente", expanded=False):
                st.info("💡 Calcule como distribuir um novo aporte para rebalancear sua carteira de forma inteligente.")

                with st.form("form_aporte"):
                    col1, col2 = st.columns(2)
                    with col1:
                        valor_aporte = st.number_input("Valor do Aporte (R$)", min_value=100.0, value=1000.0, step=100.0, format="%.2f", key="aporte_valor")
                    with col2:
                        valor_minimo = st.number_input("Valor Mínimo por Ativo (R$)", min_value=50.0, value=100.0, step=50.0, format="%.2f", key="aporte_minimo")
                    
                    st.markdown("##### 🎯 Defina sua Estratégia de Aporte")
                    col_w1, col_w2 = st.columns(2)
                    with col_w1:
                        peso_rebalanceamento = st.slider("Peso: Rebalanceamento", 0, 100, 70, help="Prioriza ativos mais distantes da sua alocação ideal.")
                        peso_valor = st.slider("Peso: Valor (P/L baixo)", 0, 100, 10, help="Prioriza ativos considerados 'baratos' pelo P/L.")
                    with col_w2:
                        peso_qualidade = st.slider("Peso: Qualidade (ROE alto)", 0, 100, 10, help="Prioriza empresas com alta rentabilidade sobre o patrimônio.")
                        peso_renda = st.slider("Peso: Renda (DY alto)", 0, 100, 10, help="Prioriza bons pagadores de dividendos.")

                    total_pesos = peso_rebalanceamento + peso_valor + peso_qualidade + peso_renda
                    if abs(total_pesos - 100) > 1:
                        st.warning(f"A soma dos pesos deve ser 100%. Soma atual: {total_pesos}%")
                    
                    submitted = st.form_submit_button("🧮 Calcular Distribuição", use_container_width=True, disabled=(abs(total_pesos - 100) > 1))

                if submitted:
                    pesos_estrategia = {'rebalanceamento': peso_rebalanceamento, 'valor': peso_valor, 'qualidade': peso_qualidade, 'renda': peso_renda}
                    alocacao_ideal_df = carregar_alocacao_ideal_usuario(email_usuario)
                    if alocacao_ideal_df.empty:
                        st.warning("⚠️ Defina sua alocação ideal primeiro usando os botões de redistribuição acima.")
                        st.session_state.resultado_aporte = None
                    else:
                        with st.spinner("Calculando distribuição inteligente do aporte..."):
                            st.session_state.resultado_aporte = calcular_distribuicao_aporte_inteligente(
                                valor_aporte=valor_aporte,
                                posicao_atual_df=posicao_atual_df,
                                alocacao_ideal_df=alocacao_ideal_df,
                                dados_carteira=dados_carteira,
                                pesos_estrategia=pesos_estrategia,
                                valor_minimo=valor_minimo
                            )

                if 'resultado_aporte' in st.session_state and st.session_state.resultado_aporte:
                    resultado_aporte = st.session_state.resultado_aporte
                    st.success(f"✅ Distribuição calculada para {formatar_real(st.session_state.aporte_valor)}")
                    
                    # Resumo do aporte
                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("Valor Distribuído", formatar_real(resultado_aporte['valor_total']))
                    col2.metric("Nº de Ativos", resultado_aporte['num_ativos'])
                    col3.metric("Valor Não Utilizado", formatar_real(resultado_aporte['valor_nao_utilizado']))
                    col4.metric("Impacto na Carteira", f"{resultado_aporte.get('impacto_rebalanceamento', 0):.1f}%")
                    
                    # Tabela de distribuição
                    st.markdown("**📊 Distribuição Recomendada:**")
                    distribuicao_df = pd.DataFrame(resultado_aporte['distribuicao'])
                    
                    # Ordena por prioridade e valor (com verificação de segurança)
                    if 'Prioridade' in distribuicao_df.columns:
                        ordem_prioridade = {'Alta': 1, 'Média': 2, 'Baixa': 3}
                        distribuicao_df['Ordem'] = distribuicao_df['Prioridade'].map(ordem_prioridade)
                        sort_columns = ['Ordem', 'Valor Numérico'] if 'Valor Numérico' in distribuicao_df.columns else ['Ordem']
                        distribuicao_df = distribuicao_df.sort_values(sort_columns, ascending=[True, False])
                    else:
                        # Se não tem coluna Prioridade, ordena apenas por valor
                        if 'Valor Numérico' in distribuicao_df.columns:
                            distribuicao_df = distribuicao_df.sort_values('Valor Numérico', ascending=False)
                    
                    # Exibe tabela formatada
                    for _, row in distribuicao_df.iterrows():
                        cols = st.columns([2, 2, 2, 1, 2, 1])
                        
                        # Cor da prioridade (com verificação de segurança)
                        if 'Prioridade' in row:
                            cor_prioridade = "red" if row['Prioridade'] == "Alta" else "orange" if row['Prioridade'] == "Média" else "gray"
                        else:
                            cor_prioridade = "gray"
                        
                        cols[0].write(f"**{row['Ativo']}**")
                        cols[1].write(row['Valor (R$)'])
                        cols[2].write(row['Preço Atual (R$)'])
                        cols[3].write(row['Quantidade'])
                        cols[4].write(row['Desbalanceamento'])
                        prioridade_texto = row.get('Prioridade', 'N/A')
                        cols[5].markdown(f"<span style='color:{cor_prioridade}; font-weight:bold;'>{prioridade_texto}</span>", unsafe_allow_html=True)
                    
                    # Dicas de execução
                    st.markdown("**💡 Dicas para Execução:**")
                    st.markdown("• **Prioridade Alta (🔴)**: Execute primeiro - ativos mais desbalanceados")
                    st.markdown("• **Prioridade Média (🟡)**: Execute se houver recursos suficientes")
                    st.markdown("• **Prioridade Baixa (⚫)**: Execute por último ou considere pular")
                    st.markdown("• Considere executar as ordens em horários de maior liquidez (10h-16h)")
                    
                    # Botão para efetivar e salvar
                    if st.button("✅ Efetivar Aporte e Salvar no Histórico", use_container_width=True, type="primary"):
                        sucessos = 0
                        erros = 0
                        
                        # 1. Salvar no histórico
                        with st.spinner("Salvando registro do aporte..."):
                            distribuicao_dict = {row['Ativo']: row['Valor Numérico'] for _, row in distribuicao_df.iterrows()}
                            if not salvar_aporte_historico(email_usuario, resultado_aporte['valor_total'], distribuicao_dict, tipo="Aporte Inteligente"):
                                st.error("Erro ao salvar aporte no histórico. A efetivação foi cancelada.")
                                return # Aborta a operação se não conseguir salvar o histórico

                        # 2. Efetivar na carteira
                        with st.spinner("Adicionando transações à carteira..."):
                            for _, row in distribuicao_df.iterrows():
                                try:
                                    ticker_para_add = f"{row['Ativo']}.SA"
                                    quantidade_para_add = row['Quantidade Numérica']
                                    preco_para_add = row['Preço Numérico']
                                    data_compra = datetime.now().date()
                                    adicionar_ativo_carteira(email_usuario, ticker_para_add, quantidade_para_add, preco_para_add, data_compra, "Compra")
                                    sucessos += 1
                                except Exception as e:
                                    st.error(f"Erro ao adicionar {row['Ativo']}: {e}")
                                    erros += 1
                        
                        st.success(f"Aporte efetivado! {sucessos} transações adicionadas e registro salvo no histórico.")
                        del st.session_state.resultado_aporte
                        st.rerun()
                elif 'resultado_aporte' in st.session_state and st.session_state.resultado_aporte is None and submitted:
                    st.error("Não foi possível calcular a distribuição do aporte.")
                
                # Histórico de aportes
                st.markdown("---")
                st.markdown("**📈 Histórico de Aportes**")
                
                historico_aportes = carregar_historico_aportes(email_usuario)
                
                if not historico_aportes.empty:
                    historico_recente = historico_aportes.tail(5).sort_values('data', ascending=False)
                    
                    for _, aporte in historico_recente.iterrows():
                        data_aporte = pd.to_datetime(aporte['data']).strftime('%d/%m/%Y %H:%M')
                        valor_aporte_hist = aporte['valor']
                        
                        with st.expander(f"💰 {formatar_real(valor_aporte_hist)} - {data_aporte}"):
                            try:
                                import ast
                                distribuicao_salva = ast.literal_eval(aporte['distribuicao'])
                                for ativo, valor in distribuicao_salva.items():
                                    st.write(f"• **{ativo}**: {formatar_real(valor)}")
                            except Exception as e:
                                st.write(f"Detalhes da distribuição não disponíveis: {e}")
                else:
                    st.info("Nenhum aporte registrado ainda. Calcule e salve um aporte para ver o histórico.")

            alertas_usuario = carregar_alertas_usuario(email_usuario)
            if not alertas_usuario.empty:
                posicao_atual_df = pd.merge(posicao_atual_df, alertas_usuario[['ticker', 'preco_alvo']], on='ticker', how='left')
            else:
                posicao_atual_df['preco_alvo'] = None
            posicao_atual_df['preco_alvo'] = posicao_atual_df['preco_alvo'].fillna(0.0)
            
            st.subheader("Posição Atual e Alertas de Preço")
            header_cols = st.columns([2, 1, 2, 2, 2, 2, 1.5, 1.5, 3])
            headers = ['Ticker', 'Qtd.', 'Preço Médio', 'Preço Médio Líquido', 'Preço Atual', 'Valor Atual', 'Lucro Não Realizado', 'Prejuízo Não Realizado', 'Alerta de Preço (R$)']
            for col, header in zip(header_cols, headers): col.markdown(f"**{header}**")
            st.markdown("---")

            for index, row in posicao_atual_df.iterrows():
                row_cols = st.columns([2, 1, 2, 2, 2, 2, 1.5, 1.5, 3])
                row_cols[0].write(f"**{row['ticker']}**")
                row_cols[1].write(f"{row['quantidade_atual']:.2f}")
                row_cols[2].write(formatar_real(row['preco_medio_ponderado']))

                # Coluna Preço Médio Líquido
                preco_liquido = row['preco_medio_liquido']
                cor_preco_liquido = "green" if preco_liquido < 0 else "inherit"
                row_cols[3].markdown(f"<span style='color:{cor_preco_liquido}'>{formatar_real(preco_liquido)}</span>", unsafe_allow_html=True)

                # Verifica se os dados de mercado estão disponíveis antes de formatar
                preco_atual_str = formatar_real(row['Preço Atual']) if pd.notna(row['Preço Atual']) else "N/A"
                row_cols[4].write(preco_atual_str)

                valor_atual_str = formatar_real(row['Valor Atual']) if pd.notna(row['Valor Atual']) else "N/A"
                row_cols[5].write(valor_atual_str)

                # Separar lucro e prejuízo não realizados
                if pd.notna(row['Lucro/Prejuízo Não Realizado']):
                    lp_valor = row['Lucro/Prejuízo Não Realizado']
                    if lp_valor > 0:
                        row_cols[6].markdown(f"<span style='color:green'>{formatar_real(lp_valor)}</span>", unsafe_allow_html=True)
                        row_cols[7].write("-")
                    else:
                        row_cols[6].write("-")
                        row_cols[7].markdown(f"<span style='color:red'>{formatar_real(abs(lp_valor))}</span>", unsafe_allow_html=True)
                else:
                    row_cols[6].write("N/A")
                    row_cols[7].write("N/A")
                
                with row_cols[8]:
                    valor_input = st.number_input("Preço Alvo", min_value=0.0, value=float(row['preco_alvo']), format="%.2f", label_visibility="collapsed", key=f"alert_input_{row['ticker']}")
                    if st.button("Salvar", key=f"save_alert_{row['ticker']}", use_container_width=True):
                        salvar_alerta(email_usuario, row['ticker'], valor_input)

    with st.expander("Gerenciar Transações Individuais", expanded=True):
        carteira_individual_df = carregar_carteira_usuario(carteira_id_atual)
        if carteira_individual_df.empty:
            st.write("Nenhuma transação para gerenciar.")
        else:
            if 'tipo' not in carteira_individual_df.columns:
                carteira_individual_df['tipo'] = 'Compra'
            carteira_individual_df['tipo'] = carteira_individual_df['tipo'].fillna('Compra')

            c = st.columns([1, 3, 2, 2, 2, 1, 1])
            c[0].write("**Tipo**"); c[1].write("**Ticker**"); c[2].write("**Qtd.**"); c[3].write("**Preço**"); c[4].write("**Data**")
            for index, row in carteira_individual_df.sort_values(by='data_compra', ascending=False).iterrows():
                c = st.columns([1, 3, 2, 2, 2, 1, 1])
                tipo_transacao = row.get('tipo', 'Compra')
                cor_tipo = "red" if tipo_transacao == "Venda" else "green"
                c[0].markdown(f"<span style='color:{cor_tipo};'>{tipo_transacao}</span>", unsafe_allow_html=True)
                c[1].write(row['ticker'])
                c[2].write(f"{row['quantidade']:.4f}".rstrip('0').rstrip('.'))
                c[3].write(formatar_real(row['preco_compra']))
                c[4].write(f"{pd.to_datetime(row['data_compra']).strftime('%d/%m/%Y')}")
                if c[5].button("✏️", key=f"edit_carteira_{index}", help="Editar esta transação"):
                    st.session_state.editing_transaction_id = row['id']
                    st.rerun()
                if c[6].button("🗑️", key=f"delete_carteira_{index}", help="Remover esta transação"):
                    remover_ativo_carteira(row['id'])
                    st.toast(f"Transação de {row['ticker']} removida!", icon="🗑️")
                    st.rerun()
    st.markdown("""
    <p style='text-align: center; font-size: 0.8em;'>
        <a href='https://github.com/leandrovcorrea' target='_blank' style='color: blue; text-decoration: none; display: inline-flex; align-items: center;'>
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 5px;">
                <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38C13.71 14.53 16 11.54 16 8c0-4.42-3.58-8-8-8"/>
            </svg>
            Criado por Leandrovcorrea
        </a>
    </p>
    """, unsafe_allow_html=True)

    # --- Funções da Watchlist ---
WATCHLIST_FILE = "watchlist.csv"

def carregar_watchlist_usuario(email_usuario):
    if not os.path.exists(WATCHLIST_FILE):
        return []
    df = pd.read_csv(WATCHLIST_FILE)
    user_watchlist = df[df['email_usuario'] == email_usuario]
    return user_watchlist['ticker'].tolist()

def adicionar_ticker_watchlist(email_usuario, ticker):
    if not os.path.exists(WATCHLIST_FILE):
        df = pd.DataFrame(columns=['email_usuario', 'ticker'])
        df.to_csv(WATCHLIST_FILE, index=False)
    else:
        df = pd.read_csv(WATCHLIST_FILE)
    if not ((df['email_usuario'] == email_usuario) & (df['ticker'] == ticker)).any():
        novo_item = pd.DataFrame([{'email_usuario': email_usuario, 'ticker': ticker}])
        df = pd.concat([df, novo_item], ignore_index=True)
        df.to_csv(WATCHLIST_FILE, index=False)
        st.toast(f"'{ticker.replace('.SA', '')}' adicionado à watchlist!", icon="✅")
    else:
        st.warning(f"'{ticker.replace('.SA', '')}' já está na sua watchlist.")
    st.rerun()

def remover_ticker_watchlist(email_usuario, ticker):
    if not os.path.exists(WATCHLIST_FILE):
        return
    df = pd.read_csv(WATCHLIST_FILE)
    filtro = (df['email_usuario'] == email_usuario) & (df['ticker'] == ticker)
    if filtro.any():
        df = df[~filtro]
        df.to_csv(WATCHLIST_FILE, index=False)
        st.toast(f"'{ticker.replace('.SA', '')}' removido da watchlist.", icon="🗑️")
    st.rerun()

def pagina_watchlist():
    """Renderiza a página da watchlist do usuário com mais informações e visualizações."""
    st.header("👁️ Minha Watchlist")
    email_usuario = st.session_state.usuario_logado['email']

    # Formulário para adicionar ticker
    with st.form("form_add_watchlist", clear_on_submit=True):
        ticker_input = st.text_input("🔍 Adicionar ação para acompanhar:", placeholder="MGLU3, WEGE3, TSLA...", help="💡 Digite o código da ação que você quer monitorar").upper()
        if st.form_submit_button("Adicionar", use_container_width=True):
            if ticker_input:
                ticker_final = ticker_input
                if '.' not in ticker_final and any(char.isdigit() for char in ticker_final):
                    ticker_final = f"{ticker_final}.SA"
                
                with st.spinner(f"Validando {ticker_final}..."):
                    dados_validacao = yf.Ticker(ticker_final).history(period="5d")
                
                if dados_validacao.empty:
                    st.error(f"Ticker '{ticker_final}' inválido ou sem dados recentes.")
                else:
                    adicionar_ticker_watchlist(email_usuario, ticker_final)
    
    st.markdown("---")
    watchlist = carregar_watchlist_usuario(email_usuario)

    if not watchlist:
        st.info("Sua watchlist está vazia. Adicione um ticker acima.")
        return

    st.subheader("Ativos Acompanhados")
    
    # Otimiza o carregamento dos dados
    with st.spinner("Atualizando dados da watchlist..."):
        dados_info = {ticker: obter_info_empresa(ticker) for ticker in watchlist}
        hist_30d_raw = yf.download(tickers=watchlist, period="30d", progress=False, auto_adjust=True)
        analises_tecnicas = {ticker: obter_analise_tecnica_tradingview(ticker) for ticker in watchlist}
        noticias_watchlist = obter_noticias_ativos(watchlist)

    for ticker in sorted(watchlist):
        info = dados_info.get(ticker, {})
        
        hist_ticker = None
        if not hist_30d_raw.empty:
            if len(watchlist) > 1:
                hist_ticker = hist_30d_raw['Close'][ticker]
            else:
                hist_ticker = hist_30d_raw['Close']
        
        with st.container(border=True):
            col1, col2, col3, col4, col5 = st.columns([2.5, 1.5, 2.5, 2, 2.5])

            with col1:
                nome_empresa = info.get('longName', ticker.replace('.SA', ''))
                setor = info.get('sector', 'N/A')
                st.markdown(f"**{nome_empresa}**")
                st.caption(f"{ticker.replace('.SA', '')} • {setor}")

            with col2:
                pe = info.get('trailingPE')
                dy = info.get('dividendYield')
                st.metric("P/L", f"{pe:.2f}" if pe is not None and pd.notna(pe) else "N/A", help="Preço / Lucro")
                st.metric("DY", f"{dy*100:.2f}%" if dy is not None and pd.notna(dy) else "N/A", help="Dividend Yield")

            with col3:
                st.markdown("**Tendência (30d)**")
                fig_spark = criar_grafico_sparkline(hist_ticker)
                if fig_spark:
                    st.plotly_chart(fig_spark, use_container_width=True)

            with col4:
                preco_atual = info.get('currentPrice') or info.get('regularMarketPrice')
                variacao = None
                if hist_ticker is not None and not hist_ticker.empty and len(hist_ticker.dropna()) >= 2 and preco_atual:
                    preco_anterior = hist_ticker.dropna().iloc[-2]
                    if preco_anterior > 0:
                        variacao = ((preco_atual - preco_anterior) / preco_anterior) * 100
                st.metric("Preço Atual", formatar_real(preco_atual) if preco_atual else "N/A", f"{variacao:+.2f}%" if variacao is not None else "")

            with col5:
                analise_tecnica = analises_tecnicas.get(ticker, {})
                if "erro" not in analise_tecnica:
                    rec = analise_tecnica.get('recomendacao', 'NEUTRO')
                    rec_map = {"STRONG_BUY": "COMPRA FORTE", "BUY": "COMPRA", "NEUTRAL": "NEUTRO", "SELL": "VENDA", "STRONG_SELL": "VENDA FORTE"}
                    cor_rec = "green" if "BUY" in rec else "red" if "SELL" in rec else "orange"
                    st.markdown(f"**Análise Técnica**")
                    st.markdown(f"<h5 style='color:{cor_rec}; margin:0; padding:0;'>{rec_map.get(rec, rec)}</h5>", unsafe_allow_html=True)
                else:
                    st.markdown("**Análise Técnica**"); st.caption("Indisponível")
                
                st.markdown("<br>", unsafe_allow_html=True)
                btn_cols = st.columns(2)
                if btn_cols[0].button("Analisar", key=f"analise_wl_{ticker}", use_container_width=True):
                    st.session_state.ticker_input_key = ticker
                    iniciar_analise()
                    st.session_state.sinalizar_analise_ativa = True
                    st.toast(f"Análise de {ticker.replace('.SA', '')} pronta! Clique na aba 'Análise de Ativos' para ver.", icon="📊")
                if btn_cols[1].button("Remover", key=f"remove_wl_{ticker}", use_container_width=True):
                    remover_ticker_watchlist(email_usuario, ticker)

            noticias_ticker = noticias_watchlist.get(ticker)
            if noticias_ticker:
                with st.expander("Ver Notícias Recentes"):
                    for noticia in noticias_ticker:
                        provider_time = noticia.get('providerPublishTime')
                        data_pub = pd.to_datetime(provider_time, unit='s').strftime('%d/%m %H:%M') if provider_time else ""
                        st.markdown(f"• <a href='{noticia['link']}' target='_blank'>{noticia['title']}</a> <small>({noticia.get('publisher', '')} - {data_pub})</small>", unsafe_allow_html=True)

    st.markdown("""
    <p style='text-align: center; font-size: 0.8em;'>
        <a href='https://github.com/leandrovcorrea' target='_blank' style='color: blue; text-decoration: none; display: inline-flex; align-items: center;'>
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 5px;">
                <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38C13.71 14.53 16 11.54 16 8c0-4.42-3.58-8-8-8"/>
            </svg>
            Criado por Leandrovcorrea
        </a>
    </p>
    """, unsafe_allow_html=True)

def pagina_dashboard():
    """Renderiza a página do dashboard com um resumo da carteira."""
    st.header("🏠 Dashboard")
    email_usuario = st.session_state.usuario_logado['email']

    st.info("Bem-vindo ao Dashboard! Aqui você verá um resumo da sua carteira e indicadores principais.")
    st.markdown("---")

    st.subheader("Resumo da Carteira")
    with st.spinner("Carregando dados da carteira..."):
        # Para dashboard, usa a primeira carteira do usuário
        user_id = st.session_state.usuario_logado['id']
        carteiras = db_manager.get_user_carteiras(user_id)
        if carteiras:
            carteira_id = carteiras[0]['id']
            dados_carteira = calcular_dados_carteira(carteira_id)
            verificar_e_enviar_alertas(email_usuario, dados_carteira)
        else:
            dados_carteira = {"erro": "Carteira vazia"}

    if dados_carteira.get("erro") == "Carteira vazia":
        st.info("Sua carteira está vazia. Adicione uma transação na aba 'Minha Carteira' para ver o resumo aqui.")
    elif dados_carteira.get("erro"):
        st.error(f"Ocorreu um erro ao carregar o resumo da sua carteira: {dados_carteira['erro']}")
    else:
        c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
        with c1:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Custo Total</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(dados_carteira['total_investido'])}</div>", unsafe_allow_html=True)
        with c2:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Valor Atual</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(dados_carteira['valor_atual_total'])}</div>", unsafe_allow_html=True)
        with c3:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Lucro Não Realizado</div>", unsafe_allow_html=True)
            posicao_atual_df = dados_carteira.get('posicao_atual_df')
            if posicao_atual_df is not None and not posicao_atual_df.empty and 'Lucro/Prejuízo Não Realizado' in posicao_atual_df.columns:
                lucros_positivos = posicao_atual_df[posicao_atual_df['Lucro/Prejuízo Não Realizado'] > 0]['Lucro/Prejuízo Não Realizado'].sum()
                st.markdown(f"<div style='text-align:center; color:green; font-size:1.6rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(lucros_positivos)}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div style='text-align:center; font-size:1.6rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>R$ 0,00</div>", unsafe_allow_html=True)
        with c4:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Prejuízo Não Realizado</div>", unsafe_allow_html=True)
            posicao_atual_df = dados_carteira.get('posicao_atual_df')
            if posicao_atual_df is not None and not posicao_atual_df.empty and 'Lucro/Prejuízo Não Realizado' in posicao_atual_df.columns:
                prejuizos_negativos = posicao_atual_df[posicao_atual_df['Lucro/Prejuízo Não Realizado'] < 0]['Lucro/Prejuízo Não Realizado'].sum()
                st.markdown(f"<div style='text-align:center; color:red; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(abs(prejuizos_negativos))}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div style='text-align:center; font-size:1.6rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>R$ 0,00</div>", unsafe_allow_html=True)
        with c5:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Lucro Realizado</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; color:green; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(dados_carteira['lucros_realizados_total'])}</div>", unsafe_allow_html=True)
        with c6:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Prejuízo Realizado</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; color:red; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(abs(dados_carteira['prejuizos_realizados_total']))}</div>", unsafe_allow_html=True)
        with c7:
            st.markdown("<div style='text-align:center; margin-bottom:10px;'>Dividendos Recebidos</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; color:blue; font-size:1.3rem; font-weight:600; height:40px; display:flex; align-items:center; justify-content:center;'>{formatar_real(dados_carteira['total_dividendos_recebidos'])}</div>", unsafe_allow_html=True)
        
        # Adiciona coluna para bonificações se houver
        if dados_carteira.get('total_bonificacoes_recebidas', 0) > 0:
            st.markdown("---")
            st.subheader("Bonificações Recebidas")
            st.metric("Total de Ações Bonificadas", f"{dados_carteira['total_bonificacoes_recebidas']:,.0f} ações")

        st.markdown("---")
        st.subheader("Evolução do Patrimônio")

        # Mapeamento de índices para exibição com ícones/emojis
        opcoes_indices_display = {
            "IBOV": "🇧🇷 IBOV",
            "S&P 500 (SPX)": "🇺🇸 S&P 500",
            "SMLL": "📈 SMLL",
            "IVVB11": "🌍 IVVB11"
        }

        # Inicializa os índices selecionados no estado da sessão, se ainda não existirem
        if 'dashboard_selected_indices' not in st.session_state:
            st.session_state.dashboard_selected_indices = [] # Nenhum índice selecionado por padrão

        st.write("Comparar rentabilidade com:")
        cols = st.columns(len(opcoes_indices_display)) # Cria colunas para cada opção

        for i, (key, display_name) in enumerate(opcoes_indices_display.items()):
            with cols[i]:
                is_selected = key in st.session_state.dashboard_selected_indices
                button_type = "primary" if is_selected else "secondary"
                if st.button(display_name, key=f"index_btn_{key}", type=button_type, use_container_width=True):
                    if is_selected: st.session_state.dashboard_selected_indices.remove(key)
                    else: st.session_state.dashboard_selected_indices.append(key)
                    st.rerun() # Recarrega a página para atualizar os botões e o gráfico

        indices_selecionados = st.session_state.dashboard_selected_indices

        with st.spinner("Gerando gráfico de evolução..."):
            fig_evolucao = gerar_grafico_evolucao_patrimonio(email_usuario, indices_selecionados)
            if fig_evolucao:
                st.plotly_chart(fig_evolucao, use_container_width=True)
            else:
                st.info("Não foi possível gerar o gráfico de evolução do patrimônio. Verifique se há transações válidas e dados de preço disponíveis.")

        st.markdown("---")
        st.subheader("Distribuição da Carteira")
        posicao_atual_df = dados_carteira['posicao_atual_df']
        if not posicao_atual_df.empty and dados_carteira['valor_atual_total'] > 0:
            # Coleta todos os tickers únicos para garantir cores consistentes
            all_tickers_in_charts = set(posicao_atual_df['ticker'].tolist())
            col1, col2 = st.columns(2)
            with col1:
                # Get sorted list of tickers for category_orders
                sorted_tickers_for_charts = sorted(list(all_tickers_in_charts))
                posicao_atual_df['% Atual'] = (posicao_atual_df['Valor Atual'] / dados_carteira['valor_atual_total']) * 100
                alocacao_ideal_df = carregar_alocacao_ideal_usuario(email_usuario)
                tickers_atuais = posicao_atual_df['ticker'].tolist()
                alocacao_ideal_filtrada = alocacao_ideal_df[alocacao_ideal_df['ticker'].isin(tickers_atuais)]
                all_tickers_in_charts.update(alocacao_ideal_filtrada['ticker'].tolist())

                # Cria um mapa de cores consistente para todos os tickers relevantes
                color_palette = px.colors.qualitative.Dark24 # Paleta com 24 cores distintas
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
                st.plotly_chart(fig_pie_atual, use_container_width=True, key=f"dashboard_pie_chart_atual_{email_usuario}")
            
            with col2:
                # Filtra a alocação ideal para conter apenas tickers que o usuário ainda possui
                tickers_atuais = posicao_atual_df['ticker'].tolist()
                alocacao_ideal_filtrada = alocacao_ideal_df[alocacao_ideal_df['ticker'].isin(tickers_atuais)]
                if not alocacao_ideal_filtrada.empty and alocacao_ideal_filtrada['percentual_alvo'].sum() > 0:
                    fig_pie_ideal = px.pie(alocacao_ideal_filtrada.sort_values(by="ticker"),
                        values='percentual_alvo',
                        names='ticker',
                        title='Distribuição Ideal',
                        category_orders={"ticker": sorted_tickers_for_charts},
                        hole=.3,
                        color='ticker',
                        color_discrete_map=ticker_color_map
                    )
                    st.plotly_chart(fig_pie_ideal, use_container_width=True, key=f"dashboard_pie_chart_ideal_{email_usuario}")
                else:
                    st.markdown("<div style='text-align: center; padding-top: 80px;'>Defina sua alocação ideal na aba 'Minha Carteira' para visualizar o gráfico.</div>", unsafe_allow_html=True)
        else:
            st.info("Não há ativos em sua carteira para exibir a distribuição.")
        
        st.markdown("---")
        st.subheader("🧠 Análise Inteligente da Carteira")
        
        if not posicao_atual_df.empty:
            with st.spinner("Analisando sua carteira com IA..."):
                analise_ia = _gerar_analise_inteligente_carteira(posicao_atual_df, dados_carteira)
            
            if analise_ia:
                # Score geral da carteira
                col1, col2, col3 = st.columns(3)
                with col1:
                    score_geral = analise_ia.get('score_geral', 0)
                    cor_score = "green" if score_geral >= 70 else "orange" if score_geral >= 50 else "red"
                    st.markdown(f"**Score da Carteira**")
                    st.markdown(f"<div style='color:{cor_score}; font-size:2rem; font-weight:bold; text-align:center;'>{score_geral:.0f}/100</div>", unsafe_allow_html=True)
                
                with col2:
                    risco = analise_ia.get('nivel_risco', 'Médio')
                    cor_risco = "red" if risco == "Alto" else "orange" if risco == "Médio" else "green"
                    st.markdown(f"**Nível de Risco**")
                    st.markdown(f"<div style='color:{cor_risco}; font-size:1.5rem; font-weight:bold; text-align:center;'>{risco}</div>", unsafe_allow_html=True)
                
                with col3:
                    diversificacao = analise_ia.get('diversificacao', 'Média')
                    cor_div = "green" if diversificacao == "Boa" else "orange" if diversificacao == "Média" else "red"
                    st.markdown(f"**Diversificação**")
                    st.markdown(f"<div style='color:{cor_div}; font-size:1.5rem; font-weight:bold; text-align:center;'>{diversificacao}</div>", unsafe_allow_html=True)
                
                # Recomendações
                st.markdown("**💡 Recomendações da IA:**")
                recomendacoes = analise_ia.get('recomendacoes', [])
                for rec in recomendacoes:
                    st.markdown(f"• {rec}")
                
                # Pontos fortes e fracos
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
    st.markdown("""
    <p style='text-align: center; font-size: 0.8em;'>
        <a href='https://github.com/leandrovcorrea' target='_blank' style='color: blue; text-decoration: none; display: inline-flex; align-items: center;'>
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 5px;">
                <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38C13.71 14.53 16 11.54 16 8c0-4.42-3.58-8-8-8"/>
            </svg>
            Criado por Leandrovcorrea
        </a>
    </p>
    """, unsafe_allow_html=True)

def pagina_analise():
    """Renderiza a página de análise de ativos."""
    st.header("📊 Análise de Ativos")
    st.info("💡 Descubra se uma ação está cara ou barata usando análise fundamentalista!")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        st.text_input(
            "🔍 Digite o nome da ação (ex: PETR4, VALE3, AAPL):",
            key="ticker_input_key",
            on_change=iniciar_analise,
            placeholder="PETR4, VALE3, ITUB4, AAPL, MSFT...",
            help="💡 Para ações brasileiras, digite apenas o código (ex: PETR4). Para ações americanas, use o símbolo completo (ex: AAPL)"
        )
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        st.button("🚀 Analisar Agora", on_click=iniciar_analise, use_container_width=True, type="primary")
    
    with st.expander("⚙️ Configurações Avançadas (Opcional)", expanded=False):
        st.info("💡 Estes parâmetros são para usuários avançados. Os valores padrão funcionam bem para a maioria dos casos.")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.number_input("Taxa de crescimento (Ações) (%)", min_value=-10.0, max_value=100.0, value=5.0, step=0.5, key="taxa_crescimento_input", help="Taxa de crescimento anual estimada (%) para o modelo 'Preço Justo de Graham'.")
        with c2:
            st.number_input("Rendimento Títulos (Y) (%)", min_value=0.1, max_value=20.0, value=4.5, step=0.1, key="bond_yield_input", help="Rendimento dos títulos do Tesouro Americano de 10 anos (usado no modelo de Graham).")
        with c3:
            st.number_input("DY Desejado para FIIs (%)", min_value=1.0, max_value=25.0, value=8.0, step=0.5, key="dy_desejado_input", help="Dividend Yield anual desejado para calcular o preço-teto de FIIs.")
        with c4:
            st.number_input("Preço de Compra (R$)", min_value=0.01, max_value=10000.0, value=50.0, step=0.01, key="preco_compra_yoc", help="Preço de compra original para calcular o Yield on Cost.")

    st.markdown("---")
    if st.session_state.get('input_error'):
        st.error(f"❌ Erro de Validação: {st.session_state.input_error}")

    if st.session_state.get('ticker_analisado'):
        # Botão para limpar análise e voltar às recomendações
        if st.button("🔄 Limpar análise e voltar às recomendações", type="secondary"):
            st.session_state.ticker_analisado = ""
            st.rerun()
            
        ticker_para_analise = st.session_state.ticker_analisado
        with st.spinner(f"Buscando dados para {ticker_para_analise}..."):
            dados_acao = obter_dados_acao(ticker_para_analise)

        if "erro" in dados_acao:
            st.error(f"❌ Erro ao obter dados: {dados_acao['erro']}")
        else:
            if st.session_state.get('ticker_foi_ajustado', False):
                company_name = dados_acao.get('longName') or dados_acao.get('symbol')
                st.success(f"Analisando **{company_name}**")
                st.session_state.ticker_foi_ajustado = False

            # --- Detecção de tipo de ativo ---
            quote_type = dados_acao.get('quoteType')
            is_fii = (quote_type == 'ETF' and ticker_para_analise.endswith('11.SA'))

            # --- Análise Técnica (TradingView) ---
            with st.spinner(f"Buscando análise técnica para {ticker_para_analise.replace('.SA', '')}..."):
                analise_tecnica = obter_analise_tecnica_tradingview(ticker_para_analise)

            if "erro" not in analise_tecnica:
                st.subheader("Análise Técnica (TradingView - Diário)")
                recomendacao = analise_tecnica.get('recomendacao', 'N/A')

                # Mapeamento de tradução para a recomendação
                traducao_recomendacao = {
                    "STRONG_BUY": "COMPRA FORTE",
                    "BUY": "COMPRA",
                    "NEUTRAL": "NEUTRO",
                    "SELL": "VENDA",
                    "STRONG_SELL": "VENDA FORTE",
                    "N/A": "N/A"
                }
                recomendacao_pt = traducao_recomendacao.get(recomendacao, recomendacao)
                
                contadores = analise_tecnica.get('contadores', {})
                cor_recomendacao = "green" if "BUY" in recomendacao else "red" if "SELL" in recomendacao else "orange"
                st.markdown(f"#### Recomendação Geral: <span style='color:{cor_recomendacao};'>{recomendacao_pt}</span>", unsafe_allow_html=True)
                
                c1, c2, c3 = st.columns(3)
                c1.metric("Indicadores de Compra", contadores.get('BUY', 0))
                c2.metric("Indicadores Neutros", contadores.get('NEUTRAL', 0))
                c3.metric("Indicadores de Venda", contadores.get('SELL', 0))
            else:
                st.warning(f"Não foi possível obter a análise técnica: {analise_tecnica['erro']}")
            st.markdown("---")

            resultados = []
            if is_fii:
                st.info("Este ativo foi identificado como um Fundo Imobiliário (FII). Modelos de valuation para ações (Graham) não serão aplicados.")
                resultados.append(calcular_preco_teto_bazin(dados_acao))
                resultados.append(calcular_preco_teto_fii(dados_acao, st.session_state.dy_desejado_input))
                resultados.append(calcular_yield_on_cost(dados_acao, st.session_state.preco_compra_yoc))
            else: # É uma ação (ou outro tipo não FII)
                lpa = dados_acao.get('trailingEps')
                vpa = dados_acao.get('bookValue')

                if lpa is not None and lpa > 0:
                    resultados.append(calcular_preco_justo_graham(dados_acao, st.session_state.taxa_crescimento_input, st.session_state.bond_yield_input))
                else:
                    lpa_formatado = f"{lpa:.2f}" if lpa is not None else "N/A"
                    resultados.append({"modelo": "Preço Justo de Graham", "erro": f"LPA nulo ou negativo (LPA atual: {lpa_formatado})."})

                if lpa is not None and lpa > 0 and vpa is not None and vpa > 0:
                    resultados.append(calcular_numero_graham(dados_acao))
                else:
                    erros_graham_num = []
                    if lpa is None or lpa <= 0: erros_graham_num.append("LPA nulo/negativo")
                    if vpa is None or vpa <= 0: erros_graham_num.append("VPA nulo/negativo")
                    resultados.append({"modelo": "Número de Graham", "erro": f"Pré-requisitos não atendidos: {', '.join(erros_graham_num)}."})

                resultados.append(calcular_preco_teto_bazin(dados_acao))
                resultados.append(calcular_yield_on_cost(dados_acao, st.session_state.preco_compra_yoc))

            exibir_resultados_comparativos(resultados)
            st.write("---")
            exibir_indicadores_chave(dados_acao)
            st.write("---")

            # --- NOVA SEÇÃO: SAÚDE FINANCEIRA E COMPARAÇÃO SETORIAL ---
            st.subheader("⭐ Saúde Financeira e Comparação Setorial")
            
            col1, col2 = st.columns([1, 2])

            with col1:
                st.markdown("##### Score de Saúde Financeira")
                saude = analise_saude_financeira(dados_acao)
                
                # Gauge Chart for Score
                import plotly.graph_objects as go
                fig_gauge = go.Figure(go.Indicator(
                    mode = "gauge+number",
                    value = saude['score'],
                    domain = {'x': [0, 1], 'y': [0, 1]},
                    title = {'text': saude['nivel'], 'font': {'size': 20}},
                    gauge = {
                        'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "darkblue"},
                        'bar': {'color': saude['cor']},
                        'steps' : [{'range': [0, 50], 'color': "#FADBD8"}, {'range': [50, 100], 'color': "#D5F5E3"}],
                    }))
                fig_gauge.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20))
                st.plotly_chart(fig_gauge, use_container_width=True)

                with st.expander("Ver justificativas do score"):
                    for just in saude['justificativas']: st.markdown(f"- {just}")

            with col2:
                st.markdown("##### Comparativo com Concorrentes")
                df_comparativo, erro_comp = obter_comparacao_setor(dados_acao['symbol'], dados_acao.get('sector'))
                if erro_comp: st.info(erro_comp)
                elif not df_comparativo.empty:
                    def highlight_ticker(s):
                        is_main = s.index == dados_acao['symbol'].replace('.SA', '')
                        return ['background-color: #dbeafe' if v else '' for v in is_main]
                    st.dataframe(df_comparativo.style.apply(highlight_ticker, axis=0), use_container_width=True)
                else: st.info("Não foi possível gerar a tabela comparativa.")
            st.write("---")

            if 'historico' not in st.session_state: st.session_state.historico = []
            for res in resultados:
                if "erro" not in res: st.session_state.historico.insert(0, res)

            exibir_grafico_precos_interativo(dados_acao['historico_precos'], dados_acao['symbol'])
            exibir_grafico_dividendos(dados_acao)
    else:
        st.info("👆 Digite o nome de uma ação acima para descobrir se ela está cara ou barata!")
        
        # Sugestões de ações populares
        st.markdown("### 💡 Sugestões de Ações para Analisar:")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**🇧🇷 Ações Brasileiras:**")
            acoes_br = ["PETR4", "VALE3", "ITUB4", "BBDC4", "ABEV3"]
            for acao in acoes_br:
                if st.button(f"📊 {acao}", key=f"sugest_br_{acao}"):
                    st.session_state.ticker_analisado = f"{acao}.SA"
                    st.rerun()
        
        with col2:
            st.markdown("**🇺🇸 Ações Americanas:**")
            acoes_us = ["AAPL", "MSFT", "GOOGL", "TSLA", "AMZN"]
            for acao in acoes_us:
                if st.button(f"📊 {acao}", key=f"sugest_us_{acao}"):
                    st.session_state.ticker_analisado = acao
                    st.rerun()
        
        with col3:
            st.markdown("**🏢 FIIs Populares:**")
            fiis = ["HGLG11", "XPML11", "MXRF11", "KNRI11", "BTLG11"]
            for fii in fiis:
                if st.button(f"📊 {fii}", key=f"sugest_fii_{fii}"):
                    st.session_state.ticker_analisado = f"{fii}.SA"
                    st.rerun()
        
        st.markdown("---")
        st.markdown("### 📈 Yield on Cost (YoC)")
        st.info("💡 O Yield on Cost mostra quanto você está recebendo de dividendos hoje baseado no preço que pagou originalmente. É uma métrica importante para acompanhar o crescimento dos dividendos ao longo do tempo.")
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Como funciona:**")
            st.markdown("• YoC = (Dividendo Anual Atual ÷ Preço de Compra Original) × 100")
            st.markdown("• Mostra o rendimento real do seu investimento original")
            st.markdown("• Útil para acompanhar empresas que aumentam dividendos")
        
        with col2:
            st.markdown("**Exemplo prático:**")
            st.markdown("• Você comprou ITUB4 por R$ 25,00")
            st.markdown("• Hoje paga R$ 2,00 de dividendo anual")
            st.markdown("• Seu YoC = (2,00 ÷ 25,00) × 100 = 8,0%")
            st.markdown("• Mesmo que o preço atual seja R$ 30,00")
    st.markdown("""
    <p style='text-align: center; font-size: 0.8em;'>
        <a href='https://github.com/leandrovcorrea' target='_blank' style='color: blue; text-decoration: none; display: inline-flex; align-items: center;'>
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 5px;">
                <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38C13.71 14.53 16 11.54 16 8c0-4.42-3.58-8-8-8"/>
            </svg>
            Criado por Leandrovcorrea
        </a>
    </p>
    """, unsafe_allow_html=True)

# --- Funções de Alocação Ideal ---
ALOCACAO_FILE = "alocacao_ideal.csv"

def carregar_alocacao_ideal_usuario(email_usuario):
    """Carrega a alocação ideal de um usuário de forma robusta."""
    if not os.path.exists(ALOCACAO_FILE):
        return pd.DataFrame(columns=['ticker', 'percentual_alvo'])
    try:
        df = pd.read_csv(ALOCACAO_FILE)
        # Se o arquivo estiver vazio ou não tiver as colunas esperadas, retorna um DF vazio
        if df.empty or not all(col in df.columns for col in ['email_usuario', 'ticker', 'percentual_alvo']):
            return pd.DataFrame(columns=['ticker', 'percentual_alvo'])
        user_alloc = df[df['email_usuario'] == email_usuario].copy()
        if user_alloc.empty:
            return pd.DataFrame(columns=['ticker', 'percentual_alvo'])
        return user_alloc[['ticker', 'percentual_alvo']]
    except pd.errors.EmptyDataError:
        # Ocorre se o arquivo CSV existir mas estiver completamente vazio
        return pd.DataFrame(columns=['ticker', 'percentual_alvo'])

@st.cache_data(ttl=86400)
def _carregar_dados_statusinvest():
    """Carrega dados do Status Invest (ações, FIIs, REITs e Stocks)."""
    try:
        dados_completos = pd.DataFrame()
        
        # Carrega dados de ações
        arquivo_acoes = "statusinvest-busca-avancada (1).csv"
        if os.path.exists(arquivo_acoes):
            df_acoes = pd.read_csv(arquivo_acoes, sep=';', decimal=',', encoding='utf-8')
            df_acoes['ticker_norm'] = df_acoes['TICKER'].apply(lambda x: f"{x}.SA" if not x.endswith('.SA') else x)
            df_acoes['tipo'] = 'acao'
            dados_completos = pd.concat([dados_completos, df_acoes.set_index('ticker_norm')])
        
        # Carrega dados de FIIs
        arquivo_fiis = "statusinvest-busca-avancada (2).csv"
        if os.path.exists(arquivo_fiis):
            df_fiis = pd.read_csv(arquivo_fiis, sep=';', decimal=',', encoding='utf-8')
            df_fiis['ticker_norm'] = df_fiis['TICKER'].apply(lambda x: f"{x}.SA" if not x.endswith('.SA') else x)
            df_fiis['tipo'] = 'fii'
            dados_completos = pd.concat([dados_completos, df_fiis.set_index('ticker_norm')])
        
        # Carrega dados de REITs
        arquivo_reits = "Busca por indicadores de reits.csv"
        if os.path.exists(arquivo_reits):
            df_reits = pd.read_csv(arquivo_reits, sep=';', decimal=',', encoding='utf-8')
            df_reits['ticker_norm'] = df_reits['TICKER']
            df_reits['tipo'] = 'reit'
            dados_completos = pd.concat([dados_completos, df_reits.set_index('ticker_norm')])
        
        # Carrega dados de Stocks
        arquivo_stocks = "Busca por indicadores de stocks.csv"
        if os.path.exists(arquivo_stocks):
            df_stocks = pd.read_csv(arquivo_stocks, sep=';', decimal=',', encoding='utf-8')
            df_stocks['ticker_norm'] = df_stocks['TICKER']
            df_stocks['tipo'] = 'stock'
            dados_completos = pd.concat([dados_completos, df_stocks.set_index('ticker_norm')])
        
        return dados_completos
    except Exception as e:
        st.warning(f"Erro ao carregar planilhas Status Invest: {e}")
        return pd.DataFrame()



def _calcular_distribuicao_automatica(posicao_atual_df, dados_carteira):
    """Calcula distribuição automática baseada nos dados das planilhas existentes."""
    try:
        # Carrega dados das planilhas Status Invest
        df_status = _carregar_dados_statusinvest()
        
        if df_status.empty:
            # Fallback para distribuição baseada em valor atual se não houver planilhas
            distribuicao = {}
            for _, row in posicao_atual_df.iterrows():
                ticker = row['ticker']
                valor_atual = row['Valor Atual']
                percentual = (valor_atual / dados_carteira['valor_atual_total']) * 100
                distribuicao[ticker] = round(percentual, 1)
            return distribuicao
        
        scores = {}
        
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            score = 50  # Score base
            
            # Busca dados na planilha Status Invest
            if ticker in df_status.index:
                dados_ticker = df_status.loc[ticker]
                
                # Análise P/L da planilha
                if 'P/L' in dados_ticker and pd.notna(dados_ticker['P/L']):
                    pl = dados_ticker['P/L']
                    if isinstance(pl, str):
                        try:
                            pl = float(pl.replace(',', '.'))
                        except:
                            pl = None
                    
                    if pl and pl > 0:
                        if pl < 10: score += 20
                        elif pl < 15: score += 10
                        elif pl > 30: score -= 15
                
                # Análise ROE da planilha
                if 'ROE' in dados_ticker and pd.notna(dados_ticker['ROE']):
                    roe = dados_ticker['ROE']
                    if isinstance(roe, str):
                        try:
                            roe = float(roe.replace('%', '').replace(',', '.')) / 100
                        except:
                            roe = None
                    
                    if roe and roe > 0.15: score += 15
                    elif roe and roe < 0.05: score -= 10
                
                # Análise Dividend Yield da planilha
                if 'DY' in dados_ticker and pd.notna(dados_ticker['DY']):
                    dy = dados_ticker['DY']
                    if isinstance(dy, str):
                        try:
                            dy = float(dy.replace('%', '').replace(',', '.')) / 100
                        except:
                            dy = None
                    
                    if dy and dy > 0.06: score += 10
                    elif dy and dy < 0.02: score -= 5
                
                # Tipo de ativo (ação vs FII)
                tipo = dados_ticker.get('tipo', 'acao')
                if tipo == 'fii':
                    # FIIs: prioriza DY
                    if dy and dy > 0.08: score += 15
                else:
                    # Ações: prioriza crescimento
                    if roe and roe > 0.20: score += 10
            
            # Garante score mínimo
            scores[ticker] = max(1, score)
        
        # Calcula distribuição proporcional aos scores
        total_score = sum(scores.values())
        distribuicao = {}
        
        for ticker, score in scores.items():
            percentual = (score / total_score) * 100
            # Limites: mínimo 5%, máximo 40%
            percentual = max(5, min(40, percentual))
            distribuicao[ticker] = round(percentual, 1)
        
        # Normaliza para 100%
        total = sum(distribuicao.values())
        if total != 100.0:
            fator = 100.0 / total
            for ticker in distribuicao:
                distribuicao[ticker] = round(distribuicao[ticker] * fator, 1)
            
            # Ajuste final para garantir exatamente 100%
            soma = sum(distribuicao.values())
            if soma != 100.0:
                maior = max(distribuicao.keys(), key=lambda k: distribuicao[k])
                distribuicao[maior] += 100.0 - soma
                distribuicao[maior] = round(distribuicao[maior], 1)
        
        return distribuicao
        
    except Exception:
        # Em caso de erro, retorna distribuição baseada no valor atual
        distribuicao = {}
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            valor_atual = row['Valor Atual']
            percentual = (valor_atual / dados_carteira['valor_atual_total']) * 100
            distribuicao[ticker] = round(percentual, 1)
        return distribuicao

def _calcular_distribuicao_ia(posicao_atual_df):
    """Calcula distribuição inteligente usando módulo IA melhorado"""
    try:
        from ia_redistribuicao import calcular_distribuicao_ia_melhorada
        from performance_monitor import performance_monitor
        
        performance_monitor.start_analysis()
        resultado = calcular_distribuicao_ia_melhorada(posicao_atual_df, ml_calculator if ML_AVAILABLE else None)
        performance_monitor.finish_analysis()
        performance_monitor.show_performance_summary()
        
        return resultado
    except ImportError:
        st.error("Módulo IA não disponível. Usando distribuição básica.")
        return _calcular_distribuicao_automatica(posicao_atual_df, {'valor_atual_total': posicao_atual_df['Valor Atual'].sum()})
    except Exception as e:
        st.error(f"Erro na distribuição por IA: {e}")
        return None

def _calcular_distribuicao_ia_old(posicao_atual_df):
    """Calcula distribuição inteligente baseada em análise fundamentalista."""
    try:
        scores = {}
        
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            
            try:
                # Busca dados fundamentais
                info = yf.Ticker(ticker).info
                
                score = 0
                fatores = 0
                
                # 1. P/L (menor é melhor)
                pe_ratio = info.get('trailingPE')
                if pe_ratio and pe_ratio > 0 and pe_ratio < 25:
                    score += (25 - pe_ratio) / 25 * 20  # Máx 20 pontos
                    fatores += 1
                
                # 2. ROE (maior é melhor)
                roe = info.get('returnOnEquity')
                if roe and roe > 0:
                    score += min(roe * 100, 20)  # Máx 20 pontos
                    fatores += 1
                
                # 3. Dividend Yield (maior é melhor)
                dy = info.get('dividendYield')
                if dy and dy > 0:
                    score += min(dy * 100 * 2, 15)  # Máx 15 pontos
                    fatores += 1
                
                # 4. P/VP (menor é melhor)
                pb_ratio = info.get('priceToBook')
                if pb_ratio and pb_ratio > 0 and pb_ratio < 5:
                    score += (5 - pb_ratio) / 5 * 15  # Máx 15 pontos
                    fatores += 1
                
                # 5. Tamanho da empresa (estabilidade)
                market_cap = info.get('marketCap')
                if market_cap and market_cap > 1e9:  # > 1 bilhão
                    if market_cap > 50e9:  # > 50 bilhões
                        score += 15
                    elif market_cap > 10e9:  # > 10 bilhões
                        score += 10
                    else:
                        score += 5
                    fatores += 1
                
                # 6. Filtros de qualidade (penalizações)
                # Empresas em recuperação judicial - ELIMINAÇÃO TOTAL
                empresas_recuperacao = ['OIBR3.SA', 'OIBR4.SA']
                if ticker in empresas_recuperacao:
                    score = -1000  # Eliminação total
                
                # Outras empresas problemáticas
                empresas_problematicas = ['IRBR3.SA', 'SMLS3.SA', 'AMER3.SA']
                if ticker in empresas_problematicas:
                    score -= 100  # Penalização severa
                
                # Setor de comércio
                sector = info.get('sector', '')
                if 'Retail' in sector or 'Consumer Cyclical' in sector:
                    score -= 50  # Penalização para comércio
                
                # Market cap muito baixo (< 1 bilhão)
                market_cap = info.get('marketCap')
                if market_cap and market_cap < 1e9:
                    score -= 15  # Penalização por baixo market cap
                
                # Análise de dividendos
                try:
                    ticker_obj = yf.Ticker(ticker)
                    dividends_hist = ticker_obj.dividends
                    hoje = pd.to_datetime('today')
                    
                    if not dividends_hist.empty:
                        # Verifica se não pagou dividendos nos últimos 2 anos
                        dois_anos_atras = hoje - pd.DateOffset(years=2)
                        dividends_2y = dividends_hist[dividends_hist.index > dois_anos_atras]
                        
                        if dividends_2y.empty:
                            score -= 150  # Penalização severa por não pagar dividendos
                        else:
                            # DY consistente últimos 10 anos > 6%
                            dez_anos_atras = hoje - pd.DateOffset(years=10)
                            dividends_10y = dividends_hist[dividends_hist.index > dez_anos_atras]
                            
                            if len(dividends_10y) >= 5:  # Pelo menos 5 pagamentos
                                dy_medio_anual = dividends_10y.groupby(dividends_10y.index.year).sum().mean()
                                preco_atual = info.get('currentPrice', info.get('regularMarketPrice', 1))
                                dy_percentual = (dy_medio_anual / preco_atual) * 100 if preco_atual > 0 else 0
                                
                                if dy_percentual > 6:
                                    score += 60  # Bônus para DY consistente > 6%
                    else:
                        score -= 150  # Penalização severa por nunca ter pago dividendos
                except:
                    pass  # Ignora erro na busca de dividendos
                
                # 8. Setor (peso por diversificação)
                if 'Financial' in sector or 'Utilities' in sector:
                    score += 10  # Setores defensivos
                elif 'Technology' in sector or 'Healthcare' in sector:
                    score += 8   # Setores de crescimento
                else:
                    score += 5   # Outros setores
                fatores += 1
                
                # Normaliza o score - elimina empresas com score muito negativo
                if score <= -500:  # Empresas em recuperação judicial
                    scores[ticker] = 0.001  # Praticamente zero
                elif fatores > 0:
                    scores[ticker] = max(1, score / fatores)  # Mínimo 1 ponto
                else:
                    scores[ticker] = 1  # Score mínimo
                    
            except:
                # Verifica se é empresa problemática mesmo com erro
                if ticker in ['OIBR3.SA', 'OIBR4.SA']:
                    scores[ticker] = 0.001  # Praticamente zero
                else:
                    scores[ticker] = 1  # Score mínimo em caso de erro
        
        if not scores:
            return None
        
        # Remove empresas problemáticas dos scores
        empresas_excluir = ['OIBR3.SA', 'OIBR4.SA', 'AMER3.SA', 'IRBR3.SA']
        scores_filtrados = {k: v for k, v in scores.items() if k not in empresas_excluir}
        
        # Se sobrou apenas 1 ativo, distribui 100% para ele
        if len(scores_filtrados) <= 1:
            distribuicao = {list(scores_filtrados.keys())[0]: 100.0} if scores_filtrados else {}
        else:
            # Calcula distribuição baseada nos scores filtrados
            total_score = sum(scores_filtrados.values())
            distribuicao = {}
            
            for ticker, score in scores_filtrados.items():
                # Distribuição baseada no score, com limites
                percentual_base = (score / total_score) * 100
                
                # Aplica limites: mínimo 10%, máximo 60%
                percentual_final = max(10, min(60, percentual_base))
                distribuicao[ticker] = round(percentual_final, 1)
        
            # Normaliza para somar exatamente 100%
            total_distribuicao = sum(distribuicao.values())
            if total_distribuicao > 0:
                # Normaliza primeiro
                for ticker in distribuicao:
                    distribuicao[ticker] = (distribuicao[ticker] / total_distribuicao) * 100
                
                # Arredonda cada valor
                for ticker in distribuicao:
                    distribuicao[ticker] = round(distribuicao[ticker], 1)
                
                # Força soma = 100% exato
                soma_atual = sum(distribuicao.values())
                if abs(soma_atual - 100.0) > 0.01:
                    fator_correcao = 100.0 / soma_atual
                    for ticker in distribuicao:
                        distribuicao[ticker] = round(distribuicao[ticker] * fator_correcao, 1)
                    
                    # Ajuste final se ainda não for exato
                    soma_final = sum(distribuicao.values())
                    if abs(soma_final - 100.0) > 0.01:
                        maior_ticker = max(distribuicao.keys(), key=lambda k: distribuicao[k])
                        distribuicao[maior_ticker] = round(100.0 - sum(v for k, v in distribuicao.items() if k != maior_ticker), 1)
        
        return distribuicao
        
    except Exception:
        return None

def _calcular_distribuicao_ia_old(posicao_atual_df):
    """Calcula distribuição inteligente baseada em análise fundamentalista."""
    try:
        scores = {}
        
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            
            try:
                # Busca dados fundamentais
                info = yf.Ticker(ticker).info
                
                score = 0
                fatores = 0
                
                # 1. P/L (menor é melhor)
                pe_ratio = info.get('trailingPE')
                if pe_ratio and pe_ratio > 0 and pe_ratio < 25:
                    score += (25 - pe_ratio) / 25 * 20  # Máx 20 pontos
                    fatores += 1
                
                # 2. ROE (maior é melhor)
                roe = info.get('returnOnEquity')
                if roe and roe > 0:
                    score += min(roe * 100, 20)  # Máx 20 pontos
                    fatores += 1
                
                # 3. Dividend Yield (maior é melhor)
                dy = info.get('dividendYield')
                if dy and dy > 0:
                    score += min(dy * 100 * 2, 15)  # Máx 15 pontos
                    fatores += 1
                
                # 4. P/VP (menor é melhor)
                pb_ratio = info.get('priceToBook')
                if pb_ratio and pb_ratio > 0 and pb_ratio < 5:
                    score += (5 - pb_ratio) / 5 * 15  # Máx 15 pontos
                    fatores += 1
                
                # 5. Tamanho da empresa (estabilidade)
                market_cap = info.get('marketCap')
                if market_cap and market_cap > 1e9:  # > 1 bilhão
                    if market_cap > 50e9:  # > 50 bilhões
                        score += 15
                    elif market_cap > 10e9:  # > 10 bilhões
                        score += 10
                    else:
                        score += 5
                    fatores += 1
                
                # 6. Filtros de qualidade (penalizações)
                # Empresas em recuperação judicial - ELIMINAÇÃO TOTAL
                empresas_recuperacao = ['OIBR3.SA', 'OIBR4.SA']
                if ticker in empresas_recuperacao:
                    score = -1000  # Eliminação total
                
                # Outras empresas problemáticas
                empresas_problematicas = ['IRBR3.SA', 'SMLS3.SA', 'AMER3.SA']
                if ticker in empresas_problematicas:
                    score -= 100  # Penalização severa
                
                # Setor de comércio
                sector = info.get('sector', '')
                if 'Retail' in sector or 'Consumer Cyclical' in sector:
                    score -= 50  # Penalização para comércio
                
                # Market cap muito baixo (< 1 bilhão)
                market_cap = info.get('marketCap')
                if market_cap and market_cap < 1e9:
                    score -= 15  # Penalização por baixo market cap
                
                # Análise de dividendos
                try:
                    ticker_obj = yf.Ticker(ticker)
                    dividends_hist = ticker_obj.dividends
                    hoje = pd.to_datetime('today')
                    
                    if not dividends_hist.empty:
                        # Verifica se não pagou dividendos nos últimos 2 anos
                        dois_anos_atras = hoje - pd.DateOffset(years=2)
                        dividends_2y = dividends_hist[dividends_hist.index > dois_anos_atras]
                        
                        if dividends_2y.empty:
                            score -= 150  # Penalização severa por não pagar dividendos
                        else:
                            # DY consistente últimos 10 anos > 6%
                            dez_anos_atras = hoje - pd.DateOffset(years=10)
                            dividends_10y = dividends_hist[dividends_hist.index > dez_anos_atras]
                            
                            if len(dividends_10y) >= 5:  # Pelo menos 5 pagamentos
                                dy_medio_anual = dividends_10y.groupby(dividends_10y.index.year).sum().mean()
                                preco_atual = info.get('currentPrice', info.get('regularMarketPrice', 1))
                                dy_percentual = (dy_medio_anual / preco_atual) * 100 if preco_atual > 0 else 0
                                
                                if dy_percentual > 6:
                                    score += 60  # Bônus para DY consistente > 6%
                    else:
                        score -= 150  # Penalização severa por nunca ter pago dividendos
                except:
                    pass  # Ignora erro na busca de dividendos
                
                # 8. Setor (peso por diversificação)
                if 'Financial' in sector or 'Utilities' in sector:
                    score += 10  # Setores defensivos
                elif 'Technology' in sector or 'Healthcare' in sector:
                    score += 8   # Setores de crescimento
                else:
                    score += 5   # Outros setores
                fatores += 1
                
                # Normaliza o score - elimina empresas com score muito negativo
                if score <= -500:  # Empresas em recuperação judicial
                    scores[ticker] = 0.001  # Praticamente zero
                elif fatores > 0:
                    scores[ticker] = max(1, score / fatores)  # Mínimo 1 ponto
                else:
                    scores[ticker] = 1  # Score mínimo
                    
            except:
                # Verifica se é empresa problemática mesmo com erro
                if ticker in ['OIBR3.SA', 'OIBR4.SA']:
                    scores[ticker] = 0.001  # Praticamente zero
                else:
                    scores[ticker] = 1  # Score mínimo em caso de erro
        
        if not scores:
            return None
        
        # Remove empresas problemáticas dos scores
        empresas_excluir = ['OIBR3.SA', 'OIBR4.SA', 'AMER3.SA', 'IRBR3.SA']
        scores_filtrados = {k: v for k, v in scores.items() if k not in empresas_excluir}
        
        # Se sobrou apenas 1 ativo, distribui 100% para ele
        if len(scores_filtrados) <= 1:
            distribuicao = {list(scores_filtrados.keys())[0]: 100.0} if scores_filtrados else {}
        else:
            # Calcula distribuição baseada nos scores filtrados
            total_score = sum(scores_filtrados.values())
            distribuicao = {}
            
            for ticker, score in scores_filtrados.items():
                # Distribuição baseada no score, com limites
                percentual_base = (score / total_score) * 100
                
                # Aplica limites: mínimo 10%, máximo 60%
                percentual_final = max(10, min(60, percentual_base))
                distribuicao[ticker] = round(percentual_final, 1)
        
            # Normaliza para somar exatamente 100%
            total_distribuicao = sum(distribuicao.values())
            if total_distribuicao > 0:
                # Normaliza primeiro
                for ticker in distribuicao:
                    distribuicao[ticker] = (distribuicao[ticker] / total_distribuicao) * 100
                
                # Arredonda cada valor
                for ticker in distribuicao:
                    distribuicao[ticker] = round(distribuicao[ticker], 1)
                
                # Força soma = 100% exato
                soma_atual = sum(distribuicao.values())
                if abs(soma_atual - 100.0) > 0.01:
                    fator_correcao = 100.0 / soma_atual
                    for ticker in distribuicao:
                        distribuicao[ticker] = round(distribuicao[ticker] * fator_correcao, 1)
                    
                    # Ajuste final se ainda não for exato
                    soma_final = sum(distribuicao.values())
                    if abs(soma_final - 100.0) > 0.01:
                        maior_ticker = max(distribuicao.keys(), key=lambda k: distribuicao[k])
                        distribuicao[maior_ticker] = round(100.0 - sum(v for k, v in distribuicao.items() if k != maior_ticker), 1)
        
        return distribuicao
        
    except Exception:
        return None

def salvar_alocacao_ideal(email_usuario, ticker, percentual):
    """Salva alocação ideal para um ticker específico."""
    if not os.path.exists(ALOCACAO_FILE):
        df = pd.DataFrame(columns=['email_usuario', 'ticker', 'percentual_alvo'])
    else:
        df = pd.read_csv(ALOCACAO_FILE)
    
    # Remove entrada existente para este ticker e usuário
    df = df[~((df['email_usuario'] == email_usuario) & (df['ticker'] == ticker))]
    
    # Adiciona nova entrada
    if percentual > 0:
        nova_entrada = pd.DataFrame([{'email_usuario': email_usuario, 'ticker': ticker, 'percentual_alvo': percentual}])
        df = pd.concat([df, nova_entrada], ignore_index=True)
    
    df.to_csv(ALOCACAO_FILE, index=False)

def salvar_alocacao_ideal_usuario(email_usuario, df_alocacao):
    """Salva a alocação ideal completa de um usuário de forma robusta."""
    expected_cols = ['email_usuario', 'ticker', 'percentual_alvo']
    df_geral = pd.DataFrame(columns=expected_cols)

    if os.path.exists(ALOCACAO_FILE):
        try:
            df_lido = pd.read_csv(ALOCACAO_FILE)
            if not df_lido.empty:
                df_geral = df_lido
        except pd.errors.EmptyDataError:
            pass

    if 'email_usuario' in df_geral.columns:
        df_geral = df_geral[df_geral['email_usuario'] != email_usuario]

    df_alocacao_com_email = df_alocacao.copy()
    df_alocacao_com_email['email_usuario'] = email_usuario
    df_alocacao_com_email = df_alocacao_com_email[df_alocacao_com_email['percentual_alvo'] > 0]
    df_final = pd.concat([df_geral, df_alocacao_com_email], ignore_index=True)
    df_final.to_csv(ALOCACAO_FILE, index=False, columns=expected_cols)
    st.toast("Alocação ideal salva com sucesso!", icon="🎯")
    st.rerun()
# --- Funções Avançadas de Distribuição de Aporte ---
HISTORICO_APORTES_FILE = "historico_aportes.csv"

def salvar_aporte_historico(email_usuario, valor_total, distribuicao_dict, tipo="Manual"):
    """Salva aporte no histórico, garantindo a coluna 'tipo'."""
    try:
        # Define as colunas esperadas, incluindo 'tipo'
        colunas = ['email_usuario', 'data', 'valor', 'tipo', 'distribuicao']

        if not os.path.exists(HISTORICO_APORTES_FILE):
            # Cria um novo DataFrame com as colunas corretas se o arquivo não existir
            df = pd.DataFrame(columns=colunas)
        else:
            # Carrega o arquivo existente
            df = pd.read_csv(HISTORICO_APORTES_FILE)
            # Garante que a coluna 'tipo' exista no DataFrame carregado para evitar erros de concatenação
            if 'tipo' not in df.columns:
                df['tipo'] = "N/A" # Adiciona um valor padrão para dados antigos

        # Cria o DataFrame para o novo aporte com tipos explícitos
        novo_aporte = pd.DataFrame({
            'email_usuario': [email_usuario],
            'data': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
            'valor': [float(valor_total)],
            'tipo': [tipo],
            'distribuicao': [str(distribuicao_dict)]
        })

        # Concatena o DataFrame existente com o novo aporte
        df = pd.concat([df, novo_aporte], ignore_index=True)
        
        # Converte explicitamente os tipos de dados para evitar downcasting
        if 'valor' in df.columns:
            df['valor'] = df['valor'].astype(float)

        # Salva o arquivo CSV com a estrutura correta
        df.to_csv(HISTORICO_APORTES_FILE, index=False)
        return True
    except Exception as e:
        st.error(f"Erro ao salvar histórico de aporte: {e}")
        return False

def _calcular_scores_ativos(posicao_atual_df, alocacao_ideal_df, dados_carteira):
    """Função auxiliar para calcular os scores de cada ativo."""
    scores = {}
    valor_total_carteira = dados_carteira['valor_atual_total']

    for _, row in posicao_atual_df.iterrows():
        ticker = row['ticker']
        info = obter_dados_acao(ticker)
        if "erro" in info: continue

        # Score de Rebalanceamento
        aloc_ideal_row = alocacao_ideal_df[alocacao_ideal_df['ticker'] == ticker]
        percentual_ideal = aloc_ideal_row.iloc[0]['percentual_alvo'] if not aloc_ideal_row.empty else 0
        percentual_atual = (row['Valor Atual'] / valor_total_carteira) * 100 if valor_total_carteira > 0 else 0
        desbalanceamento = percentual_ideal - percentual_atual
        score_rebal = max(0, desbalanceamento) # Apenas considera se precisa de mais aporte

        # Score de Valor (P/L)
        pe = info.get('trailingPE')
        score_valor = 0
        if pe and 0 < pe < 40:
            score_valor = 1 / pe # Inverso do P/L, menor é melhor

        # Score de Qualidade (ROE)
        roe = info.get('returnOnEquity')
        score_qualidade = max(0, roe) if roe else 0

        # Score de Renda (DY)
        dy = info.get('dividendYield')
        score_renda = max(0, dy) if dy else 0

        scores[ticker] = {
            'rebalanceamento': score_rebal,
            'valor': score_valor,
            'qualidade': score_qualidade,
            'renda': score_renda,
            'desbalanceamento_raw': desbalanceamento
        }
    return scores

def _normalizar_scores(scores):
    """Normaliza os scores para uma escala de 0 a 100."""
    if not scores: return {}
    df_scores = pd.DataFrame.from_dict(scores, orient='index')
    df_normalizado = pd.DataFrame(index=df_scores.index)

    for col in df_scores.columns:
        if col == 'desbalanceamento_raw': continue
        min_val, max_val = df_scores[col].min(), df_scores[col].max()
        if max_val > min_val:
            df_normalizado[col] = 100 * (df_scores[col] - min_val) / (max_val - min_val)
        else:
            df_normalizado[col] = 50 # Valor neutro se todos forem iguais

    return df_normalizado.to_dict('index')

def calcular_distribuicao_aporte_inteligente(valor_aporte, posicao_atual_df, alocacao_ideal_df, dados_carteira, pesos_estrategia, valor_minimo=100):
    """Calcula distribuição inteligente de aporte com base em scores e estratégia do usuário."""
    if valor_aporte <= 0 or alocacao_ideal_df.empty:
        return None

    # 1. Calcular scores brutos para cada ativo
    scores_brutos = _calcular_scores_ativos(posicao_atual_df, alocacao_ideal_df, dados_carteira)
    if not scores_brutos:
        return {'erro': "Não foi possível obter dados para os ativos da carteira."}

    # 2. Normalizar scores para escala 0-100
    scores_normalizados = _normalizar_scores(scores_brutos)

    # 3. Calcular score final ponderado e filtrar ativos que não precisam de aporte
    scores_finais = {}
    for ticker, s_norm in scores_normalizados.items():
        if scores_brutos[ticker]['rebalanceamento'] > 0: # Apenas considera ativos que precisam de aporte
            score_final = (
                s_norm.get('rebalanceamento', 0) * pesos_estrategia['rebalanceamento'] +
                s_norm.get('valor', 0) * pesos_estrategia['valor'] +
                s_norm.get('qualidade', 0) * pesos_estrategia['qualidade'] +
                s_norm.get('renda', 0) * pesos_estrategia['renda']
            )
            scores_finais[ticker] = score_final

    # 4. Distribuir aporte proporcionalmente aos scores
    total_score = sum(scores_finais.values())
    if total_score == 0:
        return {'distribuicao': [], 'valor_total': 0, 'num_ativos': 0, 'valor_nao_utilizado': valor_aporte, 'impacto_rebalanceamento': 0}

    distribuicao = []
    valor_distribuido_total = 0
    for ticker, score in sorted(scores_finais.items(), key=lambda item: item[1], reverse=True):
        proporcao = score / total_score
        valor_alocar_ideal = valor_aporte * proporcao

        preco_atual = posicao_atual_df.loc[posicao_atual_df['ticker'] == ticker, 'Preço Atual'].iloc[0]
        if pd.notna(preco_atual) and preco_atual > 0:
            qtd_acoes = int(valor_alocar_ideal / preco_atual)
            valor_real = qtd_acoes * preco_atual

            if valor_real >= valor_minimo:
                desbalanceamento = scores_brutos[ticker]['desbalanceamento_raw']
                prioridade = "Alta" if desbalanceamento > 5 else "Média" if desbalanceamento > 0 else "Baixa"
                distribuicao.append({
                    "Ativo": ticker.replace('.SA', ''), "Valor (R$)": formatar_real(valor_real), "Valor Numérico": valor_real,
                    "Preço Atual (R$)": formatar_real(preco_atual), "Preço Numérico": preco_atual, "Quantidade": f"{qtd_acoes} ações",
                    "Quantidade Numérica": qtd_acoes, "Desbalanceamento": f"{desbalanceamento:+.1f}%", "Prioridade": prioridade
                })
                valor_distribuido_total += valor_real

    return {'distribuicao': distribuicao, 'valor_total': valor_distribuido_total, 'num_ativos': len(distribuicao),
            'valor_nao_utilizado': valor_aporte - valor_distribuido_total, 'impacto_rebalanceamento': (valor_distribuido_total / dados_carteira['valor_atual_total'] * 100) if dados_carteira['valor_atual_total'] > 0 else 0}

def carregar_historico_aportes(email_usuario):
    """Carrega histórico de aportes do usuário."""
    try:
        if not os.path.exists(HISTORICO_APORTES_FILE):
            return pd.DataFrame()
        df = pd.read_csv(HISTORICO_APORTES_FILE)
        if df.empty:
            return pd.DataFrame()
        return df[df['email_usuario'] == email_usuario].copy()
    except Exception as e:
        return pd.DataFrame()



# --- Funções de Backtesting ---
def pagina_dividendos():
    """Renderiza a página de dividendos recebidos."""
    st.header("💰 Dividendos Recebidos")
    email_usuario = st.session_state.usuario_logado['email']
    user_id = st.session_state.usuario_logado['id']
    
    # Carrega dados da carteira
    carteiras = db_manager.get_user_carteiras(user_id)
    if not carteiras:
        st.info("Sua carteira está vazia. Adicione transações na aba 'Minha Carteira' para ver dividendos.")
        return
    
    # Seletor de carteira
    if len(carteiras) > 1:
        lista_carteiras = {c['nome']: c['id'] for c in carteiras}
        if 'carteira_selecionada_id' not in st.session_state or st.session_state.carteira_selecionada_id not in lista_carteiras.values():
            st.session_state.carteira_selecionada_id = next(iter(lista_carteiras.values()))
        
        nome_carteira_selecionada = st.selectbox(
            "Selecione a Carteira:",
            options=lista_carteiras.keys(),
            index=list(lista_carteiras.values()).index(st.session_state.carteira_selecionada_id),
            key="dividendos_carteira_selector"
        )
        carteira_id = lista_carteiras[nome_carteira_selecionada]
        st.session_state.carteira_selecionada_id = carteira_id
    else:
        carteira_id = carteiras[0]['id']
    dados_carteira = calcular_dados_carteira(carteira_id)
    
    if dados_carteira.get("erro") == "Carteira vazia":
        st.info("Sua carteira está vazia. Adicione transações na aba 'Minha Carteira' para ver dividendos.")
        return
    
    carteira_df = dados_carteira.get('carteira_df')
    if carteira_df is None:
        st.error("Não foi possível carregar os dados de transações da carteira.")
        return

    posicao_atual_df = dados_carteira.get('posicao_atual_df')

    st.subheader("Resumo de Dividendos")
    total_dividendos = dados_carteira.get('total_dividendos_recebidos', 0)
    
    # Calcula métricas de YoC para o resumo
    yoc_medio = 0
    dy_atual_medio = 0
    total_dividendos_anuais_esperados = 0
    ativos_com_dividendos = 0
    
    if posicao_atual_df is not None and not posicao_atual_df.empty:
        yoc_valores = []
        dy_valores = []
        
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            preco_medio = row['preco_medio_ponderado']
            quantidade = row['quantidade_atual']
            
            try:
                ticker_obj = yf.Ticker(ticker)
                info = ticker_obj.info
                
                dividendo_anual = info.get('trailingAnnualDividendRate')
                preco_atual = info.get('currentPrice') or info.get('regularMarketPrice')
                
                if dividendo_anual and dividendo_anual > 0 and preco_medio > 0:
                    yoc = (dividendo_anual / preco_medio) * 100
                    dy_atual = (dividendo_anual / preco_atual) * 100 if preco_atual and preco_atual > 0 else 0
                    
                    yoc_valores.append(yoc)
                    dy_valores.append(dy_atual)
                    total_dividendos_anuais_esperados += quantidade * dividendo_anual
                    ativos_com_dividendos += 1
            except:
                continue
        
        if yoc_valores:
            yoc_medio = sum(yoc_valores) / len(yoc_valores)
            dy_atual_medio = sum(dy_valores) / len(dy_valores)
    
    # Exibe métricas em colunas
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Dividendos Recebidos", formatar_real(total_dividendos))
    
    with col2:
        if yoc_medio > 0:
            st.metric("YoC Médio da Carteira", f"{yoc_medio:.2f}%")
        else:
            st.metric("YoC Médio da Carteira", "N/A")
    
    with col3:
        if dy_atual_medio > 0:
            diferenca_media = yoc_medio - dy_atual_medio
            st.metric("DY Atual Médio", f"{dy_atual_medio:.2f}%", 
                     delta=f"{diferenca_media:+.2f}% vs YoC", 
                     delta_color="normal")
        else:
            st.metric("DY Atual Médio", "N/A")
    
    with col4:
        if total_dividendos_anuais_esperados > 0:
            st.metric("Dividendos Anuais Esperados", formatar_real(total_dividendos_anuais_esperados))
        else:
            st.metric("Dividendos Anuais Esperados", "N/A")
    
    # Seção Yield on Cost
    st.markdown("---")
    st.subheader("📈 Yield on Cost (YoC) por Ativo")
    st.info("💡 O Yield on Cost mostra quanto você está recebendo de dividendos hoje baseado no preço que pagou originalmente.")
    
    # Calcula YoC para cada ativo da carteira
    if posicao_atual_df is not None and not posicao_atual_df.empty:
        yoc_data = []
        
        for _, row in posicao_atual_df.iterrows():
            ticker = row['ticker']
            preco_medio = row['preco_medio_ponderado']
            quantidade = row['quantidade_atual']
            
            try:
                # Busca dados do ativo
                ticker_obj = yf.Ticker(ticker)
                info = ticker_obj.info
                
                dividendo_anual = info.get('trailingAnnualDividendRate')
                preco_atual = info.get('currentPrice') or info.get('regularMarketPrice')
                
                if dividendo_anual and dividendo_anual > 0 and preco_medio > 0:
                    # Calcula YoC
                    yoc = (dividendo_anual / preco_medio) * 100
                    
                    # Calcula DY atual para comparação
                    dy_atual = (dividendo_anual / preco_atual) * 100 if preco_atual and preco_atual > 0 else 0
                    
                    # Diferença entre YoC e DY atual
                    diferenca = yoc - dy_atual
                    
                    # Valor anual de dividendos baseado na posição atual
                    dividendos_anuais_esperados = quantidade * dividendo_anual
                    
                    # Calcula dividendos já recebidos para este ticker
                    dividendos_recebidos_ticker = 0
                    try:
                        transacoes_ticker = carteira_df[carteira_df['ticker'] == ticker].sort_values('data_compra')
                        dividends_hist = obter_dividendos_historicos_cached(ticker)
                        
                        if not dividends_hist.empty:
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
                                    dividendos_recebidos_ticker += posicao_acumulada * div_amount
                    except:
                        dividendos_recebidos_ticker = 0
                    
                    # Preço médio descontando dividendos recebidos por ação
                    dividendos_por_acao = dividendos_recebidos_ticker / quantidade if quantidade > 0 else 0
                    preco_medio_liquido = preco_medio - dividendos_por_acao
                    
                    # Formata preço médio líquido com cor verde se negativo
                    if preco_medio_liquido < 0:
                        preco_liquido_formatado = f"<span style='color:green'>R$ {preco_medio_liquido:.2f}</span>"
                    else:
                        preco_liquido_formatado = f"R$ {preco_medio_liquido:.2f}"
                    
                    yoc_data.append({
                        'Ticker': ticker.replace('.SA', ''),
                        'Preço Médio Pago': f"R$ {preco_medio:.2f}",
                        'Preço Médio Líquido': preco_liquido_formatado,
                        'Preço Atual': f"R$ {preco_atual:.2f}" if preco_atual else "N/A",
                        'Dividendo Anual': f"R$ {dividendo_anual:.4f}",
                        'Yield on Cost': f"{yoc:.2f}%",
                        'DY Atual': f"{dy_atual:.2f}%",
                        'Diferença': f"{diferenca:+.2f}%",
                        'Dividendos Anuais Esperados': f"R$ {dividendos_anuais_esperados:.2f}"
                    })
                    
            except Exception as e:
                # Em caso de erro, adiciona linha com dados limitados
                yoc_data.append({
                    'Ticker': ticker.replace('.SA', ''),
                    'Preço Médio Pago': f"R$ {preco_medio:.2f}",
                    'Preço Médio Líquido': f"R$ {preco_medio:.2f}",
                    'Preço Atual': "N/A",
                    'Dividendo Anual': "N/A",
                    'Yield on Cost': "N/A",
                    'DY Atual': "N/A",
                    'Diferença': "N/A",
                    'Dividendos Anuais Esperados': "N/A"
                })
        
        if yoc_data:
            df_yoc = pd.DataFrame(yoc_data)
            # Exibe o DataFrame permitindo HTML para mostrar cores
            st.markdown(df_yoc.to_html(escape=False, index=False), unsafe_allow_html=True)
            
            # Gráfico de YoC vs DY Atual
            st.subheader("📊 Comparação YoC vs DY Atual")
            
            # Prepara dados para o gráfico
            yoc_numerico = []
            dy_numerico = []
            tickers_grafico = []
            
            for item in yoc_data:
                if item['Yield on Cost'] != 'N/A' and item['DY Atual'] != 'N/A':
                    yoc_val = float(item['Yield on Cost'].replace('%', ''))
                    dy_val = float(item['DY Atual'].replace('%', ''))
                    yoc_numerico.append(yoc_val)
                    dy_numerico.append(dy_val)
                    tickers_grafico.append(item['Ticker'])
            
            if yoc_numerico and dy_numerico:
                import plotly.graph_objects as go
                
                fig = go.Figure()
                
                # Adiciona barras para YoC
                fig.add_trace(go.Bar(
                    name='Yield on Cost',
                    x=tickers_grafico,
                    y=yoc_numerico,
                    marker_color='lightblue'
                ))
                
                # Adiciona barras para DY Atual
                fig.add_trace(go.Bar(
                    name='DY Atual',
                    x=tickers_grafico,
                    y=dy_numerico,
                    marker_color='orange'
                ))
                
                fig.update_layout(
                    title='Yield on Cost vs Dividend Yield Atual',
                    xaxis_title='Ativos',
                    yaxis_title='Rendimento (%)',
                    barmode='group',
                    height=400
                )
                
                st.plotly_chart(fig, use_container_width=True)
            
            # Explicação do YoC
            with st.expander("ℹ️ Como interpretar o Yield on Cost"):
                st.markdown("""
                **Yield on Cost (YoC)** é uma métrica que mostra o rendimento atual dos dividendos baseado no preço que você pagou originalmente pelas ações.
                
                **Colunas da tabela:**
                - **Preço Médio Pago**: Preço médio ponderado das suas compras
                - **Preço Médio Líquido**: Preço médio descontando os dividendos já recebidos por ação
                - **Preço Atual**: Cotação atual do ativo
                - **Yield on Cost**: Rendimento baseado no preço original de compra
                
                **Como interpretar:**
                - **YoC > DY Atual**: Você comprou as ações por um preço melhor que o atual, ou a empresa aumentou os dividendos
                - **YoC < DY Atual**: O preço das ações subiu mais que o crescimento dos dividendos, ou você comprou caro
                - **Preço Líquido < Preço Pago**: Os dividendos já "pagaram" parte do seu investimento original
                
                **Exemplo:**
                - Você comprou ITUB4 por R$ 25,00
                - Já recebeu R$ 3,00 de dividendos por ação ao longo do tempo
                - Preço Líquido = R$ 22,00 (25,00 - 3,00)
                - Hoje a ação vale R$ 30,00 e paga R$ 2,00 de dividendo anual
                - Seu YoC = (2,00 ÷ 25,00) × 100 = 8,0%
                - DY Atual = (2,00 ÷ 30,00) × 100 = 6,7%
                - **Interpretação**: Seu custo real é R$ 22,00 pois os dividendos já "pagaram" R$ 3,00 do investimento
                
                **Cores no gráfico:**
                - **Azul claro**: Yield on Cost (baseado no seu preço de compra)
                - **Laranja**: Dividend Yield atual (baseado no preço atual da ação)
                """)
        else:
            st.info("Não foi possível calcular o Yield on Cost para os ativos da carteira.")
    else:
        st.info("Nenhum ativo encontrado na carteira atual.")
    
    st.markdown("---")

    st.subheader("📊 Detalhamento de Dividendos por Ativo")
    
    all_tickers = carteira_df['ticker'].unique().tolist()
    dividendos_por_ativo = []
    
    for ticker in all_tickers:
        # Busca apenas dividendos reais (não preços diários)
        try:
            ticker_obj = yf.Ticker(ticker)
            all_payments = ticker_obj.dividends  # Usa apenas dividends, não history
            
            if all_payments.index.tz is not None:
                all_payments.index = all_payments.index.tz_localize(None)
        except:
            all_payments = pd.Series(dtype=float)
        
        if all_payments.empty:
            st.write(f"❌ Nenhum pagamento encontrado para {ticker}")
            continue
        
        transacoes_ticker = carteira_df[carteira_df['ticker'] == ticker].sort_values('data_compra')
        total_ticker = 0.0
        
        for div_date, div_amount in all_payments.items():
            div_date_naive = pd.to_datetime(div_date).tz_localize(None)
            posicao_acumulada = 0
            
            for _, transacao in transacoes_ticker.iterrows():
                transacao_data = pd.to_datetime(transacao['data_compra'])
                if transacao['tipo'] == 'Compra' and transacao_data <= div_date_naive:
                    posicao_acumulada += transacao['quantidade']
                elif transacao['tipo'] == 'Venda' and transacao_data < div_date_naive:
                    posicao_acumulada -= transacao['quantidade']
            
            # Debug para MRFG3
            if ticker == 'MRFG3.SA':
                st.write(f"**Verificando dividendo:**")
                st.write(f"Data: {div_date_naive.strftime('%d/%m/%Y')}")
                st.write(f"Valor: R$ {div_amount:.8f}")
                st.write(f"Posição calculada: {posicao_acumulada}")
                st.write(f"Transações consideradas:")
                for _, t in transacoes_ticker.iterrows():
                    data_t = pd.to_datetime(t['data_compra'])
                    if t['tipo'] == 'Compra' and data_t < div_date_naive:
                        st.write(f"  - Compra: {data_t.strftime('%d/%m/%Y')} - {t['quantidade']} ações")
                    elif t['tipo'] == 'Venda' and data_t <= div_date_naive:
                        st.write(f"  - Venda: {data_t.strftime('%d/%m/%Y')} - {t['quantidade']} ações")
                st.write("---")
            
            # Só processa dividendos com valor > 0
            if posicao_acumulada > 0 and div_amount > 0.0001:
                dividendo_recebido = posicao_acumulada * div_amount
                total_ticker += dividendo_recebido
                # Estima data de pagamento (geralmente 30-45 dias após data com)
                data_pagamento_estimada = div_date_naive + pd.DateOffset(days=35)
                
                # Classifica tipo de provento baseado no valor e frequência
                # JCP: valores maiores (>R$ 0,30) ou valores muito altos
                tipo_provento = "JCP" if div_amount > 0.30 else "Dividendos"
                
                dividendos_por_ativo.append({
                    'Ticker': ticker.replace('.SA', ''),
                    'Tipo': tipo_provento,
                    'Data Com': div_date_naive.strftime('%d/%m/%Y'),
                    'Data Pagamento': data_pagamento_estimada.strftime('%d/%m/%Y'),
                    'Ações': int(posicao_acumulada),
                    'Valor por Ação': f"R$ {div_amount:.4f}",
                    'Total Recebido': f"R$ {dividendo_recebido:.2f}"
                })
    
    if dividendos_por_ativo:
        df_dividendos = pd.DataFrame(dividendos_por_ativo)
        st.dataframe(df_dividendos, use_container_width=True, hide_index=True)
        
        # Gráfico por ticker
        st.subheader("📊 Distribuição de Dividendos por Ativo")
        df_por_ticker = df_dividendos.groupby('Ticker')['Total Recebido'].apply(lambda x: x.str.replace('R$ ', '').str.replace(',', '').astype(float).sum()).reset_index()
        df_por_ticker['Total Recebido'] = df_por_ticker['Total Recebido'].apply(lambda x: f"R$ {x:.2f}")
        
        fig_pie = px.pie(df_por_ticker, values=df_por_ticker['Total Recebido'].str.replace('R$ ', '').str.replace(',', '').astype(float), 
                        names='Ticker', title='Distribuição de Dividendos Recebidos por Ativo')
        st.plotly_chart(fig_pie, use_container_width=True)
        
        # Adiciona informações sobre o total
        total_dividendos_tabela = df_por_ticker['Total Recebido'].str.replace('R$ ', '').str.replace(',', '').astype(float).sum()
        st.info(f"💰 **Total geral de dividendos recebidos:** {formatar_real(total_dividendos_tabela)}")
    else:
        st.info("Nenhum dividendo encontrado para os ativos da sua carteira.")
    
    # Adiciona rodapé
    st.markdown("""
    <p style='text-align: center; font-size: 0.8em;'>
        <a href='https://github.com/leandrovcorrea' target='_blank' style='color: blue; text-decoration: none; display: inline-flex; align-items: center;'>
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 5px;">
                <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38C13.71 14.53 16 11.54 16 8c0-4.42-3.58-8-8-8"/>
            </svg>
            Criado por Leandrovcorrea
        </a>
    </p>
    """, unsafe_allow_html=True)

def criar_usuario_teste():
    """Cria o usuário de teste se não existir."""
    try:
        # Verifica se o usuário de teste já existe
        if not autenticar_usuario("teste@dinheirosmart.com", "teste123"):
            # Cria o usuário de teste
            from datetime import date
            salvar_usuario("teste@dinheirosmart.com", "teste123", "Usuário Teste", date(1990, 1, 1))
            
            # Cria uma carteira para o usuário de teste
            dados_usuario = obter_dados_usuario("teste@dinheirosmart.com")
            if dados_usuario:
                user_id = dados_usuario['id']
                # Cria carteira padrão
                db_manager.create_carteira(user_id, "Carteira Teste")
    except Exception:
        pass  # Ignora erros na criação do usuário de teste

def main():
    st.set_page_config(page_title="Dinheiro $mart", layout="wide", page_icon="💰")
    
    # Cria usuário de teste automaticamente
    criar_usuario_teste()
    
    # Inicialização do estado da sessão (DEVE SER PRIMEIRO)
    if 'usuario_logado' not in st.session_state: st.session_state.usuario_logado = None
    if 'auth_page' not in st.session_state: st.session_state.auth_page = "login"
    if 'ticker_analisado' not in st.session_state: st.session_state.ticker_analisado = ""
    if 'active_tab_index' not in st.session_state: st.session_state.active_tab_index = 0
    
    # Header mais amigável
    if st.session_state.usuario_logado is not None:
        # Header com botão de logout quando logado
        col1, col2, col3 = st.columns([1, 6, 1])
        with col1:
            st.empty()
        with col2:
            st.markdown("""
                <div style="text-align: center; padding: 1rem; background: linear-gradient(90deg, #1f2937 0%, #374151 100%); border-radius: 10px;">
                    <h1 style="color: #10b981; font-size: 3rem; margin: 0;">💰 Dinheiro $mart</h1>
                    <p style="color: #d1d5db; font-size: 1.2rem; margin: 0.5rem 0;">Sua ferramenta completa para investimentos inteligentes</p>
                    <p style="color: #9ca3af; font-size: 0.9rem; margin: 0;">✨ Análise • 📊 Gestão • 🎯 Estratégias</p>
                </div>
            """, unsafe_allow_html=True)
        with col3:
            nome_usuario = st.session_state.usuario_logado['nome']
            st.markdown(f"**       Olá, {nome_usuario}!**")
            if st.button("🚪 Sair", use_container_width=True, type="secondary"):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
    else:
        # Header normal quando não logado
        st.markdown("""
            <div style="text-align: center; padding: 1rem; background: linear-gradient(90deg, #1f2937 0%, #374151 100%); border-radius: 10px; margin-bottom: 2rem;">
                <h1 style="color: #10b981; font-size: 3rem; margin: 0;">💰 Dinheiro $mart</h1>
                <p style="color: #d1d5db; font-size: 1.2rem; margin: 0.5rem 0;">Sua ferramenta completa para investimentos inteligentes</p>
                <p style="color: #9ca3af; font-size: 0.9rem; margin: 0;">✨ Análise • 📊 Gestão • 🎯 Estratégias</p>
            </div>
        """, unsafe_allow_html=True)

    # Inject custom CSS for tab font size and hide sidebar when logged in
    st.markdown("""
        <style>
        [data-testid="stTabs"] button {
            font-size: 1.1em;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Hide sidebar automatically when user is logged in
    if st.session_state.usuario_logado is not None:
        st.markdown("""
            <style>
            [data-testid="stSidebar"] {
                display: none;
            }
            [data-testid="stSidebarNav"] {
                display: none;
            }
            .css-1d391kg {
                display: none;
            }
            </style>
        """, unsafe_allow_html=True)

    if st.session_state.usuario_logado is None:
        # Interface de boas-vindas mais amigável
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("""
                <div style="text-align: center; padding: 2rem; background: #f8fafc; border-radius: 15px; border: 2px solid #e2e8f0;">
                    <h2 style="color: #1e40af; margin-bottom: 1rem;">🚀 Bem-vindo ao Dinheiro $mart!</h2>
                    <p style="font-size: 1.1rem; color: #475569; margin-bottom: 1.5rem;">Transforme sua forma de investir com nossa plataforma intuitiva</p>
                    <div style="display: flex; justify-content: space-around; margin: 1.5rem 0;">
                        <div style="text-align: center;">
                            <div style="font-size: 2rem; margin-bottom: 0.5rem;">📊</div>
                            <p style="font-size: 0.9rem; color: #64748b;">Análise Completa</p>
                        </div>
                        <div style="text-align: center;">
                            <div style="font-size: 2rem; margin-bottom: 0.5rem;">💼</div>
                            <p style="font-size: 0.9rem; color: #64748b;">Gestão de Carteira</p>
                        </div>
                        <div style="text-align: center;">
                            <div style="font-size: 2rem; margin-bottom: 0.5rem;">🎯</div>
                            <p style="font-size: 0.9rem; color: #64748b;">Estratégias Testadas</p>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
        with st.sidebar:
            st.markdown("""
                <div style="text-align: center; padding: 1rem; background: #dbeafe; border-radius: 10px; margin-bottom: 1rem;">
                    <h3 style="color: #1e40af; margin: 0;">🔑 Acesso à Plataforma</h3>
                </div>
            """, unsafe_allow_html=True)
            
            if st.session_state.auth_page == "login":
                pagina_login()
            elif st.session_state.auth_page == "criar_conta":
                pagina_criar_conta()
            elif st.session_state.auth_page == "recuperar_senha":
                pagina_recuperar_senha()
        st.markdown("""
    <p style='text-align: center; font-size: 0.8em;'>
        <a href='https://github.com/leandrovcorrea' target='_blank' style='color: blue; text-decoration: none; display: inline-flex; align-items: center;'>
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 5px;">
                <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38C13.71 14.53 16 11.54 16 8c0-4.42-3.58-8-8-8"/>
            </svg>
            Criado por Leandrovcorrea
        </a>
    </p>
    """, unsafe_allow_html=True)
    else:
        
        # Abas com descrições mais amigáveis
        tab_names = [
            "🏠 Painel Principal", 
            "💼 Meus Investimentos", 
            "💰 Meus Dividendos", 
            "👁️ Lista de Acompanhamento", 
            "📊 Analisar Ações", 
            "📈 Análise do Mercado", 
            "🧪 Testar Estratégias",
            "🧮 Renda Fixa",
            "🔥 Juros Compostos",
            "❓ Ajuda e Tutorial"
        ]
        
        # Verifica se há redirecionamento pendente
        if 'redirect_to_tab' in st.session_state:
            if st.session_state.redirect_to_tab == "analyze":
                st.session_state.active_tab = 4
            elif st.session_state.redirect_to_tab == "portfolio":
                st.session_state.active_tab = 1
            elif st.session_state.redirect_to_tab == "help":
                st.session_state.active_tab = 9 # Adjusted index
            del st.session_state.redirect_to_tab
 
        tabs = st.tabs(tab_names)
 
        with tabs[0]: 
            from ui_components import show_welcome_card, show_feature_cards
            show_welcome_card()
            show_feature_cards()
            pagina_dashboard()
        with tabs[1]: pagina_carteira()
        with tabs[2]: pagina_dividendos()
        with tabs[3]: pagina_watchlist()
        with tabs[4]: 
            analysis_mode = st.selectbox(
                "Escolha o tipo de análise:",
                ["📊 Análise Fundamentalista", "🤖 Análise com Inteligência Artificial"]
            )
            
            if "Inteligência Artificial" in analysis_mode:
                try:
                    # Verificar se sklearn está instalado
                    try:
                        import sklearn
                        from ml_predictor import show_ml_portfolio_analysis
                        show_ml_portfolio_analysis()
                    except ImportError:
                        st.error("📦 Biblioteca 'scikit-learn' não encontrada para recursos de IA.")
                        st.info("Você pode instalá-la com: pip install scikit-learn")
                        pagina_analise()
                except Exception as e:
                    st.error(f"Erro ao carregar módulos de IA: {e}")
                    pagina_analise()
            else:
                pagina_analise()
        with tabs[5]: 
            try:
                from market_analysis import render_market_analysis, render_sector_analysis
                
                analysis_type = st.radio(
                    "Selecione a Análise:",
                    ["Visão Geral do Mercado", "Análise Setorial"],
                    horizontal=True,
                    label_visibility="collapsed"
                )

                if analysis_type == "Visão Geral do Mercado":
                    render_market_analysis()
                else:
                    render_sector_analysis()

            except ImportError:
                st.error("Módulo de análise de mercado (market_analysis.py) não encontrado.")
            except Exception as e:
                st.error(f"Ocorreu um erro ao carregar a análise de mercado: {e}")

        with tabs[6]: 
            try:
                from backtesting_avancado import pagina_backtesting_avancado
                pagina_backtesting_avancado()
            except ImportError:
                st.error("Módulo de backtesting avançado (backtesting_avancado.py) não encontrado.")
            except Exception as e:
                st.error(f"Ocorreu um erro ao carregar o backtesting: {e}")
        
        with tabs[7]:
            if RENDA_FIXA_AVAILABLE:
                render_renda_fixa_calculator()
            else:
                st.error("Módulo da calculadora de renda fixa não disponível.")

        with tabs[8]:
            if JUROS_COMPOSTOS_AVAILABLE:
                render_juros_compostos_calculator()
            else:
                st.error("Módulo da calculadora de juros compostos não disponível.")

        with tabs[9]: 
            st.markdown("""
                <div style="text-align: center; padding: 2rem; background: #f8fafc; border-radius: 15px; margin-bottom: 2rem;">
                    <h2 style="color: #1e40af;">🎓 Central de Ajuda</h2>
                    <p style="color: #64748b; font-size: 1.1rem;">Tudo que você precisa para começar a investir com confiança</p>
                </div>
            """, unsafe_allow_html=True)
            
            try:
                from beginner_guide import show_beginner_tutorial, show_common_mistakes
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    if st.button("🎓 Tutorial Iniciantes", use_container_width=True, type="primary"):
                        st.session_state.help_mode = "beginner"
                
                with col2:
                    if st.button("⚡ Dicas Rápidas", use_container_width=True):
                        st.session_state.help_mode = "tips"
                
                with col3:
                    if st.button("⚠️ Erros Comuns", use_container_width=True):
                        st.session_state.help_mode = "mistakes"
                
                with col4:
                    if st.button("📖 Glossário", use_container_width=True):
                        st.session_state.help_mode = "glossary"
                
                if 'help_mode' not in st.session_state:
                    st.session_state.help_mode = "beginner"
                
                st.markdown("---")
                
                if st.session_state.help_mode == "beginner":
                    show_beginner_tutorial()
                elif st.session_state.help_mode == "mistakes":
                    show_common_mistakes()
                elif st.session_state.help_mode == "tips":
                    try:
                        from user_guide import show_quick_tips
                        show_quick_tips()
                    except:
                        st.info("🚧 Seção em desenvolvimento")
                else:
                    try:
                        from user_guide import show_glossary
                        show_glossary()
                    except:
                        st.info("🚧 Seção em desenvolvimento")
            except ImportError:
                st.error("😔 Módulo de ajuda não encontrado. Entre em contato com o suporte.")
            except Exception as e:
                st.error(f"😔 Erro ao carregar a ajuda: {e}")
 
    # Seta para voltar ao topo
    st.markdown("""
        <style>
        #voltar-topo-btn {
            position: fixed;
            bottom: 40px;
            right: 40px;
            z-index: 9999;
            background: #2563eb;
            color: white;
            border: none;
            border-radius: 50%;
            width: 56px;
            height: 56px;
            font-size: 2rem;
            box-shadow: 0 2px 8px rgba(0,0,0,0.2);
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            opacity: 0;
            visibility: hidden;
            transition: opacity 0.3s ease-in-out, visibility 0s linear 0.3s;
        }
        #voltar-topo-btn.show {
            opacity: 1;
            visibility: visible;
            transition: opacity 0.3s ease-in-out, visibility 0s linear 0s;
        }
        #voltar-topo-btn svg {
            width: 100%;
            height: 100%;
            fill: currentColor;
        }
        </style>
        <button id="voltar-topo-btn" title="Voltar ao topo">
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
                <path d="M12 2L2 12h7v10h6V12h7L12 2z"/>
            </svg>
        </button>
        <script>
            const btn = document.getElementById('voltar-topo-btn');
            if (btn) {
                btn.addEventListener('click', function() {
                    window.scrollTo({top: 0, behavior: 'smooth'});
                });
                window.addEventListener('scroll', function() {
                    if (document.documentElement.scrollTop > 200) {
                        btn.classList.add('show');
                    } else {
                        btn.classList.remove('show');
                    }
                });
            }
        </script>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()