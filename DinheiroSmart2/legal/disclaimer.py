import streamlit as st
from datetime import datetime

def show_legal_disclaimer():
    st.markdown("""
    ## ⚖️ AVISO LEGAL E DISCLAIMER
    
    ### 📋 FINALIDADE EDUCACIONAL
    O **Dinheiro $mart** é uma ferramenta desenvolvida exclusivamente para fins **educacionais e informativos**. 
    Esta aplicação **NÃO constitui consultoria de investimentos**.
    
    ### ⚠️ RISCOS DE INVESTIMENTO
    - **Todo investimento envolve riscos**
    - **Rentabilidade passada não garante resultados futuros**
    - Os modelos são **estimativas teóricas**
    
    ### 🔒 RESPONSABILIDADE DO USUÁRIO
    - **Você é o único responsável** pelas suas decisões de investimento
    - **Consulte profissionais qualificados** antes de investir
    - **Faça sua própria pesquisa** independente
    
    ### 🛡️ LIMITAÇÃO DE RESPONSABILIDADE
    Os desenvolvedores **não se responsabilizam por**:
    - Perdas financeiras decorrentes do uso da ferramenta
    - Imprecisões nos dados apresentados
    - Decisões baseadas nas informações fornecidas
    """)

def require_disclaimer_acceptance():
    if 'disclaimer_accepted' not in st.session_state:
        st.session_state.disclaimer_accepted = False
    
    if not st.session_state.disclaimer_accepted:
        st.title("🏛️ Termos de Uso - Dinheiro $mart")
        show_legal_disclaimer()
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("✅ Li e Aceito os Termos", type="primary"):
                st.session_state.disclaimer_accepted = True
                st.rerun()
        with col2:
            if st.button("❌ Não Aceito", type="secondary"):
                st.error("Você deve aceitar os termos para usar a aplicação.")
                st.stop()
        st.stop()