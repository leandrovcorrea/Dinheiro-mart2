import streamlit as st
import pandas as pd
import requests

@st.cache_data(ttl=3600)
def get_indicadores_economicos():
    """Busca as taxas SELIC e IPCA mais recentes."""
    try:
        # SELIC (daily rate)
        selic_url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados/ultimos/1?formato=json"
        selic_response = requests.get(selic_url, timeout=10)
        selic_data = selic_response.json()[0] if selic_response.status_code == 200 else {}
        daily_selic_rate = float(selic_data.get('valor', 0.04)) / 100 # Convert to decimal
        
        # Annualize SELIC
        selic_anual = ((1 + daily_selic_rate)**252 - 1) * 100

        # IPCA (Acumulado 12 meses)
        ipca_url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.13522/dados/ultimos/1?formato=json"
        ipca_response = requests.get(ipca_url, timeout=10)
        ipca_data = ipca_response.json()[0] if ipca_response.status_code == 200 else {}
        ipca_rate = float(ipca_data.get('valor', 3.90)) # Fallback

        return {"selic": selic_anual, "ipca": ipca_rate}
    except Exception:
        return {"selic": 10.50, "ipca": 3.90} # Fallback values

def calcular_ir(lucro, dias):
    """Calcula o Imposto de Renda sobre o lucro."""
    if dias <= 180:
        return lucro * 0.225
    elif dias <= 360:
        return lucro * 0.200
    elif dias <= 720:
        return lucro * 0.175
    else:
        return lucro * 0.150

def calculate_renda_fixa(valor_inicial, tipo_investimento, tipo_rendimento, rentabilidade, tempo_meses, selic_anual, ipca_anual):
    dias = tempo_meses * 30
    taxa_mensal = 0

    if tipo_rendimento == "Pré-fixado":
        taxa_anual = rentabilidade / 100
        taxa_mensal = (1 + taxa_anual)**(1/12) - 1
    elif tipo_rendimento == "% do CDI":
        taxa_cdi_anual = selic_anual / 100
        taxa_anual = taxa_cdi_anual * (rentabilidade / 100)
        taxa_mensal = (1 + taxa_anual)**(1/12) - 1
    elif tipo_rendimento == "Taxa fixa + IPCA":
        taxa_fixa_anual = rentabilidade / 100
        taxa_ipca_anual = ipca_anual / 100
        taxa_anual = (1 + taxa_fixa_anual) * (1 + taxa_ipca_anual) - 1
        taxa_mensal = (1 + taxa_anual)**(1/12) - 1

    valor_bruto = valor_inicial * ((1 + taxa_mensal) ** tempo_meses)
    lucro = valor_bruto - valor_inicial

    isento_ir = tipo_investimento in ["LCI", "LCA"]
    imposto = 0
    if not isento_ir:
        imposto = calcular_ir(lucro, dias)

    valor_liquido = valor_bruto - imposto

    return {
        "valor_bruto": valor_bruto,
        "lucro": lucro,
        "imposto": imposto,
        "valor_liquido": valor_liquido
    }

