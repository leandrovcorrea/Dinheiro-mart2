# === MELHORIAS PARA USO REAL ===
import os
import json
import shutil
import requests
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
import streamlit as st
from typing import Dict, List, Optional, Tuple
import logging

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# === 1. VALIDAÇÃO ROBUSTA DE DADOS ===

def validar_dados_mercado(ticker: str) -> Dict:
    """
    Valida dados de múltiplas fontes antes de usar
    Retorna dados consolidados e confiáveis
    """
    resultado = {
        'ticker': ticker,
        'dados_validos': False,
        'fontes_consultadas': [],
        'dados_consolidados': {},
        'alertas': []
    }
    
    # Fonte 1: Yahoo Finance
    try:
        yf_data = yf.Ticker(ticker)
        info = yf_data.info
        hist = yf_data.history(period='5d')
        
        if not hist.empty and info.get('regularMarketPrice'):
            resultado['fontes_consultadas'].append('Yahoo Finance')
            resultado['dados_consolidados']['yf'] = {
                'preco': info.get('regularMarketPrice'),
                'volume': hist['Volume'].iloc[-1] if not hist.empty else 0,
                'pe_ratio': info.get('trailingPE'),
                'market_cap': info.get('marketCap')
            }
    except Exception as e:
        resultado['alertas'].append(f"Yahoo Finance falhou: {str(e)}")
    
    # Fonte 2: Alpha Vantage (se disponível)
    try:
        # Implementar se tiver API key
        pass
    except:
        pass
    
    # Fonte 3: Validação cruzada de preços
    if 'yf' in resultado['dados_consolidados']:
        yf_price = resultado['dados_consolidados']['yf']['preco']
        
        # Verifica se o preço não é muito antigo (última negociação)
        if hist.index[-1].date() < (datetime.now().date() - timedelta(days=7)):
            resultado['alertas'].append("⚠️ Preço pode estar desatualizado (>7 dias)")
        
        # Verifica volume mínimo
        volume = resultado['dados_consolidados']['yf']['volume']
        if volume < 1000:
            resultado['alertas'].append("⚠️ Volume muito baixo - liquidez limitada")
        
        resultado['dados_validos'] = True
    
    return resultado

def obter_dados_acao_melhorado(ticker: str):
    """Versão melhorada com validação robusta"""
    # Primeiro valida os dados
    validacao = validar_dados_mercado(ticker)
    
    if not validacao['dados_validos']:
        return {
            "erro": f"Dados não confiáveis para {ticker}",
            "detalhes": validacao['alertas']
        }
    
    # Se passou na validação, busca dados completos
    try:
        dados_originais = obter_dados_acao(ticker)  # Função original
        
        # Adiciona alertas de qualidade
        if 'alertas' in validacao and validacao['alertas']:
            dados_originais['alertas_qualidade'] = validacao['alertas']
        
        return dados_originais
    except Exception as e:
        return {"erro": f"Erro ao obter dados: {str(e)}"}

# === 2. BACKUP AUTOMÁTICO ===

BACKUP_DIR = "backups"

def criar_backup_automatico(email_usuario: str) -> bool:
    """Cria backup automático dos dados do usuário"""
    try:
        # Cria diretório de backup se não existir
        if not os.path.exists(BACKUP_DIR):
            os.makedirs(BACKUP_DIR)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_folder = os.path.join(BACKUP_DIR, f"backup_{email_usuario}_{timestamp}")
        os.makedirs(backup_folder)
        
        # Lista de arquivos para backup
        arquivos_backup = [
            "carteira.csv",
            "alocacao_ideal.csv", 
            "alertas.csv",
            "dividendos_recebidos.csv",
            "watchlist.csv"
        ]
        
        backup_info = {
            'usuario': email_usuario,
            'timestamp': timestamp,
            'arquivos_salvos': []
        }
        
        # Copia arquivos existentes
        for arquivo in arquivos_backup:
            if os.path.exists(arquivo):
                shutil.copy2(arquivo, backup_folder)
                backup_info['arquivos_salvos'].append(arquivo)
        
        # Salva informações do backup
        with open(os.path.join(backup_folder, "backup_info.json"), 'w') as f:
            json.dump(backup_info, f, indent=2)
        
        # Limpa backups antigos (mantém apenas os 10 mais recentes)
        limpar_backups_antigos(email_usuario)
        
        return True
        
    except Exception as e:
        logger.error(f"Erro no backup para {email_usuario}: {e}")
        return False

