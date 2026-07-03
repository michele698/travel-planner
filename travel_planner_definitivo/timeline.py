import copy
import json
import streamlit as st
import pandas as pd
from database import get_itinerary_by_id, save_ai_itinerary
from ai_generator import genera_itinerario_ai


def _parse_ai_json(raw):
    """Estrae il JSON contenuto nel testo restituito dall'AI (che a volte aggiunge testo intorno)."""
    if not raw:
        return None
    raw = raw.strip()
    inizio = raw.find('{')
    fine = raw.rfind('}')
    if inizio == -1 or fine == -1:
        return None
    try:
        return json.loads(raw[inizio:fine + 1])
    except json.JSONDecodeError:
        return None


def _ora_in_minuti(ora_testo):
    """Converte una stringa 'HH:MM' in minuti dalla mezzanotte."""
    try:
        h, m = str(ora_testo).split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return 8 * 60


def _minuti_in_ora(minuti):
    """Converte i minuti dalla mezzanotte in stringa 'HH:MM'."""
    h = minuti // 60
    m = minuti % 60
    return f"{h:02d}:{m:02d}"


def _ricalcola_orari(attivita_list):
    """
    Dopo un'eliminazione o uno spostamento, ricalcola in cascata gli orari
    di tutte le attività del giorno, partendo dall'orario della prima.
    """
    if not attivita_list:
        return attivita_list

    ora_corrente = _ora_in_minuti(attivita_list[0].get("ora", "08:00"))

    for attivita in attivita_list:
        attivita["ora"] = _minuti_in_ora(ora_corrente)
        durata = attivita.get("durata_minuti", 30) or 30
        ora_corrente += durata

    return attivita_list


# ── SESSION STATE per le modifiche alla timeline ────────────────────────────

def _chiave_giorni_modificati(itinerary_id):
    return f"edited_giorni_{itinerary_id}"


def _get_edited_giorni(itinerary_id, giorni_originali):
    """Ritorna i giorni con le modifiche dell'utente applicate (elimina/sposta)."""
    key = _chiave_giorni_modificati(itinerary_id)
    if key not in st.session_state:
        st.session_state[key] = copy.deepcopy(giorni_originali)
    return st.session_state[key]


def _salva_modifiche(itinerary_id, giorni_editati, giorno_idx, lista_attivita):
    giorni_editati[giorno_idx]["attivita"] = _ricalcola_orari(lista_attivita)
    st.session_state[_chiave_giorni_modificati(itinerary_id)] = giorni_editati
    st.rerun()


# ── SEZIONI DELLA PAGINA ─────────────────────────────────────────────────────

def _render_meteo(giorni):
    if not any(g.get("meteo") for g in giorni):
        return
    st.subheader("🌤️ Meteo previsto")
    colonne = st.columns(min(len(giorni), 7))
    for i, giorno in enumerate(giorni):
        meteo = giorno.get("meteo", {})
        if not meteo:
            continue
        with colonne[i % len(colonne)]:
            st.metric(
                label=f"Giorno {giorno.get('giorno', i + 1)} {meteo.get('emoji', '')}",
                value=f"{meteo.get('temp_max', '')}° / {meteo.get('temp_min', '')}°",
                help=meteo.get("consiglio_meteo", ""),
            )


def _render_mappa(giorni):
    punti = []
    for giorno in giorni:
        for attivita in giorno.get("attivita", []):
            lat = attivita.get("lat")
            lng = attivita.get("lng")
            if lat and lng and lat != 0 and lng != 0:
                punti.append({"lat": lat, "lon": lng})

    if not punti:
        return
    st.subheader("🗺️ Mappa del viaggio")
    st.map(pd.DataFrame(punti))


def _render_piatti(piatti):
    if not piatti:
        return
    st.subheader("🍽️ Piatti tipici da provare")
    colonne = st.columns(2)
    for i, piatto in enumerate(piatti):
        with colonne[i % 2]:
            with st.container(border=True):
                st.markdown(f"**{piatto.get('emoji', '🍴')} {piatto.get('nome', '')}**")
                st.caption(piatto.get("descrizione", ""))
                info = f"💶 {piatto.get('prezzo_medio', '')}"
                if piatto.get("dove_provarlo"):
                    info += f"  ·  📍 {piatto['dove_provarlo']}"
                st.caption(info)


