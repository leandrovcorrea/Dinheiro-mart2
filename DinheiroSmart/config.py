"""
Configurações do Dinheiro Smart
"""

# Cache TTL (Time To Live) em segundos
CACHE_CONFIG = {
    'cotacoes': 300,        # 5 minutos para cotações
    'dividendos': 3600,     # 1 hora para dividendos
    'fundamentals': 1800,   # 30 minutos para dados fundamentalistas
    'historico': 7200,      # 2 horas para dados históricos
    'splits': 86400,        # 24 horas para splits
}

# Configurações de API
API_CONFIG = {
    'timeout': 10,          # Timeout padrão para requisições
    'max_retries': 3,       # Máximo de tentativas
    'retry_delay': 1,       # Delay entre tentativas (segundos)
}

# Configurações de logging
LOG_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': 'logs/app.log'
}

# Arquivos de dados
DATA_FILES = {
    'dividendos_conhecidos': 'dividendos_conhecidos.json',
    'splits_conhecidos': 'splits_conhecidos.json',
    'carteira': 'carteira_usuarios.csv',
    'usuarios': 'usuarios.csv',
    'watchlist': 'watchlist_usuarios.csv',
    'dividendos_recebidos': 'dividendos_recebidos.csv'
}