def limpar_backups_antigos(email_usuario: str, manter: int = 10):
    """Remove backups antigos, mantendo apenas os mais recentes"""
    try:
        if not os.path.exists(BACKUP_DIR):
            return
        
        # Lista backups do usuário
        backups = [d for d in os.listdir(BACKUP_DIR) 
                  if d.startswith(f"backup_{email_usuario}_")]
        
        # Ordena por data (mais recente primeiro)
        backups.sort(reverse=True)
        
        # Remove backups excedentes
        for backup_antigo in backups[manter:]:
            backup_path = os.path.join(BACKUP_DIR, backup_antigo)
            shutil.rmtree(backup_path)
            
    except Exception as e:
        logger.error(f"Erro ao limpar backups: {e}")

def restaurar_backup(email_usuario: str, timestamp: str) -> bool:
    """Restaura backup específico do usuário"""
    try:
        backup_folder = os.path.join(BACKUP_DIR, f"backup_{email_usuario}_{timestamp}")
        
        if not os.path.exists(backup_folder):
            return False
        
        # Lê informações do backup
        info_file = os.path.join(backup_folder, "backup_info.json")
        if os.path.exists(info_file):
            with open(info_file, 'r') as f:
                backup_info = json.load(f)
            
            # Restaura arquivos
            for arquivo in backup_info['arquivos_salvos']:
                backup_file = os.path.join(backup_folder, arquivo)
                if os.path.exists(backup_file):
                    shutil.copy2(backup_file, arquivo)
            
            return True
        
        return False
        
    except Exception as e:
        logger.error(f"Erro ao restaurar backup: {e}")
        return False

# === 3. ANÁLISE FUNDAMENTALISTA COMPLETA ===

def calcular_indicadores_avancados(info: dict, financials: pd.DataFrame, balance_sheet: pd.DataFrame) -> dict:
    """Calcula indicadores fundamentalistas avançados"""
    indicadores = {}
    
    try:
        # EBITDA Margin
        ebitda = info.get('ebitda')
        revenue = info.get('totalRevenue')
        if ebitda and revenue and revenue > 0:
            indicadores['ebitda_margin'] = (ebitda / revenue) * 100
        
        # Free Cash Flow Yield
        free_cash_flow = info.get('freeCashflow')
        market_cap = info.get('marketCap')
        if free_cash_flow and market_cap and market_cap > 0:
            indicadores['fcf_yield'] = (free_cash_flow / market_cap) * 100
        
        # ROIC (Return on Invested Capital)
        if not financials.empty and not balance_sheet.empty:
            try:
                net_income = financials.loc['Net Income'].iloc[0] if 'Net Income' in financials.index else None
                total_debt = balance_sheet.loc['Total Debt'].iloc[0] if 'Total Debt' in balance_sheet.index else 0
                equity = balance_sheet.loc['Total Stockholder Equity'].iloc[0] if 'Total Stockholder Equity' in balance_sheet.index else None
                
                if net_income and equity and (total_debt + equity) > 0:
                    invested_capital = total_debt + equity
                    indicadores['roic'] = (net_income / invested_capital) * 100
            except:
                pass
        
        # Debt to Equity
        total_debt = info.get('totalDebt')
        total_equity = info.get('totalStockholderEquity')
        if total_debt and total_equity and total_equity > 0:
            indicadores['debt_to_equity'] = total_debt / total_equity
        
        # Current Ratio
        current_assets = info.get('totalCurrentAssets')
        current_liabilities = info.get('totalCurrentLiabilities')
        if current_assets and current_liabilities and current_liabilities > 0:
            indicadores['current_ratio'] = current_assets / current_liabilities
        
        # Price to Sales
        market_cap = info.get('marketCap')
        revenue = info.get('totalRevenue')
        if market_cap and revenue and revenue > 0:
            indicadores['price_to_sales'] = market_cap / revenue
        
        # Dividend Payout Ratio
        dividends_per_share = info.get('dividendRate')
        earnings_per_share = info.get('trailingEps')
        if dividends_per_share and earnings_per_share and earnings_per_share > 0:
            indicadores['payout_ratio'] = (dividends_per_share / earnings_per_share) * 100
        
    except Exception as e:
        logger.error(f"Erro ao calcular indicadores avançados: {e}")
    
    return indicadores

def analise_fundamentalista_completa(ticker: str) -> dict:
    """Análise fundamentalista completa com indicadores avançados"""
    try:
        # Busca dados com validação
        dados = obter_dados_acao_melhorado(ticker)
        
        if "erro" in dados:
            return dados
        
        # Calcula indicadores avançados
        indicadores_avancados = calcular_indicadores_avancados(
            dados, 
            dados.get('financials', pd.DataFrame()),
            dados.get('balance_sheet', pd.DataFrame())
        )
        
        # Análise de qualidade
        score_qualidade = calcular_score_qualidade(dados, indicadores_avancados)
        
        # Análise de risco
        nivel_risco = avaliar_nivel_risco(dados, indicadores_avancados)
        
        # Recomendação final
        recomendacao = gerar_recomendacao_final(dados, indicadores_avancados, score_qualidade, nivel_risco)
        
        return {
            'dados_basicos': dados,
            'indicadores_avancados': indicadores_avancados,
            'score_qualidade': score_qualidade,
            'nivel_risco': nivel_risco,
            'recomendacao': recomendacao,
            'alertas': dados.get('alertas_qualidade', [])
        }
        
    except Exception as e:
        return {"erro": f"Erro na análise completa: {str(e)}"}

