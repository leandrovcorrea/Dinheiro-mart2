"""
Utilitários para gerenciamento de alocação ideal
"""

import pandas as pd
import streamlit as st
import os
from datetime import datetime

ALOCACAO_FILE = "alocacao_ideal.csv"
HISTORICO_APORTES_FILE = "historico_aportes.csv"

def salvar_alocacao_ideal_usuario(email_usuario: str, df_alocacao: pd.DataFrame):
    """Salva a alocação ideal completa de um usuário"""
    try:
        # Carrega dados existentes
        if os.path.exists(ALOCACAO_FILE):
            df_existente = pd.read_csv(ALOCACAO_FILE)
        else:
            df_existente = pd.DataFrame(columns=['email_usuario', 'ticker', 'percentual_alvo'])
        
        # Remove alocações antigas do usuário
        df_existente = df_existente[df_existente['email_usuario'] != email_usuario]
        
        # Adiciona novas alocações
        df_nova_alocacao = df_alocacao.copy()
        df_nova_alocacao['email_usuario'] = email_usuario
        
        # Combina os dados
        df_final = pd.concat([df_existente, df_nova_alocacao], ignore_index=True)
        
        # Salva no arquivo
        df_final.to_csv(ALOCACAO_FILE, index=False)
        
        return True
        
    except Exception as e:
        st.error(f"Erro ao salvar alocação ideal: {e}")
        return False

def salvar_aporte_historico(email_usuario: str, valor: float, distribuicao: dict, tipo: str = "Aporte Manual") -> bool:
    """Salva um aporte no histórico"""
    try:
        # Carrega dados existentes
        if os.path.exists(HISTORICO_APORTES_FILE):
            df = pd.read_csv(HISTORICO_APORTES_FILE)
        else:
            df = pd.DataFrame(columns=['email_usuario', 'data', 'valor', 'tipo', 'distribuicao'])
        
        # Adiciona novo registro
        novo_registro = pd.DataFrame([{
            'email_usuario': email_usuario,
            'data': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'valor': valor,
            'tipo': tipo,
            'distribuicao': str(distribuicao)
        }])
        
        df = pd.concat([df, novo_registro], ignore_index=True)
        df.to_csv(HISTORICO_APORTES_FILE, index=False)
        
        return True
        
    except Exception as e:
        st.error(f"Erro ao salvar histórico de aporte: {e}")
        return False

def carregar_historico_aportes(email_usuario: str) -> pd.DataFrame:
    """Carrega o histórico de aportes de um usuário"""
    try:
        if not os.path.exists(HISTORICO_APORTES_FILE):
            return pd.DataFrame(columns=['data', 'valor', 'tipo', 'distribuicao'])
        
        df = pd.read_csv(HISTORICO_APORTES_FILE)
        return df[df['email_usuario'] == email_usuario].copy()
        
    except Exception:
        return pd.DataFrame(columns=['data', 'valor', 'tipo', 'distribuicao'])

