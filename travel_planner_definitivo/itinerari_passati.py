import streamlit as st
import json
from database import get_user_itineraries

PACKING_ICONS = {
    "documenti":    {"emoji": "📄", "color": "#3b82f6", "label": "Documenti"},
    "abbigliamento":{"emoji": "👗", "color": "#ec4899", "label": "Abbigliamento"},
    "tecnologia":   {"emoji": "💻", "color": "#8b5cf6", "label": "Tecnologia"},
    "salute":       {"emoji": "🏥", "color": "#10b981", "label": "Salute"},
    "accessori":    {"emoji": "🎒", "color": "#f59e0b", "label": "Accessori"},
}

DEFAULT_PACKING = {
    "documenti":    ["Passaporto / Carta d'identità", "Biglietti aereo/treno", "Prenotazione hotel", "Assicurazione viaggio", "Patente di guida"],
    "abbigliamento":["T-shirt (1 per giorno)", "Pantaloni comodi x2", "Scarpe da camminata", "Giacca/felpa", "Abito per cena elegante", "Biancheria intima", "Pigiama", "Costume da bagno"],
    "tecnologia":   ["Smartphone + caricabatterie", "Power bank", "Cuffie/auricolari", "Adattatore prese universale", "Macchina fotografica"],
    "salute":       ["Kit pronto soccorso", "SPF 50 crema solare", "Farmaci personali", "Antidolorifico", "Repellente insetti"],
    "accessori":    ["Zaino daypack", "Borraccia riutilizzabile", "Occhiali da sole", "Cappello", "Lucchetto valigia"],
}


def _parse_packing(itinerario):
    ai_raw = itinerario.get("ai_itinerario", "")
    if ai_raw:
        try:
            raw = ai_raw.strip()
            start = raw.find('{')
            end = raw.rfind('}')
            if start != -1 and end != -1:
                dati = json.loads(raw[start:end+1])
                packing = dati.get("packing_list", {})
                if packing:
                    return packing
        except Exception:
            pass
    return DEFAULT_PACKING


def _render_packing_dropdown(itinerario, idx):
    packing = _parse_packing(itinerario)
    citta = str(itinerario.get("citta", ""))
    n_giorni = 1
    try:
        from datetime import date
        d1 = date.fromisoformat(str(itinerario["data_inizio"]))
        d2 = date.fromisoformat(str(itinerario["data_fine"]))
        n_giorni = (d2 - d1).days + 1
    except Exception:
        pass

    total_items = sum(len(v) for v in packing.values())

    with st.expander("🎒 Packing List — Cosa mettere in valigia", expanded=False):
        # Header dentro l'expander
        st.markdown(
            '<div style="background:linear-gradient(135deg,rgba(59,127,228,0.2),rgba(139,92,246,0.2));border:1px solid rgba(255,255,255,0.15);border-radius:16px;padding:18px 22px;margin-bottom:20px;">'
            '<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">'
            '<div>'
            '<div style="font-size:1.1rem;font-weight:800;color:#fff;">✈️ Valigia per ' + citta + '</div>'
            '<div style="font-size:0.82rem;color:rgba(255,255,255,0.6);margin-top:3px;">' + str(n_giorni) + ' giorni · ' + str(total_items) + ' oggetti totali</div>'
            '</div>'
            '<div style="background:rgba(255,215,0,0.15);border:1px solid rgba(255,215,0,0.35);border-radius:10px;padding:6px 14px;color:#ffd700;font-size:0.82rem;font-weight:700;">🌿 Borraccia riutilizzabile inclusa!</div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True
        )

        cats = list(packing.keys())
        row1 = cats[:3]
        row2 = cats[3:]

        for row_cats in [row1, row2]:
            cols = st.columns(len(row_cats))
            for col, cat in zip(cols, row_cats):
                with col:
                    info = PACKING_ICONS.get(cat, {"emoji": "📦", "color": "#7f8c8d", "label": cat.capitalize()})
                    items = packing.get(cat, [])
                    color = info["color"]
                    emoji_c = info["emoji"]
                    label = info["label"]

                    items_html = ""
                    for item in items:
                        items_html += (
                            '<div style="display:flex;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.06);">'
                            '<div style="width:18px;height:18px;border:2px solid ' + color + ';border-radius:4px;flex-shrink:0;background:' + color + '22;"></div>'
                            '<span style="font-size:0.82rem;color:rgba(255,255,255,0.85);">' + str(item) + '</span>'
                            '</div>'
                        )

                    st.markdown(
                        '<div style="background:rgba(255,255,255,0.06);border:1px solid ' + color + '44;border-top:3px solid ' + color + ';border-radius:14px;padding:16px;height:100%;margin-bottom:12px;">'
                        '<div style="display:flex;align-items:center;gap:8px;margin-bottom:12px;">'
                        '<span style="font-size:1.4rem;">' + emoji_c + '</span>'
                        '<div>'
                        '<div style="font-weight:700;color:#fff;font-size:0.88rem;">' + label + '</div>'
                        '<div style="font-size:0.72rem;color:rgba(255,255,255,0.5);">' + str(len(items)) + ' elementi</div>'
                        '</div></div>'
                        + items_html +
                        '</div>',
                        unsafe_allow_html=True
                    )

        st.markdown(
            '<div style="background:rgba(39,174,96,0.1);border:1px solid rgba(39,174,96,0.3);border-radius:12px;padding:12px 18px;margin-top:8px;display:flex;gap:10px;align-items:center;">'
            '<span style="font-size:1.3rem;">🌿</span>'
            '<span style="font-size:0.85rem;color:rgba(255,255,255,0.8);">Porta sempre la borraccia riutilizzabile — risparmi plastica e denaro. La tua app calcola la CO₂ risparmiata ad ogni spostamento!</span>'
            '</div>',
            unsafe_allow_html=True
        )