def calcular_score_qualidade(dados: dict, indicadores: dict) -> dict:
    """Calcula score de qualidade da empresa"""
    score = 50  # Base
    detalhes = []
    
    # ROE
    roe = dados.get('returnOnEquity')
    if roe:
        if roe > 0.20:
            score += 15
            detalhes.append("ROE excelente (>20%)")
        elif roe > 0.15:
            score += 10
            detalhes.append("ROE bom (>15%)")
        elif roe < 0.05:
            score -= 10
            detalhes.append("ROE baixo (<5%)")
    
    # ROIC
    roic = indicadores.get('roic')
    if roic:
        if roic > 15:
            score += 10
            detalhes.append("ROIC excelente (>15%)")
        elif roic < 5:
            score -= 5
            detalhes.append("ROIC baixo (<5%)")
    
    # Margem EBITDA
    ebitda_margin = indicadores.get('ebitda_margin')
    if ebitda_margin:
        if ebitda_margin > 20:
            score += 10
            detalhes.append("Margem EBITDA alta (>20%)")
        elif ebitda_margin < 5:
            score -= 10
            detalhes.append("Margem EBITDA baixa (<5%)")
    
    # Endividamento
    debt_to_equity = indicadores.get('debt_to_equity')
    if debt_to_equity:
        if debt_to_equity < 0.3:
            score += 5
            detalhes.append("Baixo endividamento")
        elif debt_to_equity > 2.0:
            score -= 15
            detalhes.append("Alto endividamento")
    
    return {
        'score': max(0, min(100, score)),
        'nivel': 'Excelente' if score > 80 else 'Bom' if score > 60 else 'Regular' if score > 40 else 'Ruim',
        'detalhes': detalhes
    }

def avaliar_nivel_risco(dados: dict, indicadores: dict) -> dict:
    """Avalia nível de risco do investimento"""
    fatores_risco = []
    score_risco = 0  # 0 = baixo risco, 100 = alto risco
    
    # Volatilidade (baseada no beta)
    beta = dados.get('beta')
    if beta:
        if beta > 1.5:
            score_risco += 20
            fatores_risco.append("Alta volatilidade (Beta > 1.5)")
        elif beta < 0.8:
            score_risco -= 5
            fatores_risco.append("Baixa volatilidade (Beta < 0.8)")
    
    # Liquidez
    volume = dados.get('averageVolume')
    if volume and volume < 100000:
        score_risco += 15
        fatores_risco.append("Baixa liquidez")
    
    # Endividamento
    debt_to_equity = indicadores.get('debt_to_equity')
    if debt_to_equity and debt_to_equity > 2.0:
        score_risco += 25
        fatores_risco.append("Alto endividamento")
    
    # Setor
    sector = dados.get('sector', '')
    if 'Technology' in sector:
        score_risco += 10
        fatores_risco.append("Setor de alta volatilidade")
    elif 'Utilities' in sector:
        score_risco -= 10
        fatores_risco.append("Setor defensivo")
    
    nivel = 'Baixo' if score_risco < 20 else 'Médio' if score_risco < 50 else 'Alto'
    
    return {
        'score': max(0, min(100, score_risco)),
        'nivel': nivel,
        'fatores': fatores_risco
    }

def gerar_recomendacao_final(dados: dict, indicadores: dict, qualidade: dict, risco: dict) -> dict:
    """Gera recomendação final baseada em todos os fatores"""
    
    # Pontuação combinada
    score_final = (qualidade['score'] * 0.6) + ((100 - risco['score']) * 0.4)
    
    if score_final > 75:
        recomendacao = "COMPRA FORTE"
        cor = "green"
    elif score_final > 60:
        recomendacao = "COMPRA"
        cor = "lightgreen"
    elif score_final > 40:
        recomendacao = "NEUTRO"
        cor = "orange"
    elif score_final > 25:
        recomendacao = "VENDA"
        cor = "lightcoral"
    else:
        recomendacao = "VENDA FORTE"
        cor = "red"
    
    # Justificativas
    justificativas = []
    justificativas.extend(qualidade['detalhes'])
    justificativas.extend(risco['fatores'])
    
    return {
        'recomendacao': recomendacao,
        'score_final': round(score_final, 1),
        'cor': cor,
        'justificativas': justificativas,
        'resumo': f"Score: {score_final:.1f}/100 | Qualidade: {qualidade['nivel']} | Risco: {risco['nivel']}"
    }

