"""
Utilitários para distribuição inteligente de aportes
"""

import pandas as pd
import streamlit as st
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import numpy as np

def calcular_distribuicao_aporte_inteligente(valor_aporte: float, 
                                           posicao_atual_df: pd.DataFrame,
                                           alocacao_ideal_df: pd.DataFrame, 
                                           dados_carteira: Dict,
                                           valor_minimo: float = 100.0,
                                           taxa_corretagem: float = 0.0,
                                           considerar_rebalanceamento: bool = True) -> Optional[Dict]:
    """Calcula distribuição inteligente de aporte"""
    
    if alocacao_ideal_df.empty or valor_aporte <= 0:
        return None
    
    valor_total_carteira = dados_carteira['valor_atual_total']
    distribuicao = []
    valor_restante = valor_aporte
    
    # Calcular desbalanceamentos
    desbalanceamentos = []
    for _, row in alocacao_ideal_df.iterrows():
        ticker = row['ticker']
        percentual_ideal = row['percentual_alvo']
        
        # Encontrar posição atual
        posicao_atual = posicao_atual_df[posicao_atual_df['ticker'] == ticker]
        if not posicao_atual.empty:
            valor_atual = posicao_atual.iloc[0]['Valor Atual']
            percentual_atual = (valor_atual / valor_total_carteira) * 100 if valor_total_carteira > 0 else 0
        else:
            percentual_atual = 0
        
        desbalanceamento = percentual_ideal - percentual_atual
        if desbalanceamento > 0:  # Apenas ativos que precisam de mais alocação
            desbalanceamentos.append({
                'ticker': ticker,
                'desbalanceamento': desbalanceamento,
                'percentual_ideal': percentual_ideal,
                'percentual_atual': percentual_atual
            })
    
    # Ordenar por desbalanceamento (maior primeiro)
    desbalanceamentos.sort(key=lambda x: x['desbalanceamento'], reverse=True)
    
    # Distribuir valor
    for item in desbalanceamentos:
        if valor_restante < valor_minimo:
            break
        
        ticker = item['ticker']
        desbalanceamento = item['desbalanceamento']
        
        # Calcular valor necessário para rebalancear
        valor_necessario = (valor_total_carteira + valor_aporte) * (desbalanceamento / 100)
        
        # Limitar pelo valor restante e mínimo
        valor_alocar = min(valor_necessario, valor_restante)
        valor_alocar = max(valor_alocar, valor_minimo) if valor_alocar >= valor_minimo else 0
        
        if valor_alocar > 0:
            prioridade = "Alta" if desbalanceamento > 10 else "Média" if desbalanceamento > 5 else "Baixa"
            
            distribuicao.append({
                'Ativo': ticker.replace('.SA', ''),
                'Valor (R$)': f"R$ {valor_alocar:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                'Valor Numérico': valor_alocar,
                'Desbalanceamento': f"{desbalanceamento:.1f}%",
                'Prioridade': prioridade
            })
            
            valor_restante -= valor_alocar
    
    if not distribuicao:
        return None
    
    # Calcular métricas
    valor_total_distribuido = sum(item['Valor Numérico'] for item in distribuicao)
    num_ativos = len(distribuicao)
    custo_corretagem = num_ativos * taxa_corretagem
    
    # Impacto no rebalanceamento (simplificado)
    impacto_rebalanceamento = min(50, len(desbalanceamentos) * 10)
    
    return {
        'distribuicao': distribuicao,
        'valor_total': valor_total_distribuido,
        'num_ativos': num_ativos,
        'custo_corretagem': custo_corretagem,
        'impacto_rebalanceamento': impacto_rebalanceamento
    }

