"""
optimizer.py
Costruisce la timeline giornaliera di un viaggio: prende i POI (punti di
interesse) scelti per ogni giorno e decide in che ordine visitarli, a che
ora, e quando inserire colazione, pranzo, cena e trasporti.

Per ordinare le tappe usiamo un algoritmo semplice chiamato
"nearest neighbor" (vicino più vicino): si parte dalla prima tappa e ogni
volta si sceglie come tappa successiva quella più vicina tra quelle non
ancora visitate. Non è perfetto come un vero risolutore matematico (tipo
OR-Tools), ma è molto più semplice da leggere e mantenere, ed è più che
sufficiente per un itinerario turistico di poche tappe al giorno.
"""

from typing import List, Dict
from datetime import date, timedelta
import math


START_HOUR = 8 * 60          # le visite iniziano alle 08:00
END_HOUR = 22 * 60           # la giornata si chiude alle 22:00

BREAKFAST_START = 7 * 60 + 30
BREAKFAST_DUR = 30

LUNCH_START = 13 * 60         # 13:00
LUNCH_END = 14 * 60 + 30      # 14:30 (tolleranza)
DINNER_START = 19 * 60 + 30   # 19:30
DINNER_END = 21 * 60          # 21:00

BREAK_PRANZO = 75
BREAK_CENA = 90

MAX_POI_PER_DAY = 7  # numero massimo di attrazioni per giorno (pasti esclusi)


# ---------------------------------------------------------------------------
# Funzioni di supporto
# ---------------------------------------------------------------------------

