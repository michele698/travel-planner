import streamlit as st
from database import register_user, validate_email


def register_page():
    st.markdown('<div class="app-header"><h1 class="app-title">✈️ Travel Planner</h1></div>',
                unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("## 📝 Crea il tuo account")

        with st.form("register_form", clear_on_submit=True):
            col_name, col_surname = st.columns(2)

            with col_name:
                nome = st.text_input("👤 Nome", placeholder="Il tuo nome")

            with col_surname:
                cognome = st.text_input("👤 Cognome", placeholder="Il tuo cognome")

            email = st.text_input("📧 Email", placeholder="La tua email")
            eta = st.number_input("🎂 Età", min_value=1, max_value=120, value=25)

            password = st.text_input("🔒 Password", type="password", placeholder="Scegli una password")
            confirm_password = st.text_input("🔒 Ripeti Password", type="password",
                                             placeholder="Conferma la password")

            col_register, col_back = st.columns(2)

            with col_register:
                register_button = st.form_submit_button("🚀 Registrati")

            with col_back:
                if st.form_submit_button("⬅️ Torna al Login"):
                    st.session_state.page = "login"
                    st.rerun()

        if register_button:
            if not all([nome, cognome, email, password, confirm_password]):
                st.markdown('<div class="error-message">⚠️ Compila tutti i campi</div>',
                            unsafe_allow_html=True)
            elif not validate_email(email):
                st.markdown('<div class="error-message">⚠️ Formato email non valido</div>',
                            unsafe_allow_html=True)
            elif password != confirm_password:
                st.markdown('<div class="error-message">⚠️ Le password non coincidono</div>',
                            unsafe_allow_html=True)
            elif len(password) < 6:
                st.markdown('<div class="error-message">⚠️ La password deve essere di almeno 6 caratteri</div>',
                            unsafe_allow_html=True)
            else:
                if register_user(email, password, nome, cognome, eta):
                    st.markdown('<div class="success-message">✅ Registrazione completata! Effettua il login.</div>',
                                unsafe_allow_html=True)
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    st.markdown('<div class="error-message">❌ Email già esistente</div>',
                                unsafe_allow_html=True)