def calcular_distribuicao_aporte_inteligente(valor_aporte: float, 
                                           posicao_atual_df: pd.DataFrame,
                                           alocacao_ideal_df: pd.DataFrame, 
                                           dados_carteira: dict,
                                           pesos_estrategia: dict,
                                           valor_minimo: float = 100.0) -> dict:
    """Calcula distribuição inteligente de aporte"""
    try:
        import yfinance as yf
        
        if alocacao_ideal_df.empty or valor_aporte <= 0:
            return None
        
        valor_total_carteira = dados_carteira['valor_atual_total']
        distribuicao = []
        valor_restante = valor_aporte
        
        # Calcular desbalanceamentos e scores
        candidatos = []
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
                # Calcular score baseado na estratégia
                score = 0
                
                # Score por rebalanceamento
                score += desbalanceamento * (pesos_estrategia.get('rebalanceamento', 70) / 100)
                
                # Score por valor (P/L baixo)
                try:
                    info = yf.Ticker(ticker).info
                    pe = info.get('trailingPE')
                    if pe and pe > 0 and pe < 20:
                        score += (20 - pe) * (pesos_estrategia.get('valor', 10) / 100)
                except:
                    pass
                
                # Score por qualidade (ROE alto)
                try:
                    roe = info.get('returnOnEquity')
                    if roe and roe > 0.10:
                        score += roe * 100 * (pesos_estrategia.get('qualidade', 10) / 100)
                except:
                    pass
                
                # Score por renda (DY alto)
                try:
                    dy = info.get('dividendYield')
                    if dy and dy > 0.04:
                        score += dy * 100 * (pesos_estrategia.get('renda', 10) / 100)
                except:
                    pass
                
                candidatos.append({
                    'ticker': ticker,
                    'desbalanceamento': desbalanceamento,
                    'score': score,
                    'percentual_ideal': percentual_ideal,
                    'percentual_atual': percentual_atual
                })
        
        # Ordenar por score (maior primeiro)
        candidatos.sort(key=lambda x: x['score'], reverse=True)
        
        # Distribuir valor
        for candidato in candidatos:
            if valor_restante < valor_minimo:
                break
            
            ticker = candidato['ticker']
            desbalanceamento = candidato['desbalanceamento']
            
            # Calcular valor necessário para rebalancear
            valor_necessario = (valor_total_carteira + valor_aporte) * (desbalanceamento / 100)
            
            # Limitar pelo valor restante e mínimo
            valor_alocar = min(valor_necessario, valor_restante)
            valor_alocar = max(valor_alocar, valor_minimo) if valor_alocar >= valor_minimo else 0
            
            if valor_alocar > 0:
                # Obter preço atual
                try:
                    preco_atual = yf.Ticker(ticker).history(period="1d")['Close'].iloc[-1]
                    quantidade = int(valor_alocar / preco_atual)
                    
                    if quantidade > 0:
                        prioridade = "Alta" if desbalanceamento > 10 else "Média" if desbalanceamento > 5 else "Baixa"
                        
                        distribuicao.append({
                            'Ativo': ticker.replace('.SA', ''),
                            'Valor (R$)': f"R$ {valor_alocar:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                            'Valor Numérico': valor_alocar,
                            'Preço Atual (R$)': f"R$ {preco_atual:.2f}".replace('.', ','),
                            'Preço Numérico': preco_atual,
                            'Quantidade': f"{quantidade} ações",
                            'Quantidade Numérica': quantidade,
                            'Desbalanceamento': f"{desbalanceamento:.1f}%",
                            'Prioridade': prioridade
                        })
                        
                        valor_restante -= valor_alocar
                except:
                    continue
        
        if not distribuicao:
            return {
                'distribuicao': [],
                'valor_total': 0.0,
                'num_ativos': 0,
                'valor_nao_utilizado': valor_aporte,
                'impacto_rebalanceamento': 0,
                'erro': 'Nenhum ativo elegível foi encontrado para o aporte.'
            }
        
        # Calcular métricas
        valor_total_distribuido = sum(item['Valor Numérico'] for item in distribuicao)
        num_ativos = len(distribuicao)
        valor_nao_utilizado = valor_aporte - valor_total_distribuido
        
        # Impacto no rebalanceamento (simplificado)
        impacto_rebalanceamento = min(50, len(candidatos) * 5)
        
        return {
            'distribuicao': distribuicao,
            'valor_total': valor_total_distribuido,
            'num_ativos': num_ativos,
            'valor_nao_utilizado': valor_nao_utilizado,
            'impacto_rebalanceamento': impacto_rebalanceamento,
            'erro': None
        }
        
    except Exception as e:
        st.error(f"Erro ao calcular distribuição de aporte: {e}")
        return {
            'distribuicao': [],
            'valor_total': 0.0,
            'num_ativos': 0,
            'valor_nao_utilizado': valor_aporte,
            'impacto_rebalanceamento': 0,
            'erro': f"Ocorreu um erro inesperado: {e}"
        }