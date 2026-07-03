import json
import os
from datetime import datetime
from groq import Groq
from poi_fetcher import fetch_poi, travel_time_matrix
from optimizer import optimize_itinerary

GROQ_API_KEY = os.getenv("GROQ_API_KEY")


def assegna_punteggi_poi(client, pois, citta, tipo_vacanza, interessi):
    """Chiede all'AI di stimare durata, punteggio e descrizione per ogni POI."""
    if not pois:
        return pois

    poi_da_inviare = [
        {
            "id": i,
            "nome": p["nome"],
            "tipo": p["tipo"],
            "durata_base": p.get("durata_minuti", 45),
            "score_base": p.get("score", 50),
        }
        for i, p in enumerate(pois)
    ]

    prompt = f"""Sei un esperto di viaggi a {citta}. Tipo vacanza: {tipo_vacanza}. Interessi: {interessi}.

Per ogni POI assegna: durata realistica in minuti, score importanza 0-100, descrizione 1-2 frasi, consiglio pratico.

POI: {json.dumps(poi_da_inviare, ensure_ascii=False)}

Rispondi SOLO con JSON:
{{"pois": [{{"id": 0, "durata_minuti": 90, "score": 85, "descrizione": "...", "consiglio_pro": "..."}}]}}"""

    try:
        risposta = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "Return ONLY valid JSON. No markdown, no backticks."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=3000,
            response_format={"type": "json_object"},
        )
        dati = json.loads(risposta.choices[0].message.content)
        punteggi_per_id = {p["id"]: p for p in dati.get("pois", [])}

        for i, poi in enumerate(pois):
            if i in punteggi_per_id:
                info_ai = punteggi_per_id[i]
                poi["durata_minuti"] = info_ai.get("durata_minuti", poi["durata_minuti"])
                poi["score"] = info_ai.get("score", poi["score"])
                poi["descrizione_ai"] = info_ai.get("descrizione", "")
                poi["consiglio_pro_ai"] = info_ai.get("consiglio_pro", "")
    except Exception:
        # se l'AI non risponde bene, si tengono i valori di default dei POI
        pass

    return pois


def crea_narrativa_viaggio(client, giorni_ottimizzati, citta, data_inizio, data_fine,
                           interessi, budget, tipo_budget, nome_utente, hotel,
                           num_persone, tipo_vacanza):
    """Chiede all'AI il testo di contorno: sommario, meteo, piatti tipici, consigli, ecc."""

    giorni_compatti = [
        {
            "giorno": g["giorno"],
            "data": g["data"],
            "attivita_preview": [
                {"tipo": a["tipo"], "titolo": a["titolo"]}
                for a in g.get("attivita", [])[:5]
            ],
        }
        for g in giorni_ottimizzati
    ]
    numero_giorni = len(giorni_ottimizzati)

    prompt = f"""Sei un esperto di viaggi a {citta} per {nome_utente}.
Viaggio: {data_inizio}→{data_fine}, {num_persone} persone, {tipo_vacanza}, €{budget} {tipo_budget}.
Hotel: {hotel if hotel else "da definire"}. Interessi: {interessi}.

Itinerario già ottimizzato: {json.dumps(giorni_compatti, ensure_ascii=False)}

Restituisci SOLO JSON con esattamente {numero_giorni} elementi negli array indicizzati per giorno:
{{
  "sommario": "frase entusiasmante 2 righe",
  "valuta_locale": "EUR",
  "tasso_cambio": 1.0,
  "simbolo_valuta": "€",
  "co2_risparmiata_kg": 35,
  "titoli_giorni": ["Titolo giorno 1", "Titolo giorno 2"],
  "highlight_giorni": ["highlight giorno 1", "highlight giorno 2"],
  "meteo_giorni": [{{"condizione":"Soleggiato","temp_min":16,"temp_max":26,"emoji":"☀️","consiglio_meteo":"Porta occhiali da sole"}}],
  "ristoranti_pranzo": ["Nome ristorante reale giorno 1"],
  "ristoranti_cena": ["Nome ristorante reale giorno 1"],
  "piatti_tipici": [
    {{"nome":"piatto","descrizione":"desc","prezzo_medio":"€12-18","emoji":"🍝","dove_provarlo":"posto"}}
  ],
  "packing_list": {{
    "documenti": ["Passaporto/CI","Biglietti","Assicurazione viaggio"],
    "abbigliamento": ["T-shirt per ogni giorno","Scarpe comode","Giacca leggera"],
    "tecnologia": ["Caricabatterie","Power bank","Adattatore prese"],
    "salute": ["Kit pronto soccorso","Crema solare","Farmaci personali"],
    "accessori": ["Zaino daypack","Borraccia riutilizzabile","Occhiali da sole"]
  }},
  "consigli_generali": ["consiglio 1","consiglio 2","consiglio 3"],
  "consigli_eco": ["eco consiglio 1","eco consiglio 2"],
  "budget_breakdown": {{
    "alloggio_stimato": 0,"cibo_stimato": 0,"trasporti_stimato": 0,
    "attrazioni_stimato": 0,"shopping_extra_stimato": 0
  }}
}}"""

    try:
        risposta = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "Return ONLY valid JSON. No markdown, no backticks."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=4000,
            response_format={"type": "json_object"},
        )
        return json.loads(risposta.choices[0].message.content)
    except Exception:
        return {}


