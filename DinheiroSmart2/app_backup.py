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
    from market_analysis import render_market_analysis, render_sector_analysis
    MARKET_ANALYSIS_AVAILABLE = True
except ImportError:
    MARKET_ANALYSIS_AVAILABLE = False
    def render_market_analysis():
        st.error("Módulo de análise de mercado não disponível")
    def render_sector_analysis():
        st.error("Módulo de análise setorial não disponível")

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