def render_renda_fixa_calculator():
    st.title("Comparador de Renda Fixa")
    st.markdown("Use esse comparador sempre que quiser ter mais clareza nas suas decisões de investimento.")

    indicadores = get_indicadores_economicos()
    st.info(f"Valores de referência atuais: SELIC (CDI): {indicadores['selic']:.2f}% a.a. | IPCA (últimos 12m): {indicadores['ipca']:.2f}% a.a.")

    with st.expander("Como usar a calculadora"):
        st.markdown("""
        **Passo 1**
        Primeiro, selecione o tipo de investimento no campo “Qual é o tipo de investimento?”. Aqui você escolherá a categoria do ativo de renda fixa que deseja simular, como CDB, LCI, LCA, entre outros.

        **Passo 2**
        Em seguida, selecione o tipo de rendimento. Você tem três opções: pré-fixado, % do CDI ou taxa fixa + IPCA. Essa escolha determina como a rentabilidade será calculada.

        **Passo 3**
        No campo “Rentabilidade”, insira a taxa de rentabilidade oferecida pelo investimento. Se você escolheu pré-fixado, insira a taxa anual. Se escolheu % do CDI, coloque o percentual do CDI. Para taxa fixa + IPCA, insira a taxa fixa que será somada ao índice de inflação.

        **Passo 4**
        Preencha o campo “Tempo de investimento” com o número de meses que pretende deixar seu dinheiro investido.

        **Passo 5**
        Repita o mesmo processo no lado direito da tela para adicionar um investimento para comparação. Isso te permite avaliar duas opções lado a lado.

        **Passo 6**
        Depois de preencher todas as informações, clique no botão “Calcular” para ver o resultado da comparação. O sistema vai te mostrar o rendimento final de cada opção e qual delas pode ser mais vantajosa para o seu perfil de investidor.
        """)

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Investimento 1")
        tipo_investimento1 = st.selectbox("Qual é o tipo de investimento?", ["CDB", "LCI", "LCA", "Tesouro Direto"], key="tipo1")
        tipo_rendimento1 = st.selectbox("Tipo de rendimento", ["Pré-fixado", "% do CDI", "Taxa fixa + IPCA"], key="rendimento1")
        rentabilidade1 = st.number_input("Rentabilidade (%)", key="rent1", format="%.2f")
        tempo1 = st.number_input("Tempo de investimento (meses)", key="tempo1", min_value=1, value=12)
        valor_inicial1 = st.number_input("Valor Inicial (R$)", key="valor1", min_value=0.0, value=1000.0, format="%.2f")


    with col2:
        st.subheader("Investimento 2 (Comparação)")
        tipo_investimento2 = st.selectbox("Qual é o tipo de investimento?", ["CDB", "LCI", "LCA", "Tesouro Direto"], key="tipo2")
        tipo_rendimento2 = st.selectbox("Tipo de rendimento", ["Pré-fixado", "% do CDI", "Taxa fixa + IPCA"], key="rendimento2")
        rentabilidade2 = st.number_input("Rentabilidade (%)", key="rent2", format="%.2f")
        tempo2 = st.number_input("Tempo de investimento (meses)", key="tempo2", min_value=1, value=12)
        valor_inicial2 = st.number_input("Valor Inicial (R$)", key="valor2", min_value=0.0, value=1000.0, format="%.2f")

    if st.button("Calcular", key="rf_calcular", use_container_width=True, type="primary"):
        resultado1 = calculate_renda_fixa(valor_inicial1, tipo_investimento1, tipo_rendimento1, rentabilidade1, tempo1, indicadores['selic'], indicadores['ipca'])
        resultado2 = calculate_renda_fixa(valor_inicial2, tipo_investimento2, tipo_rendimento2, rentabilidade2, tempo2, indicadores['selic'], indicadores['ipca'])

        st.markdown("--- ")
        st.subheader("Resultados da Simulação")

        res_col1, res_col2 = st.columns(2)

        with res_col1:
            st.markdown(f"**Investimento 1: {tipo_investimento1}**")
            st.metric("Valor Final Bruto", f"R$ {resultado1['valor_bruto']:.2f}")
            st.metric("Lucro", f"R$ {resultado1['lucro']:.2f}")
            st.metric("Imposto de Renda", f"R$ {resultado1['imposto']:.2f}")
            st.metric("Valor Final Líquido", f"R$ {resultado1['valor_liquido']:.2f}")

        with res_col2:
            st.markdown(f"**Investimento 2: {tipo_investimento2}**")
            st.metric("Valor Final Bruto", f"R$ {resultado2['valor_bruto']:.2f}")
            st.metric("Lucro", f"R$ {resultado2['lucro']:.2f}")
            st.metric("Imposto de Renda", f"R$ {resultado2['imposto']:.2f}")
            st.metric("Valor Final Líquido", f"R$ {resultado2['valor_liquido']:.2f}")

        st.markdown("---")
        if resultado1['valor_liquido'] > resultado2['valor_liquido']:
            st.success("🏆 O Investimento 1 parece ser mais vantajoso.")
        elif resultado2['valor_liquido'] > resultado1['valor_liquido']:
            st.info("🏆 O Investimento 2 parece ser mais vantajoso.")
        else:
            st.info("⚖️ Ambos os investimentos têm um retorno líquido semelhante.")


    st.markdown("---")

    with st.expander("Conheça os Tipos de Investimento em Renda Fixa"):
        st.markdown("""
        Esse comparador foi criado com o intuito de ajudar os investidores mais conservadores e que buscam opções de investimentos mais seguras. Mas, não sabem qual a melhor opção para o seu caso.

        Com ele você conseguirá entender qual investimento é o mais adequado para a sua necessidade. Afinal, cada investimento tem uma forma de rendimento. Além disso, alguns são isentos de impostos, enquanto outros não. Por isso, comparar isso fazendo as contas por conta própria pode ser muito complexo.

        ### Título público (Tesouro Direto)
        O tesouro direto é um dos tipos de renda fixa mais conhecidos e procurados por quem procura um investimento mais seguro. É uma das formas que o governo usa para captar recursos, ou seja, nesse caso é como se você estivesse emprestando dinheiro para o governo.

        No entanto, não existe apenas um tipo de tesouro direto, vamos explicar sobre quais são as possibilidades. Confira!

        - **Tesouro Selic (LFT):** a rentabilidade desse título se baseia na taxa Selic, como o próprio nome sugere. Lembrando que a Selic é nossa taxa básica de juros e por isso, ele é muitoindicado para quem busca segurança e liquidez em sua carteira.
        - **Tesouro IPCA + (NTN-B):** a rentabilidade desse título se baseia na variação do IPCA (Índice Nacional de Preços ao Consumidor Amplo) e é uma ótima alternativa para quem busca retorno, mas não quer sofrer com a inflação.
        - **Tesouro Prefixado (LTN):** esse título tem um prazo pré-determinado, assim como uma taxa de juros previamente definida. Isso ajuda o investidor a ter mais precisão com relação ao retorno de seus investimentos.
        - **Tesouro Prefixado com juros semestrais (NTN-F):** é muito similar ao último, no entanto, a principal diferença é que ele realiza o pagamento dos jutos semestralmente.

        ### Certificado de Depósito Bancário (CDB)
        Outra opção de investimento em renda fixa é o CDB, onde o investidor pode emprestar dinheiro para os bancos. É uma opção muito segura e também é protegido pelo FGC (Fundo Garantidor de Crédito).
        O rendimento de um CDB pode ser misto, pré-fixado ou pós-fixado.

        No pré-fixado, a taxa de juros já é previamente definada e não muda, até a data de vencimento. No pós-fixado a taxa pode ser atrelada a um outro indexador da economia e por isso, sua rentabilidade varia ao longo do período investido.

        Já o misto,iniciamente tem uma taxa pré-definida e depois, passa a ter sua rentabilidade atrelada a algum indexador da economia.

        ### Letra de Crédito Imobiliário (LCI) e Letra de Crédito do Agronegócio (LCA)
        Outra opção de investimento em renda fixa e que garante retornos maiores que a poupança são o LCI e o LCA. São muito similares aos CDBs, no entanto, estão atrelados ao setor imobiliário e a cadeia do agronegócio.

        O LCI pode ser emitido por bancos, mas não apenas por eles, também podem ser utilizados por sociedades de crédito imobiliário e companhias hipotecárias.

        ### Debêntures
        As debêntures são títulos representativos de dívida que são emitidos por empresas privadas e tem o obejto de captar recursos para essas instituições.
        No entanto, são uma alternativa u pouco mais arriscada pois está atrelado a solidez da empresa. Para mitigar esse risco, algumas debêntures são incentivadas e são isentas de imposto de renda e em alguns casos, contam com garantias.
        """)
