"""
Script para redefinir senha do usuário
"""
import pandas as pd
import bcrypt

# Nova senha
nova_senha = "123456"
email = "leandrovitor0@gmail.com"

# Gera novo hash
novo_hash = bcrypt.hashpw(nova_senha.encode(), bcrypt.gensalt()).decode()

# Carrega e atualiza CSV
df = pd.read_csv("usuarios.csv")
df.loc[df["email"] == email, "senha"] = novo_hash
df.to_csv("usuarios.csv", index=False)

print(f"Senha redefinida para: {nova_senha}")
print(f"Novo hash: {novo_hash}")

# Testa
resultado = bcrypt.checkpw(nova_senha.encode('utf-8'), novo_hash.encode('utf-8'))
print(f"Teste: {'OK' if resultado else 'ERRO'}")