def unisci_narrativa_nei_giorni(giorni, narrativa):
    """Inserisce nei giorni già calcolati i titoli, i meteo e i ristoranti generati dall'AI."""
    titoli = narrativa.get("titoli_giorni", [])
    highlights = narrativa.get("highlight_giorni", [])
    meteo_lista = narrativa.get("meteo_giorni", [])
    ristoranti_pranzo = narrativa.get("ristoranti_pranzo", [])
    ristoranti_cena = narrativa.get("ristoranti_cena", [])

    for i, giorno in enumerate(giorni):
        if i < len(titoli):
            giorno["titolo"] = titoli[i]
        if i < len(highlights):
            giorno["highlight_del_giorno"] = highlights[i]
        if i < len(meteo_lista):
            giorno["meteo"] = meteo_lista[i]

        nome_pranzo = ristoranti_pranzo[i] if i < len(ristoranti_pranzo) else "Ristorante locale"
        nome_cena = ristoranti_cena[i] if i < len(ristoranti_cena) else "Ristorante tipico"

        for attivita in giorno.get("attivita", []):
            if attivita.get("tipo") != "ristorante":
                continue
            if "Pranzo" in attivita.get("titolo", ""):
                attivita["luogo"] = nome_pranzo
                attivita["titolo"] = "Pranzo da " + nome_pranzo
            elif "Cena" in attivita.get("titolo", ""):
                attivita["luogo"] = nome_cena
                attivita["titolo"] = "Cena da " + nome_cena

    return giorni


def _normalizza_date(data_inizio, data_fine):
    """Prova a leggere le date in formato YYYY-MM-DD o DD/MM/YYYY e le riporta a YYYY-MM-DD."""
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            d1 = datetime.strptime(data_inizio, formato)
            d2 = datetime.strptime(data_fine, formato)
            return d1, d2, d1.strftime("%Y-%m-%d"), d2.strftime("%Y-%m-%d")
        except ValueError:
            continue
    # se nessun formato funziona, si usa oggi come fallback
    oggi = datetime.today()
    return oggi, oggi, data_inizio, data_fine


def genera_itinerario_ai(citta, data_inizio, data_fine, interessi, budget,
                         tipo_budget, nome_utente, hotel="", num_persone=1,
                         tipo_vacanza="Piacere"):
    """Funzione principale: genera l'itinerario completo e lo restituisce come stringa JSON."""

    client = Groq(api_key=GROQ_API_KEY)

    tipo_vacanza_pulito = (
        tipo_vacanza
        .replace("🏖️ ", "").replace("💑 ", "").replace("💼 ", "")
        .replace("👨‍👩‍👧 ", "").replace("🎒 ", "")
    )

    d1, d2, data_inizio, data_fine = _normalizza_date(data_inizio, data_fine)
    n_giorni = max(1, (d2 - d1).days + 1)

    pois = fetch_poi(citta, max_poi=min(30 + n_giorni * 3, 40))
    pois = assegna_punteggi_poi(client, pois, citta, tipo_vacanza_pulito, interessi)

    for i, poi in enumerate(pois):
        poi["id"] = i

    time_matrix = travel_time_matrix(pois) if pois else []

    giorni_ottimizzati = optimize_itinerary(
        pois=pois,
        time_matrix=time_matrix,
        data_inizio=data_inizio,
        data_fine=data_fine,
        budget_totale=int(budget),
        tipo_budget=tipo_budget,
        num_persone=int(num_persone),
    )

    narrativa = crea_narrativa_viaggio(
        client=client,
        giorni_ottimizzati=giorni_ottimizzati,
        citta=citta,
        data_inizio=data_inizio,
        data_fine=data_fine,
        interessi=interessi,
        budget=int(budget),
        tipo_budget=tipo_budget,
        nome_utente=nome_utente,
        hotel=hotel,
        num_persone=int(num_persone),
        tipo_vacanza=tipo_vacanza_pulito,
    )

    giorni_finali = unisci_narrativa_nei_giorni(giorni_ottimizzati, narrativa)

    output = {
        "citta": citta,
        "sommario": narrativa.get("sommario", f"Il tuo viaggio a {citta}!"),
        "budget_totale": int(budget),
        "tipo_budget": tipo_budget,
        "tipo_vacanza": tipo_vacanza_pulito,
        "num_persone": int(num_persone),
        "hotel": hotel,
        "co2_risparmiata_kg": narrativa.get("co2_risparmiata_kg", 35),
        "valuta_locale": narrativa.get("valuta_locale", "EUR"),
        "tasso_cambio": narrativa.get("tasso_cambio", 1.0),
        "simbolo_valuta": narrativa.get("simbolo_valuta", "€"),
        "piatti_tipici": narrativa.get("piatti_tipici", []),
        "packing_list": narrativa.get("packing_list", {}),
        "giorni": giorni_finali,
        "consigli_generali": narrativa.get("consigli_generali", []),
        "consigli_eco": narrativa.get("consigli_eco", []),
        "budget_breakdown": narrativa.get("budget_breakdown", {
            "alloggio_stimato": int(budget * 0.40),
            "cibo_stimato": int(budget * 0.30),
            "trasporti_stimato": int(budget * 0.10),
            "attrazioni_stimato": int(budget * 0.15),
            "shopping_extra_stimato": int(budget * 0.05),
        }),
    }

    return json.dumps(output, ensure_ascii=False)
