import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

class MLCalculator:
    def __init__(self):
        self.is_trained = False
        self.model = None
        self.scaler = None
        self.feature_names = []
        
    def _extract_features(self, ticker):
        """Extrai features fundamentalistas e técnicas para ML"""
        try:
            stock = yf.Ticker(ticker)
            # Adicionado auto_adjust=True para consistência e para evitar warnings.
            hist = stock.history(period="1y", auto_adjust=True)
            info = stock.info
            
            if hist.empty or not info:
                return None
            
            features = {}
            
            # Features fundamentalistas
            features['pe_ratio'] = info.get('trailingPE', 0) or 0
            features['pb_ratio'] = info.get('priceToBook', 0) or 0
            features['roe'] = info.get('returnOnEquity', 0) or 0
            features['debt_to_equity'] = info.get('debtToEquity', 0) or 0
            features['dividend_yield'] = info.get('dividendYield', 0) or 0
            features['market_cap'] = info.get('marketCap', 0) or 0
            features['revenue_growth'] = info.get('revenueGrowth', 0) or 0
            features['profit_margin'] = info.get('profitMargins', 0) or 0
            
            # Features técnicas
            if len(hist) >= 50:
                close_prices = hist['Close']
                features['volatility'] = close_prices.pct_change().std() * np.sqrt(252)
                features['rsi'] = self._calculate_rsi(close_prices)
                features['ma_ratio'] = close_prices.iloc[-1] / close_prices.rolling(50).mean().iloc[-1]
                features['price_change_3m'] = (close_prices.iloc[-1] / close_prices.iloc[-63] - 1) if len(close_prices) >= 63 else 0
                features['price_change_6m'] = (close_prices.iloc[-1] / close_prices.iloc[-126] - 1) if len(close_prices) >= 126 else 0
            else:
                features['volatility'] = 0
                features['rsi'] = 50
                features['ma_ratio'] = 1
                features['price_change_3m'] = 0
                features['price_change_6m'] = 0
            
            # Features de setor
            sector = info.get('sector', 'Unknown')
            features['is_tech'] = 1 if 'Technology' in sector else 0
            features['is_financial'] = 1 if 'Financial' in sector else 0
            features['is_healthcare'] = 1 if 'Healthcare' in sector else 0
            features['is_consumer'] = 1 if 'Consumer' in sector else 0
            
            # Normalização de valores extremos
            features['pe_ratio'] = min(features['pe_ratio'], 100) if features['pe_ratio'] > 0 else 0
            features['pb_ratio'] = min(features['pb_ratio'], 20) if features['pb_ratio'] > 0 else 0
            features['market_cap'] = np.log10(features['market_cap'] + 1)
            
            return features
            
        except Exception as e:
            logger.error(f"Erro ao extrair features para {ticker}: {e}")
            return None
    
    def _calculate_rsi(self, prices, period=14):
        """Calcula RSI (Relative Strength Index)"""
        try:
            delta = prices.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi.iloc[-1] if not rsi.empty else 50
        except:
            return 50
    
    def train_model(self):
        """Treina o modelo ML com dados históricos"""
        if not SKLEARN_AVAILABLE:
            logger.warning("scikit-learn não disponível para treinamento ML")
            return False
        
        try:
            # Lista de tickers para treinamento (mix de bons e ruins performers)
            # ATUALIZADO: Removidos tickers delistados/problemáticos (SMLS3, CRDE3, GOLL4)
            # e substituídos por outros mais estáveis para um treinamento robusto.
            training_tickers = [
                # Bons performers históricos
                'WEGE3.SA', 'LREN3.SA', 'MGLU3.SA', 'ITUB4.SA', 'BBDC4.SA',
                'PETR4.SA', 'VALE3.SA', 'ABEV3.SA', 'JBSS3.SA', 'SUZB3.SA',
                'RADL3.SA', 'EQTL3.SA', 'RENT3.SA',
                # Performers médios/ruins
                'OIBR3.SA', 'AZUL4.SA', 'CVCB3.SA', 'IRBR3.SA', 'LIGT3.SA',
                'AMER3.SA', 'PDGR3.SA', 'CIEL3.SA', 'COGN3.SA', 'VIIA3.SA'
            ]
            
            features_list = []
            labels = []
            
            logger.info("Coletando dados para treinamento ML...")
            
            for ticker in training_tickers:
                features = self._extract_features(ticker)
                if features: # Apenas adiciona se a extração for bem sucedida
                    features_list.append(features)
                    
                    # Label baseado em performance conhecida (simplificado)
                    # 1 = bom performer, 0 = performer ruim
                    good_performers = ['WEGE3.SA', 'LREN3.SA', 'ITUB4.SA', 'BBDC4.SA', 'PETR4.SA', 'VALE3.SA', 'ABEV3.SA']
                    labels.append(1 if ticker in good_performers else 0)
            
            if len(features_list) < 10:
                logger.warning("Dados insuficientes para treinamento ML")
                return False
            
            # Converte para DataFrame
            df_features = pd.DataFrame(features_list)
            self.feature_names = df_features.columns.tolist()
            
            # Preenche valores NaN e corrige o tipo de dado para evitar warnings
            df_features = df_features.fillna(0).infer_objects(copy=False)
            
            # Divisão treino/teste
            X_train, X_test, y_train, y_test = train_test_split(
                df_features, labels, test_size=0.3, random_state=42
            )
            
            # Normalização
            self.scaler = StandardScaler()
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Treinamento do modelo
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                class_weight='balanced'
            )
            
            self.model.fit(X_train_scaled, y_train)
            
            # Avaliação
            y_pred = self.model.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)
            
            logger.info(f"Modelo ML treinado com acurácia: {accuracy:.2%}")
            
            self.is_trained = True
            return True
            
        except Exception as e:
            logger.error(f"Erro no treinamento ML: {e}")
            return False
    
    def predict_performance_probability(self, ticker):
        """Prediz probabilidade de performance positiva"""
        if not self.is_trained or not SKLEARN_AVAILABLE:
            return 0.5  # Neutro se não treinado
        
        try:
            features = self._extract_features(ticker)
            if not features:
                return 0.5
            
            # Converte para DataFrame com mesmas colunas do treinamento
            df_features = pd.DataFrame([features])
            
            # Garante que tem todas as features do treinamento
            for col in self.feature_names:
                if col not in df_features.columns:
                    df_features[col] = 0
            
            # Garante a ordem e preenche NaNs, corrigindo o tipo de dado
            df_features = df_features[self.feature_names].fillna(0).infer_objects(copy=False)
            
            # Normalização
            features_scaled = self.scaler.transform(df_features)
            
            # Predição de probabilidade
            prob = self.model.predict_proba(features_scaled)[0][1]  # Probabilidade da classe positiva
            
            return prob
            
        except Exception as e:
            logger.error(f"Erro na predição ML para {ticker}: {e}")
            return 0.5
    
    def calculate_ml_penalty(self, ticker, base_penalty=0.1):
        """Calcula penalidade baseada em ML"""
        try:
            prob = self.predict_performance_probability(ticker)
            
            # Converte probabilidade em penalidade
            # Prob alta (>0.7) = penalidade baixa
            # Prob baixa (<0.3) = penalidade alta
            if prob > 0.7:
                penalty = base_penalty * 0.5  # Reduz penalidade
            elif prob > 0.5:
                penalty = base_penalty  # Penalidade normal
            elif prob > 0.3:
                penalty = base_penalty * 1.5  # Aumenta penalidade
            else:
                penalty = base_penalty * 2.0  # Penalidade alta
            
            return min(penalty, 0.8)  # Máximo 80% de penalidade
            
        except Exception as e:
            logger.error(f"Erro no cálculo de penalidade ML para {ticker}: {e}")
            return base_penalty
    
    def get_feature_importance(self):
        """Retorna importância das features"""
        if not self.is_trained or not self.model:
            return {}
        
        try:
            importance = self.model.feature_importances_
            feature_importance = dict(zip(self.feature_names, importance))
            return dict(sorted(feature_importance.items(), key=lambda x: x[1], reverse=True))
        except:
            return {}
    
    def analyze_ticker_details(self, ticker):
        """Análise detalhada de um ticker"""
        try:
            features = self._extract_features(ticker)
            if not features:
                return None
            
            prob = self.predict_performance_probability(ticker)
            penalty = self.calculate_ml_penalty(ticker)
            
            analysis = {
                'ticker': ticker,
                'performance_probability': prob,
                'ml_penalty': penalty,
                'recommendation': 'COMPRA' if prob > 0.6 else 'NEUTRO' if prob > 0.4 else 'VENDA',
                'features': features,
                'risk_level': 'BAIXO' if prob > 0.7 else 'MÉDIO' if prob > 0.4 else 'ALTO'
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Erro na análise detalhada para {ticker}: {e}")
            return None

# Instância global
ml_calculator = MLCalculator()