def _minuti_to_ora(minuti: int) -> str:
    """Converte un numero di minuti dalla mezzanotte in stringa 'HH:MM'."""
    ore = minuti // 60
    minuti_rimasti = minuti % 60
    return f"{ore:02d}:{minuti_rimasti:02d}"


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcola la distanza in km tra due coordinate GPS (formula haversine)."""
    raggio_terra_km = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    return raggio_terra_km * 2 * math.asin(math.sqrt(a))


def _mezzo_eco(dist_km: float) -> Dict:
    """
    In base alla distanza suggerisce un mezzo di trasporto (a piedi, bici,
    metro, bus o treno) e stima quanta CO2 si risparmia rispetto all'auto.
    Si stima che l'auto produca circa 120g di CO2 per km.
    """
    dist_km = max(0.0, dist_km)
    if dist_km == 0:
        return {"mezzo": "", "emoji": "", "eco_score": 10, "co2_saved": 0.0, "descrizione": ""}

    co2_auto = dist_km * 120  # grammi di CO2 se si usasse l'auto

    if dist_km < 0.6:
        mezzo, emoji, co2_mezzo = "🚶 A piedi", "🚶", 0.0
        descrizione = f"{round(dist_km * 1000)}m a piedi"
    elif dist_km < 2.0:
        mezzo, emoji, co2_mezzo = "🚲 Bici / monopattino", "🚲", dist_km * 8
        descrizione = f"{round(dist_km, 1)}km in bici"
    elif dist_km < 7.0:
        mezzo, emoji, co2_mezzo = "🚇 Metro / tram", "🚇", dist_km * 14
        descrizione = f"{round(dist_km, 1)}km in metro"
    elif dist_km < 20.0:
        mezzo, emoji, co2_mezzo = "🚌 Bus urbano", "🚌", dist_km * 22
        descrizione = f"{round(dist_km, 1)}km in bus"
    else:
        mezzo, emoji, co2_mezzo = "🚆 Treno / pullman", "🚆", dist_km * 35
        descrizione = f"{round(dist_km, 1)}km in treno"

    co2_saved = max(0.0, round(co2_auto - co2_mezzo, 1))
    eco_score = min(100, int(co2_saved / max(1, co2_auto) * 100))

    return {
        "mezzo": mezzo,
        "emoji": emoji,
        "eco_score": eco_score,
        "co2_saved": co2_saved,
        "descrizione": descrizione,
    }


def _pulisci_poi(poi: Dict) -> Dict:
    """Riempie con dei valori di default i campi mancanti di un POI."""
    poi = dict(poi)
    poi["titolo"] = poi.get("titolo") or poi.get("nome") or "POI"
    poi["descrizione"] = poi.get("descrizione") or poi.get("descrizione_ai") or ""
    poi["consiglio_pro"] = poi.get("consiglio_pro") or poi.get("consiglio_pro_ai") or ""
    poi["durata_minuti"] = int(poi.get("durata_minuti") or 0)
    poi["costo_stimato"] = int(poi.get("costo_stimato") or 0)
    poi["emoji"] = poi.get("emoji") or "📍"
    poi["lat"] = float(poi.get("lat") or 0)
    poi["lng"] = float(poi.get("lng") or 0)
    poi["indirizzo"] = poi.get("indirizzo") or ""
    poi["luogo"] = poi.get("luogo") or poi["titolo"]
    poi["mezzo_trasporto"] = poi.get("mezzo_trasporto") or ""
    poi["eco_score"] = int(poi.get("eco_score") or 10)
    poi["co2_saved"] = float(poi.get("co2_saved") or 0)
    poi["score"] = int(poi.get("score") or 50)
    return poi


# ---------------------------------------------------------------------------
# Blocchi della timeline: colazione, pasti, tempo libero, trasporto
# ---------------------------------------------------------------------------

def _blocco_sveglia() -> Dict:
    return {
        "id": -1, "tipo": "sveglia", "emoji": "🌅",
        "titolo": "Sveglia e colazione",
        "descrizione": "Inizia la giornata con una buona colazione.",
        "luogo": "Hotel",
        "durata_minuti": BREAKFAST_DUR,
        "costo_stimato": 8,
        "score": 100,
        "consiglio_pro": "Fai una colazione abbondante per avere energia!",
        "_ora_min": BREAKFAST_START,
        "ora": _minuti_to_ora(BREAKFAST_START),
        "lat": 0, "lng": 0, "mezzo_trasporto": "", "eco_score": 10, "co2_saved": 0,
    }


def _blocco_pasto(tipo_pasto: str, ora_inizio: int, costo: int) -> Dict:
    if tipo_pasto == "pranzo":
        titolo = "Pranzo (ristorante consigliato)"
        durata = BREAK_PRANZO
        id_blocco = -2
    else:
        titolo = "Cena (ristorante consigliato)"
        durata = BREAK_CENA
        id_blocco = -3

    return {
        "id": id_blocco, "tipo": "ristorante", "emoji": "🍽️",
        "titolo": titolo,
        "descrizione": "Pasto in un ristorante tipico consigliato dall'AI.",
        "luogo": "Ristorante locale",
        "durata_minuti": durata,
        "costo_stimato": costo,
        "score": 80,
        "consiglio_pro": "Prenota se è un locale famoso e controlla gli orari.",
        "_ora_min": ora_inizio,
        "ora": _minuti_to_ora(ora_inizio),
        "lat": 0, "lng": 0, "mezzo_trasporto": "", "eco_score": 10, "co2_saved": 0,
    }


def _blocco_tempo_libero(ora_inizio: int, durata: int, testo: str = "Tempo libero") -> Dict:
    durata = max(10, int(durata))
    return {
        "id": -10, "tipo": "relax", "emoji": "🕒",
        "titolo": testo,
        "descrizione": "Momento libero per passeggiare, shopping, foto o relax.",
        "luogo": "Centro / zona vicina",
        "durata_minuti": durata,
        "costo_stimato": 0,
        "score": 10,
        "consiglio_pro": "Approfittane per una passeggiata tranquilla o un caffè.",
        "_ora_min": ora_inizio,
        "ora": _minuti_to_ora(ora_inizio),
        "lat": 0, "lng": 0, "mezzo_trasporto": "", "eco_score": 10, "co2_saved": 0,
    }


def _blocco_trasporto(ora_inizio: int, durata: int, dist_km: float = 0.0) -> Dict:
    durata = max(5, int(durata))
    eco = _mezzo_eco(dist_km)

    if dist_km < 0.6:
        emoji = "🚶"
    elif dist_km < 2:
        emoji = "🚲"
    elif dist_km < 7:
        emoji = "🚇"
    elif dist_km < 20:
        emoji = "🚌"
    else:
        emoji = "🚆"

    return {
        "id": -11, "tipo": "trasporto", "emoji": emoji,
        "titolo": eco["mezzo"] or "Spostamento",
        "descrizione": eco["descrizione"] or "Trasferimento verso la prossima tappa.",
        "luogo": "",
        "durata_minuti": durata,
        "costo_stimato": 0,
        "score": 0,
        "consiglio_pro": "Usa i mezzi pubblici per ridurre l'impatto ambientale e risparmiare.",
        "mezzo_trasporto": eco["mezzo"],
        "eco_score": eco["eco_score"],
        "co2_saved": eco["co2_saved"],
        "_ora_min": ora_inizio,
        "ora": _minuti_to_ora(ora_inizio),
        "lat": 0, "lng": 0,
    }


# ---------------------------------------------------------------------------
# Ordinamento delle tappe (nearest neighbor)
# ---------------------------------------------------------------------------

def _ordina_poi_vicini(sub_matrix: List[List[int]]) -> List[int]:
    """
    Ordina gli indici dei POI del giorno partendo dal primo e scegliendo,
    passo dopo passo, il POI non ancora visitato più vicino all'ultimo
    aggiunto (in base ai tempi di spostamento in sub_matrix).
    """
    n = len(sub_matrix)
    if n <= 1:
        return list(range(n))

    visitati = [0]
    non_visitati = list(range(1, n))

    while non_visitati:
        ultimo_visitato = visitati[-1]

        piu_vicino = non_visitati[0]
        distanza_minima = sub_matrix[ultimo_visitato][piu_vicino]
        for indice in non_visitati[1:]:
            distanza = sub_matrix[ultimo_visitato][indice]
            if distanza < distanza_minima:
                distanza_minima = distanza
                piu_vicino = indice

        visitati.append(piu_vicino)
        non_visitati.remove(piu_vicino)

    return visitati


# ---------------------------------------------------------------------------
# Inserimento di pranzo e cena nella timeline
# ---------------------------------------------------------------------------

def _inserisci_pranzo(attivita: List[Dict], ora_corrente: int, costo: int):
    if ora_corrente < LUNCH_START:
        gap = LUNCH_START - ora_corrente
        if gap >= 20:
            attivita.append(_blocco_tempo_libero(ora_corrente, gap, "Passeggiata / tempo libero"))
        ora_corrente = LUNCH_START
    attivita.append(_blocco_pasto("pranzo", ora_corrente, costo))
    ora_corrente += BREAK_PRANZO
    return attivita, ora_corrente


def _inserisci_cena(attivita: List[Dict], ora_corrente: int, costo: int):
    if ora_corrente < DINNER_START:
        gap = DINNER_START - ora_corrente
        if gap >= 30:
            attivita.append(_blocco_tempo_libero(ora_corrente, gap, "Tempo libero / relax"))
        ora_corrente = DINNER_START
    attivita.append(_blocco_pasto("cena", ora_corrente, costo))
    ora_corrente += BREAK_CENA
    return attivita, ora_corrente


# ---------------------------------------------------------------------------
# Costruzione della timeline di un singolo giorno
# ---------------------------------------------------------------------------

def _crea_timeline_giorno(pois: List[Dict], sub_matrix: List[List[int]],
                          costo_pranzo: int = 18, costo_cena: int = 28) -> List[Dict]:

    pois = [_pulisci_poi(p) for p in pois]
    ordine = _ordina_poi_vicini(sub_matrix)

    attivita: List[Dict] = []
    ora_corrente = START_HOUR
    pranzo_fatto = False
    cena_fatto = False
    indice_precedente = None

    for idx in ordine:
        poi = pois[idx]

        # calcola quanto ci vuole per arrivare da qui alla tappa precedente
        tempo_spostamento = 0
        distanza_km = 0.0
        if indice_precedente is not None:
            try:
                tempo_spostamento = int(sub_matrix[indice_precedente][idx] or 10)
            except Exception:
                tempo_spostamento = 10

            poi_precedente = pois[indice_precedente]
            if poi_precedente["lat"] and poi_precedente["lng"] and poi["lat"] and poi["lng"]:
                distanza_km = _haversine(
                    poi_precedente["lat"], poi_precedente["lng"],
                    poi["lat"], poi["lng"]
                )

        # se stiamo per superare l'orario di pranzo/cena, li inseriamo prima
        if not pranzo_fatto and ora_corrente + tempo_spostamento + poi["durata_minuti"] > LUNCH_START and ora_corrente < LUNCH_END:
            attivita, ora_corrente = _inserisci_pranzo(attivita, ora_corrente, costo_pranzo)
            pranzo_fatto = True

        if pranzo_fatto and not cena_fatto and ora_corrente + tempo_spostamento + poi["durata_minuti"] > DINNER_START and ora_corrente < DINNER_END:
            attivita, ora_corrente = _inserisci_cena(attivita, ora_corrente, costo_cena)
            cena_fatto = True

        # blocco di trasporto, solo se lo spostamento è abbastanza lungo
        if tempo_spostamento >= 8:
            attivita.append(_blocco_trasporto(ora_corrente, tempo_spostamento, distanza_km))
            ora_corrente += tempo_spostamento

        # se abbiamo sforato l'orario limite per pranzo/cena, li inseriamo comunque
        if not pranzo_fatto and ora_corrente >= LUNCH_END:
            attivita, ora_corrente = _inserisci_pranzo(attivita, ora_corrente, costo_pranzo)
            pranzo_fatto = True

        if pranzo_fatto and not cena_fatto and ora_corrente >= DINNER_END:
            attivita, ora_corrente = _inserisci_cena(attivita, ora_corrente, costo_cena)
            cena_fatto = True

        # se la tappa non entra più nella giornata, ci si ferma
        if ora_corrente + poi["durata_minuti"] > END_HOUR:
            break

        tappa = dict(poi)
        tappa["_ora_min"] = ora_corrente
        tappa["ora"] = _minuti_to_ora(ora_corrente)
        if distanza_km > 0 and not tappa.get("mezzo_trasporto"):
            eco = _mezzo_eco(distanza_km)
            tappa["mezzo_trasporto"] = eco["mezzo"]
            tappa["eco_score"] = eco["eco_score"]
            tappa["co2_saved"] = eco["co2_saved"]

        attivita.append(tappa)
        ora_corrente += poi["durata_minuti"]
        indice_precedente = idx

        n_tappe_visitate = len([a for a in attivita if a.get("id", 0) >= 0])
        if n_tappe_visitate >= MAX_POI_PER_DAY:
            break

    # se non c'è stato abbastanza tempo per pranzo/cena, li aggiungiamo alla fine
    if not pranzo_fatto:
        attivita, ora_corrente = _inserisci_pranzo(attivita, ora_corrente, costo_pranzo)

    if ora_corrente < 16 * 60:
        gap = (16 * 60) - ora_corrente
        if gap >= 30:
            attivita.append(_blocco_tempo_libero(ora_corrente, gap, "Pomeriggio libero / shopping"))
            ora_corrente += gap

    if not cena_fatto:
        attivita, ora_corrente = _inserisci_cena(attivita, ora_corrente, costo_cena)

    if ora_corrente < 21 * 60:
        gap = (21 * 60) - ora_corrente
        if gap >= 30:
            attivita.append(_blocco_tempo_libero(ora_corrente, gap, "Passeggiata serale"))
            ora_corrente += gap

    attivita.sort(key=lambda a: a.get("_ora_min", 0))
    return attivita


# ---------------------------------------------------------------------------
# Divisione dei POI tra i vari giorni del viaggio
# ---------------------------------------------------------------------------

def _dividi_poi_nei_giorni(pois: List[Dict], n_giorni: int) -> List[List[Dict]]:
    """
    Divide i POI tra i giorni del viaggio a "girotondo": prima ordina i POI
    per punteggio (i migliori prima), poi li distribuisce un giorno alla
    volta in modo che ogni giorno abbia un buon mix di attività.
    """
    if n_giorni <= 0:
        return []
    if not pois:
        return [[] for _ in range(n_giorni)]

    pois_puliti = [_pulisci_poi(p) for p in pois]
    pois_puliti.sort(key=lambda p: p["score"], reverse=True)

    giorni: List[List[Dict]] = [[] for _ in range(n_giorni)]
    for i, poi in enumerate(pois_puliti):
        giorno_scelto = i % n_giorni
        giorni[giorno_scelto].append(poi)

    risultato = []
    for lista_poi_giorno in giorni:
        lista_poi_giorno.sort(key=lambda p: p["score"], reverse=True)
        risultato.append(lista_poi_giorno[:MAX_POI_PER_DAY])
    return risultato


# ---------------------------------------------------------------------------
# Funzione principale
# ---------------------------------------------------------------------------

def optimize_itinerary(
    pois: List[Dict],
    time_matrix: List[List[int]],
    data_inizio: str,
    data_fine: str,
    budget_totale: int,
    tipo_budget: str,
    num_persone: int,
) -> List[Dict]:

    data_partenza = date.fromisoformat(data_inizio)
    data_ritorno = date.fromisoformat(data_fine)
    n_giorni = max(1, (data_ritorno - data_partenza).days + 1)

    budget_totale = int(budget_totale or 0)
    num_persone = max(1, int(num_persone or 1))

    poi_per_giorno = _dividi_poi_nei_giorni(pois, n_giorni)

    giorni = []
    for indice_giorno in range(n_giorni):
        data_del_giorno = data_partenza + timedelta(days=indice_giorno)
        pois_del_giorno = poi_per_giorno[indice_giorno]

        # costruisce la matrice dei tempi solo tra i POI scelti per questo giorno
        if len(pois_del_giorno) > 1 and time_matrix:
            id_poi_giorno = [p.get("id", 0) for p in pois_del_giorno]
            sub_matrix = []
            for id_a in id_poi_giorno:
                riga = []
                for id_b in id_poi_giorno:
                    try:
                        riga.append(int(time_matrix[id_a][id_b]))
                    except Exception:
                        riga.append(10)
                sub_matrix.append(riga)
        else:
            sub_matrix = [[0]]

        attivita = [_blocco_sveglia()]

        if pois_del_giorno:
            attivita += _crea_timeline_giorno(pois_del_giorno, sub_matrix)
        else:
            # nessun POI trovato per questo giorno: giornata di riserva
            attivita.append(_blocco_tempo_libero(START_HOUR, 240, "Mattina libera"))
            attivita.append(_blocco_pasto("pranzo", LUNCH_START, 18))
            attivita.append(_blocco_tempo_libero(LUNCH_START + BREAK_PRANZO, 300, "Pomeriggio libero"))
            attivita.append(_blocco_pasto("cena", DINNER_START, 28))

        budget_giorno = sum(a.get("costo_stimato", 0) for a in attivita)
        co2_giorno = sum(a.get("co2_saved", 0) for a in attivita)

        giorno = {
            "giorno": indice_giorno + 1,
            "data": str(data_del_giorno),
            "titolo": f"Giorno {indice_giorno + 1}",
            "highlight_del_giorno": "",
            "meteo": {"condizione": "N/D", "temp_min": 0, "temp_max": 0, "emoji": "🌤️", "consiglio_meteo": ""},
            "attivita": sorted(attivita, key=lambda a: a.get("_ora_min", 0)),
            "budget_giornaliero_stimato": budget_giorno,
            "co2_giornaliera_risparmiata": co2_giorno,
            "spesa_giorno": budget_giorno,
            "budget_speso": budget_giorno,
        }
        giorni.append(giorno)

    return giorni


ottimizza_itinerario = optimize_itinerary
