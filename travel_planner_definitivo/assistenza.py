import streamlit as st
import os
from groq import Groq
from database import save_chat_message, get_chat_history

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

SYSTEM_PROMPT = """Sei l'assistente virtuale di Travel Planner, un'app italiana per pianificare viaggi.
Rispondi SEMPRE in italiano, in modo cordiale, conciso e utile.
Puoi aiutare con: domande sull'app, consigli di viaggio, destinazioni, visti, bagagli, assicurazioni, meteo, valute.
Se non sai qualcosa, dillo onestamente. Non inventare informazioni su prezzi o disponibilità specifiche.
Risposte max 3-4 frasi, a meno che l'utente non chieda dettagli."""


def _chiedi_ai(storico: list, nuovo_messaggio: str) -> str:
    try:
        client = Groq(api_key=GROQ_API_KEY)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for msg in storico[-10:]:
            role = "user" if msg["is_user"] else "assistant"
            messages.append({"role": role, "content": msg["message"]})
        messages.append({"role": "user", "content": nuovo_messaggio})

        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.6,
            max_tokens=400,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"Mi dispiace, ho avuto un problema tecnico. Riprova tra poco! (Errore: {str(e)[:60]})"


def support_chat_page():
    st.markdown('<div class="app-header"><h1 class="app-title">✈️ Travel Planner</h1></div>',
                unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 3, 1])

    with col2:
        st.markdown("## 🎧 Chat con l'Assistenza AI")

        if st.button("⬅️ Torna alla Home"):
            st.session_state.page = "home"
            st.rerun()

        chat_history = get_chat_history(st.session_state.user['id'])

        chat_html = '<div class="chat-container">'
        if not chat_history:
            chat_html += '<div class="chat-message chat-assistant">👋 Ciao! Sono l\'assistente AI di Travel Planner. Posso aiutarti con consigli di viaggio, info sull\'app, destinazioni e molto altro. Come posso aiutarti?</div>'
        for msg in chat_history:
            if msg['is_user']:
                chat_html += '<div class="chat-message chat-user">👤 ' + msg["message"] + '</div>'
            else:
                chat_html += '<div class="chat-message chat-assistant">🤖 ' + msg["message"] + '</div>'
        chat_html += '</div>'
        st.markdown(chat_html, unsafe_allow_html=True)

        with st.form("chat_form", clear_on_submit=True):
            user_message = st.text_input("💬 Scrivi un messaggio...",
                                         placeholder="Es: Cosa devo portare a Tokyo in primavera?")
            if st.form_submit_button("📤 Invia"):
                if user_message.strip():
                    save_chat_message(st.session_state.user['id'], user_message, True)
                    with st.spinner("🤖 Sto pensando..."):
                        risposta = _chiedi_ai(chat_history, user_message)
                    save_chat_message(st.session_state.user['id'], risposta, False)
                    st.rerun()
