import streamlit as st
import pandas as pd
import plotly.express as px

def calculate_juros_compostos(valor_inicial, valor_mensal, taxa_juros, taxa_periodo, periodo, periodo_tipo):
    if taxa_periodo == 'anual':
        taxa_juros_mensal = (1 + taxa_juros / 100)**(1/12) - 1
    else:
        taxa_juros_mensal = taxa_juros / 100

    if periodo_tipo == 'ano(s)':
        meses = periodo * 12
    else:
        meses = periodo

    historico = []
    valor_acumulado = valor_inicial
    total_investido = valor_inicial

    for mes in range(1, int(meses) + 1):
        valor_acumulado += valor_mensal
        total_investido += valor_mensal
        juros_mes = valor_acumulado * taxa_juros_mensal
        valor_acumulado += juros_mes
        historico.append({
            'Mês': mes,
            'Valor Acumulado': valor_acumulado,
            'Total Investido': total_investido
        })

    return {
        'valor_final': valor_acumulado,
        'total_investido': total_investido,
        'juros_total': valor_acumulado - total_investido,
        'historico': pd.DataFrame(historico)
    }

def render_juros_compostos_calculator():
    st.header("Calculadora de Juros Compostos")

    with st.expander("Passo a passo para usar a calculadora de juros compostos"):
        st.markdown("""
        **Passo 1**
        O primeiro passo, é preencher o campo “valor inicial” com a quantia que você irá investir inicialmente.

        **Passo 2**
        No campo “valor mensal” é preciso colocar o quanto você pretende investir por mês.

        **Passo 3**
        No campo “taxa de juros” é preciso informar qual será a taxa de juros mensal ou anual do investimento.

        **Passo 4**
        O quarto passo é preencher o campo “período” com o tempo que você pretende investir.

        **Passo 5**
        Por fim, basta clicar em “calcular” para saber o resultado.
        """)

    col1, col2 = st.columns(2)

    with col1:
        valor_inicial = st.number_input("Valor inicial (R$)", min_value=0.0, value=1000.0, format="%.2f")
        valor_mensal = st.number_input("Valor mensal (R$)", min_value=0.0, value=100.0, format="%.2f")

    with col2:
        taxa_juros = st.number_input("Taxa de juros (%)", min_value=0.0, value=8.0, format="%.2f")
        taxa_periodo = st.radio("", ("anual", "mensal"), horizontal=True)
        periodo = st.number_input("Período", min_value=1, value=1)
        periodo_tipo = st.radio("", ("ano(s)", "mes(es)"), horizontal=True)

    retiradas = st.checkbox("Simular retiradas mensais")

    c1, c2 = st.columns(2)
    if c1.button("Calcular", key="jc_calcular", use_container_width=True, type="primary"):
        resultado = calculate_juros_compostos(valor_inicial, valor_mensal, taxa_juros, taxa_periodo, periodo, periodo_tipo)

        st.markdown("---")
        st.subheader("Resultados")

        res_col1, res_col2, res_col3 = st.columns(3)
        res_col1.metric("Valor Total Investido", f"R$ {resultado['total_investido']:.2f}")
        res_col2.metric("Total em Juros", f"R$ {resultado['juros_total']:.2f}")
        res_col3.metric("Valor Final", f"R$ {resultado['valor_final']:.2f}")

        st.markdown("---")
        fig = px.line(resultado['historico'], x='Mês', y=['Valor Acumulado', 'Total Investido'], title='Evolução do Patrimônio')
        st.plotly_chart(fig, use_container_width=True)

    if c2.button("Limpar", key="jc_limpar", use_container_width=True):
        st.rerun()

    st.markdown("---")
    st.subheader("O Poder dos Juros Compostos")
    st.markdown("""
    O valor total investido durante esses 20 anos, foi de R$ 241 mil, mas uma coisa muito interessante aconteceu, mostrando o poder dos juros compostos. No final, o valor total foi de mais de R$ 573 mil, e aqui já podemos ver que o valor rendido, dos juros sobre juros, foi consideravelmente maior. Só em juros, tivemos um rendimento de mais de R$ 332 mil.
    """)

    with st.expander("Saiba mais sobre Juros Compostos"):
        st.markdown("""
        ### Qual é a fórmula e como se calculam os juros compostos?
        A fórmula dos juros compostos é:

        **M = C (1+i)^t**

        Na equação, cada letra se refere a um valor, onde:

        - **M** é o valor final da transação, o montante acumulado
        - **C** é o capital investido
        - **i** é a taxa de juros
        - **t** é o tempo em que o capital ficará aplicado ou sob empréstimo

        Sem a ajuda de uma calculadora de juros compostos, fica um pouco mais complicado fazer as contas, mas não é impossível. Para que a equação faça sentido, é preciso selecionar um período de tempo e taxa de juros equivalentes.

        Um detalhe importante, é que se você usar uma taxa mensal, lembre-se de usar o tempo em meses e não em anos. Por exemplo, se o intuito é que as parcelas durem 24 meses, este deverá ser o número usado ao fazer o cálculo, e não 2, que corresponderia ao total em anos.

        Além disso, é muito importante que a taxa de juros esteja em formato decimal, para que os cálculos deem certo. Enfim, ao longo do tempo em que o investimento durar, o cálculo dos juros compostos deverá considerar os seguintes fatores:

        - Valor inicial acordado na transação
        - Rendimento acumulado do mês anterior
        - Taxa de juros do mês em curso

        Levando em conta o crescimento exponencial dos juros compostos, quanto maior for o período pagando um empréstimo ou aplicando em um investimento, maior será sua dívida ou rendimento.

        Isso significa que em um investimento, você ganhará cada vez mais ao longo dos meses. No entanto, os juros compostos também são usados em dívidas, neste caso, você pagará um valor maior a cada mês.

        ### Onde os juros compostos são aplicados?
        Primeiramente, os juros compostos são conhecidos como juros sobre juros, já que seu cálculo leva em conta não apenas o valor inicial, mas também os juros do período. 

        Na prática, eles são usados em várias relações comerciais como, por exemplo, em empréstimos, investimentos e até mesmo em compras feitas em várias parcelas.

        No entanto, como os juros compostos oferecem um crescimento exponencial, eles são muito usados no mercado financeiro, para validar empréstimos, financiamentos ou investimentos.

        Os juros compostos em si, não são bons nem ruins. A sua experiência com esses juros, como você pode ver na calculadora de juros compostos, vai depender de qual posição você toma na situação. Por exemplo:

        **1- Contas**
        Com o intuito de desestimular atrasos no pagamento de contas, instituições financeiras e empresas privadas podem usar os juros compostos, fazendo com que o pagador apenas aumente sua dívida caso não efetue o pagamento em dia.

        Dessa forma, quanto mais a conta demorar para ser quitada, mais alto será o valor em aberto. Nessa situação, os juros compostos são vantajosos para a empresa, mas é um verdadeiro pesadelo para o cliente, pois a dívida pode virar uma grande bola de neve.

        **2- Financiamentos**
        O cálculo de juros compostos também incide sobre financiamentos e empréstimos, já que as instituições preferem utilizar o método para garantir maiores rendimentos. Neste caso, o financiamento pode sair bem caro para o cliente, pois os juros compostos irão aumentar muito o valor final a ser pago.

        **3- Investimentos**
        Por fim, os juros compostos também são muito usados como remuneração em investimentos. Sendo assim, investir em ativos com juros compostos é uma boa forma de usar os juros compostos a seu favor. Muitos investimentos de renda fixa remuneram com juros compostos, por exemplo, CDBs, CRIs, Tesouro Direto e etc.

        Nas ações você também pode usufruir dos juros compostos. Mas neste caso, você deve reinvestir os dividendos recebidos, desse modo, você terá o efeito dos juros compostos no longo prazo.

        ### Diferenças entre juros simples e compostos
        Os juros simples e compostos, são tipos de juros cobrados em empréstimos ou investimentos. No entanto, os dois funcionam de formas diferentes.

        A principal diferença entre eles, é que os juros simples incidem apenas em cima do capital inicial. Aqui no nosso site, além da calculadora de juros compostos, você também encontra uma calculadora de juros simples. Em outras palavras, os juros são calculados somente sob a quantia investida ou emprestada inicialmente.

        Por outro lado, os juros compostos incidem sobre o montante total. Ou seja, o juros é calculado não apenas em cima do capital inicial, mas também em cima dos juros que a aplicação já rendeu até então. É por isso que ele é chamado de juros sobre juros.

        Para facilitar, confira a diferenciação dos dois, separados por tópicos:

        **Juros Simples**
        - Ao serem somados nominalmente ao capital, os juros simples formariam uma reta (ex.: 100, 110, 120 etc);
        - Os juros simples são pagos de forma periódica ao credor;
        - Os juros simples são iguais ao longo do tempo, mas diminuem em termos reais;
        - Juros simples, ocorre a fruição imediata dos juros pelo credor.

        **Juros Compostos**
        - Ao serem somados nominalmente ao capital, os juros compostos formariam uma curva ascendente;
        - Os juros compostos são pagos apenas no vencimento;
        - Juros compostos são crescentes em termos reais e nominais, se a taxa for acima da inflação;
        - Tecnicamente, nos juros compostos ocorre a fruição diferida dos juros pelo credor.

        Agora que você sabe a diferença entre os dois tipos de juros, vamos a um exemplo, para que você entenda a grande diferença entre o rendimento dos dois tipos:

        Vamos supor que você fez um investimento inicial de R$ 5.000, por um período de 12 meses com 1% de juros ao mês e que você não realizou novos aportes. Neste caso, nos juros compostos, você teria um total de R$ 5.634,13. Por outro lado, com os juros simples você teria R$ 5.600,00.

        Como estamos considerando apenas 12 meses sem novos aportes, o valor entre os juros compostos e simples pode parecer pequeno. Mas no longo prazo, a diferença entre eles é grande. Vamos considerar esse investimento de R$ 5.000 com juros de 1% ao mês, em diferentes prazos:

        **5 anos**
        - Juros simples: R$ 8.000,00
        - Juros compostos: R$ 9.083,48

        **10 anos**
        - Juros simples: R$ 11.000,00
        - Juros compostos: R$ 16.501,93

        **20 anos**
        - Juros simples: R$ 17.000,00
        - Juros compostos: R$ 54.462,77

        **30 anos**
        - Juros simples: R$ 23.000,00
        - Juros compostos: R$ 179.748,21

        Com trinta anos, é possível perceber a enorme diferença entre os juros simples e composto no longo prazo. Se você for investindo todos os meses, o valor final será ainda maior.

        Essa bola de neve de rendimento formada pelos juros compostos, é conhecida como a mágica dos juros compostos e pode te ajudar a construir seu patrimônio a longo prazo. Como Albert Einstein dizia: “juros compostos são a oitava maravilha do mundo”.
        """)
