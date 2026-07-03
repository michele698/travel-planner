import streamlit as st
from database import authenticate_user, validate_email


def login_page():
    st.markdown('<div class="app-header"><h1 class="app-title">✈️ Travel Planner</h1></div>',
                unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("## 🔐 Accedi al tuo account")

        with st.form("login_form", clear_on_submit=True):
            email = st.text_input("📧 Email", placeholder="Inserisci la tua email")
            password = st.text_input("🔒 Password", type="password", placeholder="Inserisci la tua password")

            col_login, col_register = st.columns(2)

            with col_login:
                login_button = st.form_submit_button("🚀 Accedi")

            with col_register:
                if st.form_submit_button("📝 Registrati"):
                    st.session_state.page = "register"
                    st.rerun()

        if login_button:
            if not email or not password:
                st.markdown('<div class="error-message">⚠️ Inserisci email e password</div>',
                            unsafe_allow_html=True)
            elif not validate_email(email):
                st.markdown('<div class="error-message">⚠️ Formato email non valido</div>',
                            unsafe_allow_html=True)
            else:
                user = authenticate_user(email, password)
                if user:
                    st.session_state.user = user
                    st.session_state.page = "home"
                    st.markdown('<div class="success-message">✅ Login effettuato con successo!</div>',
                                unsafe_allow_html=True)
                    st.rerun()
                else:
                    st.markdown('<div class="error-message">❌ Email o password errati</div>',
                                unsafe_allow_html=True)