def _render_currency(dati):
    valuta = str(dati.get("valuta_locale", "EUR"))
    tasso = dati.get("tasso_cambio", 1.0)
    simbolo = str(dati.get("simbolo_valuta", "€"))
    if valuta == "EUR" or tasso == 1.0:
        return

    st.subheader("💱 Convertitore valuta")
    euro = st.number_input("€ Euro", min_value=0.0, value=100.0, step=10.0, key="eur_input")
    convertito = round(euro * tasso, 2)
    st.write(f"= **{simbolo}{convertito} {valuta}**  (tasso: 1€ = {simbolo}{tasso} {valuta})")


def _card_attivita(attivita, giorno_idx, att_idx, itinerary_id, giorni_editati, n_attivita):
    with st.container(border=True):
        col_ora, col_info = st.columns([1, 5])

        with col_ora:
            st.markdown(f"**{attivita.get('ora', '')}**")

        with col_info:
            st.markdown(f"{attivita.get('emoji', '📍')} **{attivita.get('titolo', '')}**")
            if attivita.get("luogo"):
                st.caption(f"📍 {attivita['luogo']}")
            if attivita.get("descrizione"):
                st.write(attivita["descrizione"])

            costo = attivita.get("costo_stimato", 0)
            durata = attivita.get("durata_minuti", 0)
            dettagli = ["💶 €" + str(costo) if costo else "💶 Gratuito"]
            if durata:
                dettagli.append(f"⏱ {durata} min")
            if attivita.get("mezzo_trasporto"):
                dettagli.append(f"🌿 {attivita['mezzo_trasporto']}")
            if attivita.get("co2_saved"):
                dettagli.append(f"💨 -{attivita['co2_saved']}g CO₂")
            st.caption("  ·  ".join(dettagli))

            consiglio = attivita.get("consiglio_pro") or attivita.get("consiglio_pro_ai")
            if consiglio:
                st.info(f"💡 {consiglio}")

        # Controlli per eliminare o spostare l'attività
        key_prefix = f"att_{itinerary_id}_{giorno_idx}_{att_idx}"
        col1, col2, col3 = st.columns(3)
        lista_attivita = giorni_editati[giorno_idx]["attivita"]

        with col1:
            if st.button("🗑️ Elimina", key=key_prefix + "_del"):
                lista_attivita.pop(att_idx)
                _salva_modifiche(itinerary_id, giorni_editati, giorno_idx, lista_attivita)
        with col2:
            if att_idx > 0 and st.button("⬆️ Su", key=key_prefix + "_up"):
                lista_attivita[att_idx], lista_attivita[att_idx - 1] = lista_attivita[att_idx - 1], lista_attivita[att_idx]
                _salva_modifiche(itinerary_id, giorni_editati, giorno_idx, lista_attivita)
        with col3:
            if att_idx < n_attivita - 1 and st.button("⬇️ Giù", key=key_prefix + "_down"):
                lista_attivita[att_idx], lista_attivita[att_idx + 1] = lista_attivita[att_idx + 1], lista_attivita[att_idx]
                _salva_modifiche(itinerary_id, giorni_editati, giorno_idx, lista_attivita)


def _render_giorno(giorno, giorno_idx, itinerary_id, giorni_editati):
    st.subheader(f"📅 {giorno.get('data', '')} — {giorno.get('titolo', '')}")
    if giorno.get("highlight_del_giorno"):
        st.caption(f"⭐ {giorno['highlight_del_giorno']}")

    meteo = giorno.get("meteo", {})
    col1, col2, col3 = st.columns(3)
    col1.metric("Budget giorno", f"€{giorno.get('budget_giornaliero_stimato', 0)}")
    if giorno.get("co2_giornaliera_risparmiata"):
        col2.metric("CO2 risparmiata", f"-{giorno['co2_giornaliera_risparmiata']}g")
    if meteo:
        col3.metric("Meteo", f"{meteo.get('emoji', '')} {meteo.get('temp_max', '')}°/{meteo.get('temp_min', '')}°")

    attivita_list = giorno.get("attivita", [])
    if not attivita_list:
        st.info("Nessuna attività rimasta in questo giorno.")
    for att_idx, attivita in enumerate(attivita_list):
        _card_attivita(attivita, giorno_idx, att_idx, itinerary_id, giorni_editati, len(attivita_list))


