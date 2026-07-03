import streamlit as st
import datetime
from database import save_itinerary, save_ai_itinerary
from ai_generator import genera_itinerario_ai


def create_itinerary_page():
    st.markdown('<div class="app-header"><h1 class="app-title">✈️ Travel Planner</h1></div>',
                unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("## 🗺️ Crea un nuovo itinerario")

        with st.form("itinerary_form"):
            citta = st.text_input("🏙️ Città di destinazione",
                                  placeholder="Es. Roma, Parigi, Tokyo...")

            hotel = st.text_input("🏨 Hotel / Alloggio",
                                  placeholder="Es. Hotel Colosseum, Airbnb zona Trastevere...")

            col_date1, col_date2 = st.columns(2)
            with col_date1:
                data_inizio = st.date_input("📅 Data di partenza", value=datetime.date.today())
            with col_date2:
                data_fine = st.date_input("📅 Data di ritorno",
                                          value=datetime.date.today() + datetime.timedelta(days=7))

            col_pers, col_tipo = st.columns(2)
            with col_pers:
                num_persone = st.number_input("👥 Numero di persone",
                                              min_value=1, max_value=50, value=2, step=1)
            with col_tipo:
                tipo_vacanza = st.selectbox("✨ Tipo di vacanza",
                                            options=["🏖️ Piacere", "💑 Romantica", "💼 Affari", "👨‍👩‍👧 Famiglia", "🎒 Avventura"],
                                            help="Il tipo influenzerà i consigli dell'AI")

            col_budget1, col_budget2 = st.columns(2)
            with col_budget1:
                budget = st.number_input("💶 Budget (€)",
                                         min_value=0, max_value=500000, value=1000, step=50)
            with col_budget2:
                tipo_budget = st.selectbox("📊 Tipo di budget",
                                           options=["A persona", "Totale del gruppo"])

            interessi = st.text_area("🎯 Interessi e preferenze",
                                     placeholder="Musei, street food, vita notturna, natura, shopping, sport...",
                                     height=120)

            col_save, col_back = st.columns(2)
            with col_save:
                save_button = st.form_submit_button("✨ Salva e Genera Itinerario AI")
            with col_back:
                if st.form_submit_button("⬅️ Torna alla Home"):
                    st.session_state.page = "home"
                    st.rerun()

        if save_button:
            if not all([citta, interessi]):
                st.markdown('<div class="error-message">⚠️ Compila almeno città e interessi</div>',
                            unsafe_allow_html=True)
            elif data_inizio >= data_fine:
                st.markdown('<div class="error-message">⚠️ La data di ritorno deve essere successiva alla partenza</div>',
                            unsafe_allow_html=True)
            else:
                nuovo_id = save_itinerary(
                    st.session_state.user['id'], citta,
                    data_inizio.strftime('%Y-%m-%d'),
                    data_fine.strftime('%Y-%m-%d'),
                    interessi, int(budget), tipo_budget,
                    hotel=hotel, num_persone=int(num_persone), tipo_vacanza=tipo_vacanza
                )

                with st.spinner("🤖 L'AI sta pianificando la tua vacanza perfetta..."):
                    ai_text = genera_itinerario_ai(
                        citta=citta,
                        data_inizio=data_inizio.strftime('%d/%m/%Y'),
                        data_fine=data_fine.strftime('%d/%m/%Y'),
                        interessi=interessi,
                        budget=int(budget),
                        tipo_budget=tipo_budget,
                        nome_utente=st.session_state.user['nome'],
                        hotel=hotel,
                        num_persone=int(num_persone),
                        tipo_vacanza=tipo_vacanza
                    )

                save_ai_itinerary(nuovo_id, ai_text)
                st.markdown('<div class="success-message">✅ Itinerario creato! Vai su "Itinerari passati" per vederlo.</div>',
                            unsafe_allow_html=True)
