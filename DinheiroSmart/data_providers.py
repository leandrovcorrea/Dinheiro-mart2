"""
Provedores de dados financeiros profissionais
Integração com múltiplas fontes de dados
"""
import yfinance as yf
import requests
import pandas as pd
import logging
from datetime import datetime, timedelta
import time
from typing import Dict, Optional, List
import streamlit as st

logger = logging.getLogger(__name__)

class DataProvider:
    """Classe base para provedores de dados"""
    
    def __init__(self, name: str, priority: int = 1):
        self.name = name
        self.priority = priority
        self.last_request_time = 0
        self.rate_limit_delay = 1  # segundos entre requests
    
    def _rate_limit(self):
        """Implementa rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - time_since_last)
        self.last_request_time = time.time()
    
    def get_stock_data(self, ticker: str) -> Optional[Dict]:
        """Método abstrato para obter dados de ações"""
        raise NotImplementedError
    
    def is_available(self) -> bool:
        """Verifica se o provedor está disponível"""
        return True

class YFinanceProvider(DataProvider):
    """Provedor Yahoo Finance (gratuito)"""
    
    def __init__(self):
        super().__init__("Yahoo Finance", priority=3)
        self.rate_limit_delay = 0.5
    
    def get_stock_data(self, ticker: str) -> Optional[Dict]:
        """Obtém dados do Yahoo Finance"""
        try:
            self._rate_limit()
            
            ticker_obj = yf.Ticker(ticker)
            info = ticker_obj.info
            history = ticker_obj.history(period="1d")
            
            if history.empty:
                return None
            
            return {
                'symbol': ticker,
                'price': history['Close'].iloc[-1],
                'volume': history['Volume'].iloc[-1],
                'market_cap': info.get('marketCap'),
                'pe_ratio': info.get('trailingPE'),
                'dividend_yield': info.get('dividendYield'),
                'source': self.name,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Erro no Yahoo Finance para {ticker}: {e}")
            return None

class AlphaVantageProvider(DataProvider):
    """Provedor Alpha Vantage (API key necessária)"""
    
    def __init__(self, api_key: str = None):
        super().__init__("Alpha Vantage", priority=2)
        self.api_key = api_key or st.secrets.get("alpha_vantage_api_key")
        self.base_url = "https://www.alphavantage.co/query"
        self.rate_limit_delay = 12  # 5 requests per minute
    
    def is_available(self) -> bool:
        return self.api_key is not None
    
    def get_stock_data(self, ticker: str) -> Optional[Dict]:
        """Obtém dados do Alpha Vantage"""
        if not self.is_available():
            return None
        
        try:
            self._rate_limit()
            
            params = {
                'function': 'GLOBAL_QUOTE',
                'symbol': ticker,
                'apikey': self.api_key
            }
            
            response = requests.get(self.base_url, params=params, timeout=10)
            data = response.json()
            
            if 'Global Quote' not in data:
                return None
            
            quote = data['Global Quote']
            
            return {
                'symbol': ticker,
                'price': float(quote.get('05. price', 0)),
                'volume': int(quote.get('06. volume', 0)),
                'change_percent': quote.get('10. change percent', '0%'),
                'source': self.name,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Erro no Alpha Vantage para {ticker}: {e}")
            return None

class BrApiProvider(DataProvider):
    """Provedor BrAPI para dados brasileiros"""
    
    def __init__(self):
        super().__init__("BrAPI", priority=1)
        self.base_url = "https://brapi.dev/api"
        self.rate_limit_delay = 1
    
    def get_stock_data(self, ticker: str) -> Optional[Dict]:
        """Obtém dados da BrAPI"""
        try:
            self._rate_limit()
            
            # Remove .SA para BrAPI
            clean_ticker = ticker.replace('.SA', '')
            
            url = f"{self.base_url}/quote/{clean_ticker}"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if 'results' not in data or not data['results']:
                return None
            
            result = data['results'][0]
            
            return {
                'symbol': ticker,
                'price': result.get('regularMarketPrice'),
                'volume': result.get('regularMarketVolume'),
                'market_cap': result.get('marketCap'),
                'pe_ratio': result.get('priceEarningsRatio'),
                'dividend_yield': result.get('dividendYield'),
                'source': self.name,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Erro na BrAPI para {ticker}: {e}")
            return None

class DataAggregator:
    """Agregador de dados de múltiplas fontes"""
    
    def __init__(self):
        self.providers = []
        self.cache = {}
        self.cache_duration = timedelta(minutes=5)
        
        # Inicializa provedores
        self.providers.append(BrApiProvider())
        self.providers.append(AlphaVantageProvider())
        self.providers.append(YFinanceProvider())
        
        # Ordena por prioridade
        self.providers.sort(key=lambda x: x.priority)
    
    def get_stock_data(self, ticker: str, use_cache: bool = True) -> Optional[Dict]:
        """Obtém dados de ações usando múltiplas fontes"""
        
        # Verifica cache
        if use_cache and ticker in self.cache:
            cached_data, cached_time = self.cache[ticker]
            if datetime.now() - cached_time < self.cache_duration:
                return cached_data
        
        # Tenta cada provedor em ordem de prioridade
        for provider in self.providers:
            if not provider.is_available():
                continue
            
            try:
                data = provider.get_stock_data(ticker)
                if data and data.get('price'):
                    # Armazena no cache
                    self.cache[ticker] = (data, datetime.now())
                    return data
                    
            except Exception as e:
                logger.warning(f"Falha no provedor {provider.name}: {e}")
                continue
        
        logger.error(f"Nenhum provedor conseguiu obter dados para {ticker}")
        return None
    
    def get_multiple_stocks(self, tickers: List[str]) -> Dict[str, Dict]:
        """Obtém dados de múltiplas ações"""
        results = {}
        
        for ticker in tickers:
            data = self.get_stock_data(ticker)
            if data:
                results[ticker] = data
        
        return results
    
    def validate_data_quality(self, data: Dict) -> bool:
        """Valida qualidade dos dados recebidos"""
        required_fields = ['symbol', 'price', 'timestamp']
        
        for field in required_fields:
            if field not in data or data[field] is None:
                return False
        
        # Verifica se o preço é válido
        try:
            price = float(data['price'])
            if price <= 0:
                return False
        except (ValueError, TypeError):
            return False
        
        # Verifica se os dados não são muito antigos
        if isinstance(data['timestamp'], datetime):
            age = datetime.now() - data['timestamp']
            if age > timedelta(hours=24):
                return False
        
        return True
    
    def get_provider_status(self) -> List[Dict]:
        """Retorna status de todos os provedores"""
        status = []
        
        for provider in self.providers:
            status.append({
                'name': provider.name,
                'priority': provider.priority,
                'available': provider.is_available(),
                'last_request': provider.last_request_time
            })
        
        return status

# Instância global do agregador
data_aggregator = DataAggregator()