def view_itineraries_page():
    st.markdown('<div class="app-header"><h1 class="app-title">✈️ Travel Planner</h1></div>',
                unsafe_allow_html=True)

    st.markdown("## 📚 I tuoi itinerari")

    if st.button("⬅️ Torna alla Home"):
        st.session_state.page = "home"
        st.rerun()

    itinerari = get_user_itineraries(st.session_state.user['id'])

    if not itinerari:
        st.info("🤷 Non hai ancora creato nessun itinerario. Inizia a pianificare!")
        return

    for idx, itinerario in enumerate(itinerari):
        ha_ai = bool(itinerario.get("ai_itinerario"))
        badge = "✅ AI generata" if ha_ai else "⏳ Non ancora generata"
        badge_color = "#27ae60" if ha_ai else "#e67e22"
        tipo_vac = str(itinerario.get("tipo_vacanza", ""))
        n_pers = str(itinerario.get("num_persone", 1))
        hotel = str(itinerario.get("hotel", ""))

        st.markdown(
            '<div style="background:rgba(255,255,255,0.08);backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,0.15);border-radius:22px;padding:24px 28px;margin-bottom:6px;">'
            '<div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:12px;">'
            '<div>'
            '<div style="font-size:1.6rem;font-weight:800;color:#fff;margin-bottom:6px;">🏙️ ' + str(itinerario['citta']) + '</div>'
            '<div style="color:rgba(255,255,255,0.65);font-size:0.88rem;margin-bottom:3px;">📅 ' + str(itinerario['data_inizio']) + ' → ' + str(itinerario['data_fine']) + '</div>'
            '<div style="color:rgba(255,255,255,0.65);font-size:0.88rem;margin-bottom:3px;">💶 €' + str(itinerario.get('budget', 0)) + ' ' + str(itinerario.get('tipo_budget', '')) + ' · 👥 ' + n_pers + ' persone · ✨ ' + tipo_vac + '</div>'
            + ('<div style="color:rgba(255,255,255,0.65);font-size:0.88rem;margin-bottom:3px;">🏨 ' + hotel + '</div>' if hotel else '')
            + '<div style="color:rgba(255,255,255,0.45);font-size:0.8rem;margin-top:4px;">📝 Creato il ' + str(itinerario['created_at'])[:10] + '</div>'
            '</div>'
            '<span style="background:' + ('rgba(39,174,96,0.2)' if ha_ai else 'rgba(230,126,34,0.2)') + ';color:' + badge_color + ';border:1px solid ' + badge_color + ';border-radius:20px;padding:5px 16px;font-size:0.8rem;font-weight:700;">' + badge + '</span>'
            '</div>'
            '<div style="margin-top:12px;color:rgba(255,255,255,0.55);font-size:0.85rem;font-style:italic;border-top:1px solid rgba(255,255,255,0.08);padding-top:10px;">'
            '🎯 ' + str(itinerario.get('interessi',''))[:160] + ('...' if len(str(itinerario.get('interessi',''))) > 160 else '')
            + '</div></div>',
            unsafe_allow_html=True
        )

        _render_packing_dropdown(itinerario, idx)

        if st.button("🗺️ Accedi all'itinerario — " + str(itinerario['citta']),
                      key="open_" + str(itinerario['id']),
                      use_container_width=True):
            st.session_state.current_itinerary_id = itinerario['id']
            st.session_state.page = "timeline"
            st.rerun()

        st.markdown("<div style='margin-bottom:16px'></div>", unsafe_allow_html=True)
