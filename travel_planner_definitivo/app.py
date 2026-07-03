import streamlit as st
from styles import load_css
from database import init_database
from login import login_page
from registrazione import register_page
from crea_itinerario import create_itinerary_page
from itinerari_passati import view_itineraries_page
from assistenza import support_chat_page
from timeline import timeline_page

st.set_page_config(
    page_title="Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed"
)


def home_page():
    user = st.session_state.user

    st.markdown('<div class="app-header"><h1 class="app-title">✈️ Travel Planner</h1></div>',
                unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 3, 1])
    with col2:

        # Benvenuto — senza riquadro, solo testo elegante
        nome = str(user["nome"])
        cognome = str(user["cognome"])
        st.markdown(
            '<div style="text-align:center;padding:2rem 0 2rem 0;">'
            '<div style="font-size:0.8rem;font-weight:700;letter-spacing:4px;text-transform:uppercase;color:rgba(255,255,255,0.4);margin-bottom:12px;">Bentornato</div>'
            '<h2 style="font-size:2.2rem;font-weight:800;color:#fff;margin:0;text-shadow:0 2px 30px rgba(0,0,0,0.5);">'
            + nome + ' ' + cognome + ' <span style="font-size:2rem;">👋</span></h2>'
            '<div style="width:60px;height:3px;background:linear-gradient(90deg,#3b82f6,#8b5cf6);border-radius:2px;margin:16px auto 0 auto;"></div>'
            '</div>',
            unsafe_allow_html=True
        )

        col_btn1, col_btn2, col_btn3 = st.columns(3)
        with col_btn1:
            if st.button("🗺️\n\nCrea nuovo\nitinerario", key="create_itinerary"):
                st.session_state.page = "create_itinerary"
                st.rerun()
        with col_btn2:
            if st.button("📚\n\nVedi itinerari\npassati", key="view_history"):
                st.session_state.page = "view_itineraries"
                st.rerun()
        with col_btn3:
            if st.button("🎧\n\nChiedi aiuto\nall'assistenza", key="support_chat"):
                st.session_state.page = "support_chat"
                st.rerun()

        st.markdown("<br><br>", unsafe_allow_html=True)
        col_logout = st.columns([2, 1, 2])[1]
        with col_logout:
            if st.button("🚪 Logout", key="logout"):
                st.session_state.clear()
                st.session_state.page = "login"
                st.rerun()


def main():
    load_css()
    init_database()

    if 'page' not in st.session_state:
        st.session_state.page = 'login'

    if st.session_state.page == 'login':
        login_page()
    elif st.session_state.page == 'register':
        register_page()
    elif st.session_state.page == 'home':
        if 'user' not in st.session_state:
            st.session_state.page = 'login'
            st.rerun()
        home_page()
    elif st.session_state.page == 'create_itinerary':
        if 'user' not in st.session_state:
            st.session_state.page = 'login'
            st.rerun()
        create_itinerary_page()
    elif st.session_state.page == 'view_itineraries':
        if 'user' not in st.session_state:
            st.session_state.page = 'login'
            st.rerun()
        view_itineraries_page()
    elif st.session_state.page == 'support_chat':
        if 'user' not in st.session_state:
            st.session_state.page = 'login'
            st.rerun()
        support_chat_page()
    elif st.session_state.page == 'timeline':
        if 'user' not in st.session_state:
            st.session_state.page = 'login'
            st.rerun()
        timeline_page()


if __name__ == "__main__":
    main()
