"""
Teste do sistema de login
"""
import pandas as pd
import bcrypt

# Carrega usuários
df = pd.read_csv("usuarios.csv")
print("Usuários cadastrados:")
print(df)

# Testa autenticação
email = "leandrovitor0@gmail.com"
senha = "123456"  # Tente com a senha que você usou

usuario_data = df[df["email"] == email]
if not usuario_data.empty:
    senha_hash_salva = usuario_data.iloc[0]["senha"]
    print(f"\nHash salvo: {senha_hash_salva}")
    
    try:
        resultado = bcrypt.checkpw(senha.encode('utf-8'), senha_hash_salva.encode('utf-8'))
        print(f"Autenticação: {'SUCESSO' if resultado else 'FALHOU'}")
    except Exception as e:
        print(f"Erro: {e}")
else:
    print("Usuário não encontrado")