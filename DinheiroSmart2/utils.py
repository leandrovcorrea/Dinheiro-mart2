"""
Funções utilitárias para o Dinheiro Smart
"""
import pandas as pd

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

def validar_ticker(ticker):
    """Valida se o ticker é válido"""
    if not ticker or len(ticker) < 2:
        return False
    return True

def normalize_timezone(series):
    """Normaliza timezone de uma série pandas"""
    if hasattr(series, 'tz_localize'):
        return series.tz_localize(None) if series.tz else series
    return series