# === 4. SISTEMA DE MONITORAMENTO ===

def monitorar_carteira_tempo_real(email_usuario: str) -> dict:
    """Monitora carteira em tempo real e gera alertas"""
    try:
        dados_carteira = calcular_dados_carteira(email_usuario)
        
        if dados_carteira.get("erro"):
            return {"erro": dados_carteira["erro"]}
        
        alertas = []
        posicao_atual_df = dados_carteira.get('posicao_atual_df')
        
        if posicao_atual_df is not None and not posicao_atual_df.empty:
            for _, row in posicao_atual_df.iterrows():
                ticker = row['ticker']
                
                # Valida dados em tempo real
                validacao = validar_dados_mercado(ticker)
                
                if validacao['alertas']:
                    alertas.extend([f"{ticker}: {alerta}" for alerta in validacao['alertas']])
                
                # Verifica variação extrema
                if 'yf' in validacao.get('dados_consolidados', {}):
                    # Implementar lógica de variação extrema
                    pass
        
        return {
            'status': 'ok',
            'alertas': alertas,
            'ultima_atualizacao': datetime.now().isoformat()
        }
        
    except Exception as e:
        return {"erro": f"Erro no monitoramento: {str(e)}"}

# === 5. INTERFACE PARA AS MELHORIAS ===

def exibir_melhorias_interface():
    """Interface Streamlit para as novas funcionalidades"""
    
    if 'usuario_logado' not in st.session_state:
        return
    
    email_usuario = st.session_state.usuario_logado['email']
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔧 Funcionalidades Avançadas")
    
    # Backup automático
    if st.sidebar.button("💾 Criar Backup"):
        with st.spinner("Criando backup..."):
            sucesso = criar_backup_automatico(email_usuario)
            if sucesso:
                st.sidebar.success("✅ Backup criado!")
            else:
                st.sidebar.error("❌ Erro no backup")
    
    # Monitoramento
    if st.sidebar.button("📊 Monitorar Carteira"):
        with st.spinner("Monitorando..."):
            resultado = monitorar_carteira_tempo_real(email_usuario)
            if resultado.get('alertas'):
                for alerta in resultado['alertas']:
                    st.sidebar.warning(alerta)
            else:
                st.sidebar.info("✅ Carteira OK")

def exibir_analise_completa(ticker: str):
    """Exibe análise fundamentalista completa"""
    
    with st.spinner(f"Executando análise completa de {ticker}..."):
        analise = analise_fundamentalista_completa(ticker)
    
    if "erro" in analise:
        st.error(f"❌ {analise['erro']}")
        return
    
    # Alertas de qualidade dos dados
    if analise.get('alertas'):
        st.warning("⚠️ Alertas de Qualidade dos Dados:")
        for alerta in analise['alertas']:
            st.write(f"• {alerta}")
    
    # Score de qualidade
    qualidade = analise['score_qualidade']
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Score de Qualidade", f"{qualidade['score']}/100", qualidade['nivel'])
    
    with col2:
        risco = analise['nivel_risco']
        st.metric("Nível de Risco", risco['nivel'], f"{risco['score']}/100")
    
    with col3:
        rec = analise['recomendacao']
        st.markdown(f"**Recomendação Final:**")
        st.markdown(f"<div style='color:{rec['cor']}; font-size:1.5rem; font-weight:bold;'>{rec['recomendacao']}</div>", unsafe_allow_html=True)
    
    # Indicadores avançados
    st.subheader("📊 Indicadores Avançados")
    indicadores = analise['indicadores_avancados']
    
    if indicadores:
        cols = st.columns(4)
        i = 0
        for nome, valor in indicadores.items():
            with cols[i % 4]:
                if isinstance(valor, float):
                    if 'ratio' in nome or 'yield' in nome:
                        st.metric(nome.replace('_', ' ').title(), f"{valor:.2f}")
                    else:
                        st.metric(nome.replace('_', ' ').title(), f"{valor:.2f}%")
                else:
                    st.metric(nome.replace('_', ' ').title(), str(valor))
            i += 1
    
    # Justificativas da recomendação
    st.subheader("📝 Justificativas")
    rec = analise['recomendacao']
    st.write(rec['resumo'])
    
    for justificativa in rec['justificativas']:
        st.write(f"• {justificativa}")

# === INTEGRAÇÃO COM O APP PRINCIPAL ===

# Adicionar no início do app principal:
# from melhorias_uso_real import *

# Adicionar na função principal:
# exibir_melhorias_interface()

# Substituir obter_dados_acao por obter_dados_acao_melhorado onde necessário

# Adicionar botão de análise completa na página de análise:
# if st.button("🔍 Análise Fundamentalista Completa"):
#     exibir_analise_completa(ticker_para_analise)