import yfinance as yf
import requests
import pandas as pd
from datetime import datetime, timedelta
import logging
from typing import Dict, Optional, List
from services.cache_service import cache
from services.rate_limiter import rate_limiter
import os

logger = logging.getLogger(__name__)

class ProfessionalDataService:
    def __init__(self):
        self.alpha_vantage_key = os.getenv("ALPHA_VANTAGE_API_KEY")
        self.fmp_key = os.getenv("FINANCIAL_MODELING_PREP_API_KEY")
        self.backup_sources = ['yfinance', 'alpha_vantage', 'fmp']
    
    def get_stock_data(self, ticker: str, use_cache: bool = True) -> Optional[Dict]:
        """Get stock data with multiple source fallback"""
        if use_cache:
            cached_data = cache.get_market_data(ticker)
            if cached_data:
                return cached_data
        
        # Check rate limit
        if not rate_limiter.is_allowed(f"data_api_{ticker}"):
            logger.warning(f"Rate limit exceeded for {ticker}")
            return None
        
        data = None
        for source in self.backup_sources:
            try:
                if source == 'yfinance':
                    data = self._get_yfinance_data(ticker)
                elif source == 'alpha_vantage' and self.alpha_vantage_key:
                    data = self._get_alpha_vantage_data(ticker)
                elif source == 'fmp' and self.fmp_key:
                    data = self._get_fmp_data(ticker)
                
                if data:
                    # Cache successful result
                    cache.cache_market_data(ticker, data, expire_minutes=15)
                    logger.info(f"Data retrieved for {ticker} from {source}")
                    return data
                    
            except Exception as e:
                logger.warning(f"Failed to get data for {ticker} from {source}: {e}")
                continue
        
        logger.error(f"Failed to get data for {ticker} from all sources")
        return None
    
    def _get_yfinance_data(self, ticker: str) -> Dict:
        """Get data from yfinance"""
        stock = yf.Ticker(ticker)
        info = stock.info
        
        # Get historical data
        hist = stock.history(period="1y")
        dividends = stock.dividends
        
        return {
            'symbol': ticker,
            'currentPrice': info.get('currentPrice') or info.get('regularMarketPrice'),
            'trailingEps': info.get('trailingEps'),
            'bookValue': info.get('bookValue'),
            'dividendYield': info.get('dividendYield'),
            'peRatio': info.get('trailingPE'),
            'pbRatio': info.get('priceToBook'),
            'roe': info.get('returnOnEquity'),
            'debtToEquity': info.get('debtToEquity'),
            'evToEbitda': info.get('enterpriseToEbitda'),
            'marketCap': info.get('marketCap'),
            'volume': info.get('volume'),
            'avgVolume': info.get('averageVolume'),
            'beta': info.get('beta'),
            'fiftyTwoWeekHigh': info.get('fiftyTwoWeekHigh'),
            'fiftyTwoWeekLow': info.get('fiftyTwoWeekLow'),
            'historicalData': hist.to_dict('records') if not hist.empty else [],
            'dividendHistory': dividends.to_dict() if not dividends.empty else {},
            'source': 'yfinance'
        }
    
    def _get_alpha_vantage_data(self, ticker: str) -> Dict:
        """Get data from Alpha Vantage API"""
        base_url = "https://www.alphavantage.co/query"
        
        # Get quote data
        params = {
            'function': 'GLOBAL_QUOTE',
            'symbol': ticker,
            'apikey': self.alpha_vantage_key
        }
        
        response = requests.get(base_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if 'Global Quote' not in data:
            raise ValueError("Invalid response from Alpha Vantage")
        
        quote = data['Global Quote']
        
        return {
            'symbol': ticker,
            'currentPrice': float(quote.get('05. price', 0)),
            'volume': int(quote.get('06. volume', 0)),
            'source': 'alpha_vantage'
        }
    
    def _get_fmp_data(self, ticker: str) -> Dict:
        """Get data from Financial Modeling Prep API"""
        base_url = f"https://financialmodelingprep.com/api/v3/quote/{ticker}"
        
        params = {'apikey': self.fmp_key}
        
        response = requests.get(base_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if not data:
            raise ValueError("No data from FMP")
        
        quote = data[0]
        
        return {
            'symbol': ticker,
            'currentPrice': quote.get('price'),
            'volume': quote.get('volume'),
            'marketCap': quote.get('marketCap'),
            'peRatio': quote.get('pe'),
            'eps': quote.get('eps'),
            'source': 'fmp'
        }
    
    def get_multiple_quotes(self, tickers: List[str]) -> Dict[str, Dict]:
        """Get quotes for multiple tickers efficiently"""
        results = {}
        
        for ticker in tickers:
            data = self.get_stock_data(ticker)
            if data:
                results[ticker] = data
        
        return results
    
    def validate_data_quality(self, data: Dict) -> bool:
        """Validate data quality and completeness"""
        required_fields = ['symbol', 'currentPrice']
        
        for field in required_fields:
            if field not in data or data[field] is None:
                return False
        
        # Check for reasonable price values
        price = data.get('currentPrice', 0)
        if price <= 0 or price > 1000000:  # Sanity check
            return False
        
        return True
    
    def get_market_status(self) -> Dict:
        """Get market status information"""
        try:
            # Get market hours from yfinance
            spy = yf.Ticker("SPY")
            info = spy.info
            
            return {
                'market_state': info.get('marketState', 'UNKNOWN'),
                'regular_market_time': info.get('regularMarketTime'),
                'pre_market_time': info.get('preMarketTime'),
                'post_market_time': info.get('postMarketTime'),
                'timezone': info.get('timeZoneFullName', 'America/New_York')
            }
        except Exception as e:
            logger.error(f"Failed to get market status: {e}")
            return {'market_state': 'UNKNOWN'}

data_service = ProfessionalDataService()