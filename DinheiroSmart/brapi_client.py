"""
Cliente para API da Brapi - Dados financeiros brasileiros
"""
import requests
import pandas as pd
from datetime import datetime, timedelta
import streamlit as st

class BrapiClient:
    def __init__(self, api_key="sBVGQu4G44CVC2tEpx84rz"):
        self.api_key = api_key
        self.base_url = "https://brapi.dev/api"
        self.headers = {"Authorization": f"Bearer {api_key}"}
    
    def get_quote(self, ticker):
        """Obtém cotação atual de um ativo"""
        try:
            # Remove .SA se presente
            clean_ticker = ticker.replace('.SA', '')
            
            url = f"{self.base_url}/quote/{clean_ticker}"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if 'results' in data and len(data['results']) > 0:
                    return data['results'][0]
            return None
        except Exception as e:
            st.error(f"Erro ao buscar cotação: {e}")
            return None
    
    def get_historical_data(self, ticker, start_date, end_date):
        """Obtém dados históricos de um ativo"""
        try:
            # Remove .SA se presente
            clean_ticker = ticker.replace('.SA', '')
            
            # Converte datas para string no formato esperado
            if isinstance(start_date, datetime):
                start_str = start_date.strftime('%Y-%m-%d')
            else:
                start_str = str(start_date)
                
            if isinstance(end_date, datetime):
                end_str = end_date.strftime('%Y-%m-%d')
            else:
                end_str = str(end_date)
            
            url = f"{self.base_url}/quote/{clean_ticker}/historical"
            params = {
                'from': start_str,
                'to': end_str,
                'interval': '1d'
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            
            if response.status_code != 200:
                raise Exception(f"API retornou status {response.status_code}: {response.text}")
            
            # Verifica se a resposta tem conteúdo
            if not response.text.strip():
                raise Exception("Resposta vazia da API")
            
            try:
                data = response.json()
            except ValueError as e:
                raise Exception(f"Erro ao decodificar JSON: {e}. Resposta: {response.text[:200]}")
            
            if 'results' not in data:
                raise Exception(f"Campo 'results' não encontrado na resposta: {data}")
            
            if not data['results'] or len(data['results']) == 0:
                raise Exception(f"Nenhum resultado encontrado para o ticker {clean_ticker}")
            
            historical_data = data['results'][0].get('historicalDataPrice', [])
            
            if not historical_data:
                raise Exception(f"Dados históricos não encontrados para {clean_ticker}")
            
            # Converte para DataFrame
            df = pd.DataFrame(historical_data)
            
            # Verifica se as colunas necessárias existem
            required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                raise Exception(f"Colunas necessárias não encontradas: {missing_cols}")
            
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            # Renomeia colunas para compatibilidade
            df.rename(columns={
                'open': 'Open',
                'high': 'High', 
                'low': 'Low',
                'close': 'Close',
                'volume': 'Volume'
            }, inplace=True)
            
            # Ordena por data
            df.sort_index(inplace=True)
            
            return df
            
        except Exception as e:
            # Não mostra erro no Streamlit aqui, deixa para o código chamador decidir
            raise Exception(f"Erro ao buscar dados históricos: {str(e)}")
    
    def get_dividends(self, ticker):
        """Obtém histórico de dividendos"""
        try:
            # Remove .SA se presente
            clean_ticker = ticker.replace('.SA', '')
            
            url = f"{self.base_url}/quote/{clean_ticker}/dividends"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200 and response.text.strip():
                data = response.json()
                if 'results' in data and len(data['results']) > 0:
                    dividends_data = data['results'][0].get('dividendsData', {})
                    cash_dividends = dividends_data.get('cashDividends', [])
                    
                    if cash_dividends:
                        # Converte para Series
                        dividend_dict = {}
                        for div in cash_dividends:
                            # Adiciona verificação para 'paymentDate' e 'rate'
                            if div.get('paymentDate') and div.get('rate') is not None:
                                date = pd.to_datetime(div['paymentDate'])
                                value = div['rate']
                                dividend_dict[date] = value
                        
                        return pd.Series(dividend_dict).sort_index()
            return pd.Series()
        except (requests.exceptions.JSONDecodeError, Exception):
            # Se a API retornar algo que não é JSON (ex: string vazia) ou qualquer outra exceção,
            # retorna uma série vazia para não quebrar a aplicação.
            return pd.Series()
    
    def get_fundamentals(self, ticker):
        """Obtém dados fundamentalistas"""
        try:
            # Remove .SA se presente
            clean_ticker = ticker.replace('.SA', '')
            
            url = f"{self.base_url}/quote/{clean_ticker}"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if 'results' in data and len(data['results']) > 0:
                    result = data['results'][0]
                    
                    # Mapeia dados para formato compatível com yfinance
                    fundamentals = {
                        'symbol': result.get('symbol'),
                        'currentPrice': result.get('regularMarketPrice'),
                        'regularMarketPrice': result.get('regularMarketPrice'),
                        'trailingEps': result.get('earningsPerShare'),
                        'bookValue': result.get('priceToBook'),
                        'dividendYield': result.get('dividendYield'),
                        'priceToEarningsRatio': result.get('priceEarnings'),
                        'priceToBook': result.get('priceToBook'),
                        'returnOnEquity': result.get('returnOnEquity'),
                        'debtToEquity': result.get('debtToEquity'),
                        'marketCap': result.get('marketCap'),
                        'enterpriseValue': result.get('enterpriseValue'),
                        'ebitda': result.get('ebitda')
                    }
                    
                    return fundamentals
            return {}
        except Exception as e:
            st.error(f"Erro ao buscar dados fundamentalistas: {e}")
            return {}

# Instância global do cliente
brapi_client = BrapiClient()

def download_brapi_data(ticker, start_date, end_date):
    """Função compatível com yfinance.download"""
    try:
        return brapi_client.get_historical_data(ticker, start_date, end_date)
    except Exception as e:
        # Retorna DataFrame vazio em caso de erro
        return pd.DataFrame()

def get_brapi_info(ticker):
    """Função compatível com yfinance Ticker.info"""
    fundamentals = brapi_client.get_fundamentals(ticker)
    
    # Adiciona dividendos ao info
    dividends = brapi_client.get_dividends(ticker)
    fundamentals['dividendos'] = dividends
    
    return fundamentals