# ── RIGENERAZIONE ─────────────────────────────────────────────────────────────

def _rigenera_itinerario(itinerary_id, itinerario, istruzioni):
    interessi_extra = itinerario["interessi"]
    if istruzioni.strip():
        interessi_extra = interessi_extra + ". MODIFICA RICHIESTA: " + istruzioni.strip()

    with st.spinner("🤖 L'AI sta rigenerando il tuo itinerario..."):
        ai_text = genera_itinerario_ai(
            citta=itinerario["citta"],
            data_inizio=itinerario["data_inizio"],
            data_fine=itinerario["data_fine"],
            interessi=interessi_extra,
            budget=itinerario.get("budget", 0),
            tipo_budget=itinerario.get("tipo_budget", "A persona"),
            nome_utente=st.session_state.user["nome"],
            hotel=itinerario.get("hotel", ""),
            num_persone=itinerario.get("num_persone", 1),
            tipo_vacanza=itinerario.get("tipo_vacanza", "Piacere"),
        )
    save_ai_itinerary(itinerary_id, ai_text)
    itinerario["ai_itinerario"] = ai_text

    # dopo la rigenerazione si scartano le modifiche manuali fatte in precedenza
    key = _chiave_giorni_modificati(itinerary_id)
    if key in st.session_state:
        del st.session_state[key]
    st.session_state[f"show_regen_{itinerary_id}"] = False
    st.success("✅ Itinerario rigenerato!")
    st.rerun()


def _pannello_rigenera(itinerary_id, itinerario):
    with st.container(border=True):
        st.markdown("#### 🔄 Rigenera con modifiche personalizzate")
        istruzioni = st.text_area(
            "Descrivi le modifiche che vuoi (opzionale)",
            placeholder="Es: Voglio più attività serali, aggiungi una visita a un mercato locale, "
                        "evita i musei il primo giorno, preferisco ristoranti economici...",
            height=100,
            key=f"regen_istruzioni_{itinerary_id}",
        )
        col_ok, col_cancel = st.columns(2)
        with col_ok:
            conferma = st.button("✅ Conferma e rigenera", key=f"regen_confirm_{itinerary_id}")
        with col_cancel:
            if st.button("❌ Annulla", key=f"regen_cancel_{itinerary_id}"):
                st.session_state[f"show_regen_{itinerary_id}"] = False
                st.rerun()

    if conferma:
        _rigenera_itinerario(itinerary_id, itinerario, istruzioni)


def _genera_se_mancante(itinerary_id, itinerario):
    if itinerario.get("ai_itinerario"):
        return

    with st.spinner("🤖 L'AI sta pianificando la tua vacanza perfetta..."):
        ai_text = genera_itinerario_ai(
            citta=itinerario["citta"],
            data_inizio=itinerario["data_inizio"],
            data_fine=itinerario["data_fine"],
            interessi=itinerario["interessi"],
            budget=itinerario.get("budget", 0),
            tipo_budget=itinerario.get("tipo_budget", "A persona"),
            nome_utente=st.session_state.user["nome"],
            hotel=itinerario.get("hotel", ""),
            num_persone=itinerario.get("num_persone", 1),
            tipo_vacanza=itinerario.get("tipo_vacanza", "Piacere"),
        )
    save_ai_itinerary(itinerary_id, ai_text)
    itinerario["ai_itinerario"] = ai_text


