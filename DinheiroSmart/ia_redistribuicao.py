"""
Módulo de Inteligência Artificial para Redistribuição de Carteira
"""
import pandas as pd
import yfinance as yf
import streamlit as st
import logging

logger = logging.getLogger(__name__)

# --- Configuração do Modelo de Scoring ---
# Extrair "magic numbers" para uma configuração facilita o ajuste e a transparência.
SCORING_CONFIG = {
    'weights': {
        'pe_ratio': 20,
        'roe': 20,
        'dividend_yield': 15,
        'price_to_book': 15,
        'market_cap': 10,
        'sector': 10,
    },
    'thresholds': {
        'pe_ratio_max': 25,
        'roe_min_bonus': 0.15, # 15%
        'dy_min_bonus': 0.05,  # 5%
        'pb_ratio_max': 5,
        'market_cap_large': 50e9, # 50 Bilhões
        'market_cap_medium': 10e9, # 10 Bilhões
    },
    'penalties': {
        'no_dividend_2y': -150,
        'low_market_cap': -15,
        'problematic_sector': -50,
    },
    'bonuses': {
        'consistent_dividends': 60,
        'defensive_sector': 10,
        'growth_sector': 8,
    },
    'hardcoded_lists': {
        'judicial_recovery': ['OIBR3.SA', 'OIBR4.SA', 'AMER3.SA'], # Exemplo
        'problematic_sectors': ['Retail', 'Consumer Cyclical'],
        'defensive_sectors': ['Financial Services', 'Utilities', 'Consumer Defensive'],
        'growth_sectors': ['Technology', 'Healthcare'],
    }
}

@st.cache_data(ttl=1800) # Cache de 30 min
def _get_ticker_info(ticker):
    """Busca e cacheia informações de um ticker."""
    try:
        return yf.Ticker(ticker).info
    except Exception as e:
        logger.warning(f"Não foi possível obter dados para {ticker}: {e}")
        return None

def _calculate_fundamental_score(ticker, info):
    """Calcula o score fundamentalista de um único ativo e retorna o score e a justificativa."""
    if not info:
        return 0, ["Dados não encontrados."]

    score = 50 # Score base
    reasons = []
    cfg = SCORING_CONFIG

    # --- Penalidades Iniciais (podem zerar o score) ---
    if ticker in cfg['hardcoded_lists']['judicial_recovery']:
        return 0, [f"Penalidade: Ativo em recuperação judicial."]

    # --- Scoring por Indicadores ---
    # P/L
    pe = info.get('trailingPE')
    if pe and 0 < pe < cfg['thresholds']['pe_ratio_max']:
        pe_score = (cfg['thresholds']['pe_ratio_max'] - pe) / cfg['thresholds']['pe_ratio_max'] * cfg['weights']['pe_ratio']
        score += pe_score
        reasons.append(f"P/L atrativo ({pe:.1f}x): +{pe_score:.0f} pts")

    # ROE
    roe = info.get('returnOnEquity')
    if roe and roe > cfg['thresholds']['roe_min_bonus']:
        roe_score = min(roe * 100, cfg['weights']['roe'])
        score += roe_score
        reasons.append(f"ROE alto ({roe:.1%}): +{roe_score:.0f} pts")

    # Dividend Yield
    dy = info.get('dividendYield')

    # Sanity check para Dividend Yield. Valores > 30% são provavelmente erros de dados.
    # Nesses casos, tentamos recalcular manualmente para garantir a qualidade.
    is_dy_suspicious = dy is not None and dy > 0.30

    if is_dy_suspicious:
        reasons.append(f"⚠️ DY de {dy:.1%} parece irreal. Recalculando...")
        trailing_dividend = info.get('trailingAnnualDividendRate')
        previous_close = info.get('previousClose')

        if trailing_dividend and previous_close and previous_close > 0:
            dy_recalculated = trailing_dividend / previous_close
            reasons.append(f"DY recalculado para {dy_recalculated:.1%}.")
            dy = dy_recalculated
        else:
            dy = None # Ignora o DY se não for possível recalcular
            reasons.append("Não foi possível recalcular o DY. Ignorando para o score.")

    if dy and dy > cfg['thresholds']['dy_min_bonus']:
        dy_score = min(dy * 100 * 2, cfg['weights']['dividend_yield'])
        score += dy_score
        reasons.append(f"Bom Dividend Yield ({dy:.1%}): +{dy_score:.0f} pts")

    # Setor
    sector = info.get('sector', '')
    if sector in cfg['hardcoded_lists']['defensive_sectors']:
        score += cfg['bonuses']['defensive_sector']
        reasons.append(f"Setor defensivo: +{cfg['bonuses']['defensive_sector']:.0f} pts")

    return max(1, score), reasons # Garante um score mínimo de 1

def calcular_distribuicao_ia_melhorada(posicao_atual_df, ml_calculator=None):
    """
    Calcula a distribuição ideal da carteira usando um modelo de scoring
    fundamentalista e, opcionalmente, um modelo de ML para penalidades.
    """
    scores_finais = {}
    justificativas = {}

    for _, row in posicao_atual_df.iterrows():
        ticker = row['ticker']
        info = _get_ticker_info(ticker)
        
        if not info:
            scores_finais[ticker] = 1 # Score mínimo se falhar
            justificativas[ticker] = ["Não foi possível obter dados fundamentalistas."]
            continue

        score_base, reasons = _calculate_fundamental_score(ticker, info)
        
        ml_penalty = 0
        if ml_calculator and ml_calculator.is_trained:
            try:
                ml_penalty = ml_calculator.calculate_ml_penalty(ticker)
                reasons.append(f"Penalidade ML ({ml_penalty:.1%}) aplicada por risco técnico.")
            except Exception as e:
                logger.error(f"Erro ao calcular penalidade ML para {ticker}: {e}")

        score_final = score_base * (1 - ml_penalty)
        scores_finais[ticker] = max(1, score_final)
        justificativas[ticker] = reasons

    total_score = sum(scores_finais.values())
    if total_score == 0:
        return None

    distribuicao = {ticker: round((score / total_score) * 100, 1) for ticker, score in scores_finais.items()}

    return {
        "distribuicao": distribuicao,
        "justificativas": justificativas
    }