def simular_aportes_recorrentes(valor_aporte: float, 
                              num_parcelas: int,
                              frequencia: str,
                              posicao_atual_df: pd.DataFrame,
                              alocacao_ideal_df: pd.DataFrame,
                              dados_carteira: Dict) -> Optional[Dict]:
    """Simula aportes recorrentes"""
    
    investimento_total = valor_aporte * num_parcelas
    
    # Simulação simples de crescimento (8% ao ano)
    taxa_mensal = 0.08 / 12
    
    evolucao = []
    valor_investido_acum = 0
    valor_projetado_acum = 0
    
    for mes in range(1, num_parcelas + 1):
        valor_investido_acum += valor_aporte
        
        # Crescimento do valor já investido
        if mes > 1:
            valor_projetado_acum *= (1 + taxa_mensal)
        
        valor_projetado_acum += valor_aporte
        
        evolucao.append({
            'Mês': mes,
            'Valor Investido': valor_investido_acum,
            'Valor Projetado': valor_projetado_acum
        })
    
    rentabilidade_estimada = ((valor_projetado_acum - investimento_total) / investimento_total) * 100
    
    return {
        'investimento_total': investimento_total,
        'valor_projetado': valor_projetado_acum,
        'rentabilidade_estimada': rentabilidade_estimada,
        'evolucao_df': pd.DataFrame(evolucao)
    }

def calcular_dollar_cost_averaging(valor_aporte: float,
                                 num_compras: int,
                                 intervalo_dias: int,
                                 alocacao_ideal_df: pd.DataFrame) -> Optional[Dict]:
    """Calcula estratégia Dollar Cost Averaging"""
    
    valor_por_compra = valor_aporte / num_compras
    cronograma = []
    
    data_inicial = datetime.now()
    
    for i in range(num_compras):
        data_compra = data_inicial + timedelta(days=i * intervalo_dias)
        
        # Distribuir valor proporcionalmente à alocação ideal
        distribuicao_compra = []
        for _, row in alocacao_ideal_df.iterrows():
            valor_ativo = valor_por_compra * (row['percentual_alvo'] / 100)
            
            if valor_ativo >= 50:  # Mínimo de R$ 50 por ativo
                distribuicao_compra.append({
                    'Ativo': row['ticker'].replace('.SA', ''),
                    'Valor (R$)': f"R$ {valor_ativo:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                    'Percentual': f"{row['percentual_alvo']:.1f}%"
                })
        
        cronograma.append({
            'data': data_compra,
            'valor': valor_por_compra,
            'distribuicao': distribuicao_compra
        })
    
    return {'cronograma': cronograma}

def simular_alocacao_pos_aporte(posicao_atual_df: pd.DataFrame,
                               distribuicao_inteligente: Dict,
                               dados_carteira: Dict) -> Dict[str, float]:
    """Simula alocação após aporte"""
    
    valor_total_atual = dados_carteira['valor_atual_total']
    valor_aporte = distribuicao_inteligente['valor_total']
    valor_total_pos = valor_total_atual + valor_aporte
    
    alocacao_pos = {}
    
    # Calcular nova alocação
    for _, row in posicao_atual_df.iterrows():
        ticker = row['ticker']
        valor_atual = row['Valor Atual']
        
        # Encontrar valor do aporte para este ativo
        valor_aporte_ativo = 0
        for item in distribuicao_inteligente['distribuicao']:
            if item['Ativo'] == ticker.replace('.SA', ''):
                valor_aporte_ativo = item['Valor Numérico']
                break
        
        valor_total_ativo = valor_atual + valor_aporte_ativo
        percentual_pos = (valor_total_ativo / valor_total_pos) * 100
        
        alocacao_pos[ticker.replace('.SA', '')] = percentual_pos
    
    return alocacao_pos

def carregar_historico_aportes(email_usuario: str) -> pd.DataFrame:
    """Carrega histórico de aportes do usuário"""
    # Implementação simplificada - retorna DataFrame vazio
    # Em uma implementação real, carregaria de um arquivo CSV
    return pd.DataFrame(columns=['data', 'valor', 'tipo', 'detalhes'])

def salvar_alocacao_ideal(email_usuario: str, ticker: str, percentual: float):
    """Salva alocação ideal para um usuário"""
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

import os