def _render_hero(dati, itinerario):
    citta_val = dati.get("citta", itinerario["citta"])
    st.title(f"🌍 La tua vacanza a {citta_val}")
    if dati.get("sommario"):
        st.caption(dati["sommario"])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Budget", f"€{dati.get('budget_totale', itinerario.get('budget', 0))}")
    col2.metric("Giorni", len(dati.get("giorni", [])))
    col3.metric("Persone", dati.get("num_persone", itinerario.get("num_persone", 1)))
    col4.metric("Tipo vacanza", dati.get("tipo_vacanza", itinerario.get("tipo_vacanza", "")))

    dettagli = [f"📅 {itinerario['data_inizio']} → {itinerario['data_fine']}"]
    if dati.get("hotel"):
        dettagli.append(f"🏨 {dati['hotel']}")
    co2 = dati.get("co2_risparmiata_kg", 0)
    if co2:
        dettagli.append(f"🌿 -{co2} kg CO₂ risparmiati")
    st.caption("  ·  ".join(dettagli))


def _render_consigli(dati):
    consigli_eco = dati.get("consigli_eco", [])
    if consigli_eco:
        st.subheader("🌿 Viaggio sostenibile")
        for consiglio in consigli_eco:
            st.write(f"♻️ {consiglio}")

    consigli = dati.get("consigli_generali", [])
    if consigli:
        st.subheader("💡 Consigli pratici")
        for consiglio in consigli:
            st.write(f"✦ {consiglio}")


# ── PAGINA PRINCIPALE ─────────────────────────────────────────────────────────

def timeline_page():
    st.title("✈️ Travel Planner")

    itinerary_id = st.session_state.get("current_itinerary_id")
    if not itinerary_id:
        st.error("Nessun itinerario selezionato.")
        if st.button("⬅️ Torna agli itinerari"):
            st.session_state.page = "view_itineraries"
            st.rerun()
        return

    itinerario = get_itinerary_by_id(itinerary_id)
    if not itinerario:
        st.error("Itinerario non trovato.")
        return

    # ── BARRA AZIONI ─────────────────────────────────────────────────────────
    col_back, col_regen, col_reset = st.columns([2, 1, 1])
    with col_back:
        if st.button("⬅️ Indietro"):
            st.session_state.page = "view_itineraries"
            st.rerun()
    with col_regen:
        if st.button("🔄 Rigenera"):
            st.session_state[f"show_regen_{itinerary_id}"] = True
    with col_reset:
        if st.button("↩️ Reset modifiche"):
            key = _chiave_giorni_modificati(itinerary_id)
            if key in st.session_state:
                del st.session_state[key]
            st.rerun()

    if st.session_state.get(f"show_regen_{itinerary_id}", False):
        _pannello_rigenera(itinerary_id, itinerario)

    _genera_se_mancante(itinerary_id, itinerario)

    dati = _parse_ai_json(itinerario["ai_itinerario"])
    if not dati:
        st.error("Errore nel parsing del JSON. Prova a rigenerare.")
        return

    _render_hero(dati, itinerario)

    giorni_originali = dati.get("giorni", [])
    if not giorni_originali:
        st.warning("Nessun giorno trovato. Prova a rigenerare.")
        return

    _render_meteo(giorni_originali)
    _render_currency(dati)
    _render_mappa(giorni_originali)
    _render_piatti(dati.get("piatti_tipici", []))

    # ── TIMELINE GIORNI EDITABILE ─────────────────────────────────────────────
    st.subheader("📅 Il tuo programma giorno per giorno")
    st.info("Puoi eliminare o riordinare le attività con i pulsanti sotto ogni card. "
            "Usa '↩️ Reset modifiche' per tornare all'itinerario originale.")

    giorni_editati = _get_edited_giorni(itinerary_id, giorni_originali)
    tab_labels = [f"Giorno {g.get('giorno', i + 1)}" for i, g in enumerate(giorni_editati)]
    tabs = st.tabs(tab_labels)

    for giorno_idx, (tab, giorno) in enumerate(zip(tabs, giorni_editati)):
        with tab:
            _render_giorno(giorno, giorno_idx, itinerary_id, giorni_editati)

    _render_consigli(dati)