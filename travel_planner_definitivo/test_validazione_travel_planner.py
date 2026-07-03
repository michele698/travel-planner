#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test di validazione e verifica per il progetto Travel Planner sostenibile.

Uso consigliato dal terminale:
    1) Copia questo file nella cartella principale del progetto, cioè dove ci sono
       app.py, optimizer.py, ai_generator.py, database.py, timeline.py.
    2) Esegui:
       python test_validazione_travel_planner.py

In alternativa:
       python test_validazione_travel_planner.py --project-dir /percorso/del/progetto

Il file non usa API reali e non fa chiamate a OpenStreetMap/Groq: per i test end-to-end
usa dati fittizi e monkeypatch delle funzioni esterne. In questo modo può essere usato
anche offline per verificare la logica principale del codice.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import traceback
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Piccolo framework di test senza dipendere da pytest/unittest esterni
# ---------------------------------------------------------------------------

@dataclass
class TestResult:
    name: str
    passed: bool
    details: str = ""
    warning: bool = False


RESULTS: List[TestResult] = []
PROJECT_DIR: Optional[Path] = None


def record(name: str, passed: bool, details: str = "", warning: bool = False) -> None:
    RESULTS.append(TestResult(name=name, passed=passed, details=details, warning=warning))


def check(condition: bool, message: str = "Condizione non soddisfatta") -> None:
    if not condition:
        raise AssertionError(message)


def run_test(name: str):
    def decorator(fn: Callable[[], None]):
        def wrapper():
            try:
                fn()
                record(name, True, "OK")
            except AssertionError as exc:
                record(name, False, str(exc))
            except Exception as exc:
                record(name, False, f"Errore inatteso: {exc}\n{traceback.format_exc(limit=2)}")
        wrapper.__name__ = fn.__name__
        return wrapper
    return decorator


def import_project_module(module_name: str):
    if str(PROJECT_DIR) not in sys.path:
        sys.path.insert(0, str(PROJECT_DIR))
    return importlib.import_module(module_name)


# ---------------------------------------------------------------------------
# Dati fittizi usati nei test: nessuna rete, nessuna API reale
# ---------------------------------------------------------------------------


def sample_pois() -> List[Dict[str, Any]]:
    """POI realistici ma fittizi, con coordinate nel centro di Roma."""
    return [
        {
            "nome": "Colosseo",
            "tipo": "monumento",
            "emoji": "🏛️",
            "lat": 41.8902,
            "lng": 12.4922,
            "durata_minuti": 90,
            "score": 95,
            "costo_stimato": 18,
            "indirizzo": "Piazza del Colosseo",
            "descrizione_ai": "Anfiteatro romano simbolo della città.",
            "consiglio_pro_ai": "Prenotare in anticipo.",
            "mezzo_trasporto": "",
            "eco_score": 10,
            "co2_saved": 0,
        },
        {
            "nome": "Pantheon",
            "tipo": "monumento",
            "emoji": "🏛️",
            "lat": 41.8986,
            "lng": 12.4769,
            "durata_minuti": 60,
            "score": 90,
            "costo_stimato": 5,
            "indirizzo": "Piazza della Rotonda",
            "descrizione_ai": "Tempio antico nel centro storico.",
            "consiglio_pro_ai": "Andare presto per evitare code.",
            "mezzo_trasporto": "",
            "eco_score": 10,
            "co2_saved": 0,
        },
        {
            "nome": "Villa Borghese",
            "tipo": "relax",
            "emoji": "🌳",
            "lat": 41.9142,
            "lng": 12.4922,
            "durata_minuti": 75,
            "score": 78,
            "costo_stimato": 0,
            "indirizzo": "Villa Borghese",
            "descrizione_ai": "Parco urbano adatto a una pausa verde.",
            "consiglio_pro_ai": "Ideale per una passeggiata.",
            "mezzo_trasporto": "",
            "eco_score": 10,
            "co2_saved": 0,
        },
        {
            "nome": "Fontana di Trevi",
            "tipo": "monumento",
            "emoji": "⛲",
            "lat": 41.9009,
            "lng": 12.4833,
            "durata_minuti": 35,
            "score": 85,
            "costo_stimato": 0,
            "indirizzo": "Piazza di Trevi",
            "descrizione_ai": "Una delle fontane più famose al mondo.",
            "consiglio_pro_ai": "Meglio visitarla al mattino.",
            "mezzo_trasporto": "",
            "eco_score": 10,
            "co2_saved": 0,
        },
    ]


class FakeGroq:
    """Sostituto locale di Groq usato per non chiamare davvero l'AI."""

    def __init__(self, api_key: Optional[str] = None):
        self.chat = self.Chat()

    class Chat:
        def __init__(self):
            self.completions = self.Completions()

        class Completions:
            def create(self, **kwargs):
                messages = kwargs.get("messages", [])
                prompt = messages[-1].get("content", "") if messages else ""

                # Fase 1: scoring POI
                if '"pois"' in prompt and "Per ogni POI assegna" in prompt:
                    try:
                        match = re.search(r"POI:\s*(\[.*?\])\s*Rispondi", prompt, flags=re.S)
                        poi_list = json.loads(match.group(1)) if match else []
                    except Exception:
                        poi_list = []
                    payload = {
                        "pois": [
                            {
                                "id": p.get("id", i),
                                "durata_minuti": max(30, int(p.get("durata_base", 45))),
                                "score": min(100, int(p.get("score_base", 50)) + 5),
                                "descrizione": f"Descrizione AI sintetica per {p.get('nome', 'POI')}.",
                                "consiglio_pro": "Consiglio pratico generato in modo controllato.",
                            }
                            for i, p in enumerate(poi_list)
                        ]
                    }
                # Fase 3: narrativa
                else:
                    n_match = re.search(r"esattamente\s+(\d+)\s+elementi", prompt)
                    n = int(n_match.group(1)) if n_match else 1
                    payload = {
                        "sommario": "Itinerario sostenibile generato per test.",
                        "valuta_locale": "EUR",
                        "tasso_cambio": 1.0,
                        "simbolo_valuta": "€",
                        "co2_risparmiata_kg": 12,
                        "titoli_giorni": [f"Giornata sostenibile {i+1}" for i in range(n)],
                        "highlight_giorni": ["Percorso compatto e spostamenti sostenibili" for _ in range(n)],
                        "meteo_giorni": [
                            {
                                "condizione": "Soleggiato",
                                "temp_min": 16,
                                "temp_max": 25,
                                "emoji": "☀️",
                                "consiglio_meteo": "Portare borraccia e cappello.",
                            }
                            for _ in range(n)
                        ],
                        "ristoranti_pranzo": ["Trattoria Locale" for _ in range(n)],
                        "ristoranti_cena": ["Osteria Tipica" for _ in range(n)],
                        "piatti_tipici": [
                            {
                                "nome": "Piatto tipico",
                                "descrizione": "Descrizione del piatto.",
                                "prezzo_medio": "€10-15",
                                "emoji": "🍝",
                                "dove_provarlo": "Centro storico",
                            }
                        ],
                        "packing_list": {
                            "documenti": ["Carta d'identità"],
                            "abbigliamento": ["Scarpe comode"],
                            "tecnologia": ["Caricabatterie"],
                            "salute": ["Crema solare"],
                            "accessori": ["Borraccia riutilizzabile"],
                        },
                        "consigli_generali": ["Prenotare le attrazioni principali."],
                        "consigli_eco": ["Preferire mezzi pubblici e percorsi a piedi."],
                        "budget_breakdown": {
                            "alloggio_stimato": 400,
                            "cibo_stimato": 250,
                            "trasporti_stimato": 80,
                            "attrazioni_stimato": 120,
                            "shopping_extra_stimato": 50,
                        },
                    }

                content = json.dumps(payload, ensure_ascii=False)

                class Message:
                    pass

                class Choice:
                    pass

                class Response:
                    pass

                msg = Message()
                msg.content = content
                choice = Choice()
                choice.message = msg
                resp = Response()
                resp.choices = [choice]
                return resp


def install_import_stubs() -> None:
    """Crea piccoli stub per dipendenze UI/API se non sono installate nell'ambiente di test.

    Serve solo per importare i moduli e testare funzioni pure come parser, optimizer e pipeline mockata.
    Non sostituisce l'installazione reale delle dipendenze quando si esegue l'app Streamlit.
    """
    import types
    import importlib.util

    if importlib.util.find_spec("groq") is None and "groq" not in sys.modules:
        groq_stub = types.ModuleType("groq")
        groq_stub.Groq = FakeGroq
        sys.modules["groq"] = groq_stub

    if importlib.util.find_spec("streamlit") is None and "streamlit" not in sys.modules:
        st_stub = types.ModuleType("streamlit")
        st_stub.session_state = {}
        def _noop(*args, **kwargs):
            return None
        def _false_button(*args, **kwargs):
            return False
        st_stub.markdown = _noop
        st_stub.error = _noop
        st_stub.button = _false_button
        st_stub.rerun = _noop
        st_stub.columns = lambda *args, **kwargs: []
        st_stub.text_area = lambda *args, **kwargs: ""
        st_stub.spinner = lambda *args, **kwargs: __import__('contextlib').nullcontext()

        components_pkg = types.ModuleType("streamlit.components")
        v1_stub = types.ModuleType("streamlit.components.v1")
        v1_stub.html = _noop

        sys.modules["streamlit"] = st_stub
        sys.modules["streamlit.components"] = components_pkg
        sys.modules["streamlit.components.v1"] = v1_stub


# ---------------------------------------------------------------------------
# Test dei punti di Validazione e Verifica
# ---------------------------------------------------------------------------


@run_test("1. Inserimento dati corretti: salvataggio utente e itinerario su SQLite")
def test_inserimento_dati_corretti_db() -> None:
    database = import_project_module("database")
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            database.init_database()
            ok = database.register_user("mario.rossi@example.com", "Password123", "Mario", "Rossi", 24)
            check(ok, "La registrazione dell'utente valido non è riuscita.")
            user = database.authenticate_user("mario.rossi@example.com", "Password123")
            check(user is not None and user["email"] == "mario.rossi@example.com", "Autenticazione fallita.")
            itinerary_id = database.save_itinerary(
                user_id=user["id"],
                citta="Roma",
                data_inizio="2026-07-01",
                data_fine="2026-07-03",
                interessi="musei, monumenti, cibo locale",
                budget=900,
                tipo_budget="Totale del gruppo",
                hotel="Hotel Test",
                num_persone=2,
                tipo_vacanza="Piacere",
            )
            saved = database.get_itinerary_by_id(itinerary_id)
            check(saved is not None, "Itinerario non recuperato dal database.")
            check(saved["citta"] == "Roma", "La città salvata non coincide.")
            check(saved["budget"] == 900, "Il budget salvato non coincide.")
            check(saved["num_persone"] == 2, "Il numero persone salvato non coincide.")
        finally:
            os.chdir(old_cwd)


@run_test("2. Inserimento dati incompleti: presenza controlli su città/interessi e date")
def test_inserimento_dati_incompleti_source_validation() -> None:
    source = (PROJECT_DIR / "crea_itinerario.py").read_text(encoding="utf-8")
    check("if not all([citta, interessi])" in source, "Manca il controllo su città/interessi obbligatori.")
    check("data_inizio >= data_fine" in source, "Manca il controllo sulle date non valide.")
    check("Compila almeno città e interessi" in source, "Manca il messaggio di errore per campi obbligatori.")
    check("La data di ritorno deve essere successiva alla partenza" in source, "Manca il messaggio di errore sulle date.")


@run_test("3. Budget molto basso: la generazione non va in crash e produce budget stimato")
def test_budget_molto_basso_optimizer() -> None:
    optimizer = import_project_module("optimizer")
    poi_fetcher = import_project_module("poi_fetcher")
    pois = sample_pois()[:2]
    for i, p in enumerate(pois):
        p["id"] = i
    matrix = poi_fetcher.travel_time_matrix(pois)
    giorni = optimizer.optimize_itinerary(
        pois=pois,
        time_matrix=matrix,
        data_inizio="2026-07-01",
        data_fine="2026-07-02",
        budget_totale=20,
        tipo_budget="Totale del gruppo",
        num_persone=2,
    )
    check(len(giorni) == 2, "Non sono stati generati i giorni previsti.")
    for giorno in giorni:
        check("budget_giornaliero_stimato" in giorno, "Manca il budget giornaliero stimato.")
        check(isinstance(giorno["attivita"], list) and giorno["attivita"], "Il giorno non contiene attività.")


@run_test("4. Viaggio breve: generazione timeline per pochi giorni")
def test_viaggio_breve() -> None:
    optimizer = import_project_module("optimizer")
    poi_fetcher = import_project_module("poi_fetcher")
    pois = sample_pois()[:3]
    for i, p in enumerate(pois):
        p["id"] = i
    matrix = poi_fetcher.travel_time_matrix(pois)
    giorni = optimizer.optimize_itinerary(
        pois=pois,
        time_matrix=matrix,
        data_inizio="2026-07-01",
        data_fine="2026-07-02",
        budget_totale=400,
        tipo_budget="A persona",
        num_persone=1,
    )
    check(len(giorni) == 2, "Un viaggio breve 01/07-02/07 deve produrre 2 giorni.")
    check(all(g["attivita"] for g in giorni), "Ogni giorno deve contenere attività.")


@run_test("5. Viaggio lungo: generazione timeline multi-giorno")
def test_viaggio_lungo() -> None:
    optimizer = import_project_module("optimizer")
    poi_fetcher = import_project_module("poi_fetcher")
    pois = sample_pois()
    for i, p in enumerate(pois):
        p["id"] = i
    matrix = poi_fetcher.travel_time_matrix(pois)
    giorni = optimizer.optimize_itinerary(
        pois=pois,
        time_matrix=matrix,
        data_inizio="2026-07-01",
        data_fine="2026-07-08",
        budget_totale=1500,
        tipo_budget="Totale del gruppo",
        num_persone=2,
    )
    check(len(giorni) == 8, "Un viaggio 01/07-08/07 deve produrre 8 giorni.")
    check(all("data" in g and "giorno" in g for g in giorni), "Ogni giorno deve avere numero e data.")


@run_test("6. Destinazione non valida/POI assenti: fallback senza crash")
def test_destinazione_non_valida_fallback() -> None:
    optimizer = import_project_module("optimizer")
    giorni = optimizer.optimize_itinerary(
        pois=[],
        time_matrix=[],
        data_inizio="2026-07-01",
        data_fine="2026-07-02",
        budget_totale=300,
        tipo_budget="A persona",
        num_persone=1,
    )
    check(len(giorni) == 2, "Anche senza POI deve essere prodotto un numero coerente di giorni.")
    for giorno in giorni:
        titoli = [a.get("titolo", "") for a in giorno.get("attivita", [])]
        check(any("Mattina libera" in t or "libera" in t.lower() for t in titoli), "Manca il fallback di tempo libero.")
        check(any(a.get("tipo") == "ristorante" for a in giorno.get("attivita", [])), "Mancano pranzo/cena di fallback.")


@run_test("7. Generazione timeline: orari, pasti e ordine cronologico")
def test_timeline_orari_pasti_ordine() -> None:
    optimizer = import_project_module("optimizer")
    poi_fetcher = import_project_module("poi_fetcher")
    pois = sample_pois()
    for i, p in enumerate(pois):
        p["id"] = i
    matrix = poi_fetcher.travel_time_matrix(pois)
    giorni = optimizer.optimize_itinerary(
        pois=pois,
        time_matrix=matrix,
        data_inizio="2026-07-01",
        data_fine="2026-07-03",
        budget_totale=900,
        tipo_budget="Totale del gruppo",
        num_persone=2,
    )
    check(giorni, "Nessun giorno generato.")
    for giorno in giorni:
        attivita = giorno.get("attivita", [])
        check(attivita, "Giorno senza attività.")
        minuti = []
        for a in attivita:
            ora = a.get("ora")
            check(isinstance(ora, str) and re.match(r"^\d{2}:\d{2}$", ora), f"Orario non valido: {ora}")
            h, m = map(int, ora.split(":"))
            minuti.append(h * 60 + m)
        check(minuti == sorted(minuti), "Le attività non sono ordinate cronologicamente.")
        check(any(a.get("tipo") == "sveglia" for a in attivita), "Manca il blocco sveglia/colazione.")
        check(any("Pranzo" in a.get("titolo", "") for a in attivita), "Manca il pranzo.")
        check(any("Cena" in a.get("titolo", "") for a in attivita), "Manca la cena.")


@run_test("8. Consigli sostenibili: mezzo eco, eco_score e CO2 risparmiata")
def test_sostenibilita_mezzi_co2() -> None:
    optimizer = import_project_module("optimizer")
    eco_short = optimizer._mezzo_eco(0.3)
    eco_mid = optimizer._mezzo_eco(3.0)
    eco_long = optimizer._mezzo_eco(25.0)
    check("piedi" in eco_short["mezzo"].lower(), "Per distanza breve dovrebbe suggerire piedi.")
    check("metro" in eco_mid["mezzo"].lower() or "tram" in eco_mid["mezzo"].lower(), "Per distanza media dovrebbe suggerire metro/tram.")
    check("treno" in eco_long["mezzo"].lower() or "pullman" in eco_long["mezzo"].lower(), "Per distanza lunga dovrebbe suggerire treno/pullman.")
    for eco in (eco_short, eco_mid, eco_long):
        check(0 <= eco["eco_score"] <= 100, "eco_score fuori intervallo 0-100.")
        check(eco["co2_saved"] >= 0, "CO2 risparmiata negativa.")


@run_test("9. Formula Haversine e matrice tempi: distanze e tempi coerenti")
def test_haversine_e_matrice_tempi() -> None:
    optimizer = import_project_module("optimizer")
    poi_fetcher = import_project_module("poi_fetcher")
    d_zero = optimizer._haversine(41.8902, 12.4922, 41.8902, 12.4922)
    check(abs(d_zero) < 0.001, "La distanza tra coordinate identiche deve essere circa zero.")
    d_roma = optimizer._haversine(41.8902, 12.4922, 41.8986, 12.4769)
    check(1.0 <= d_roma <= 2.0, f"Distanza Colosseo-Pantheon non plausibile: {d_roma:.2f} km")
    pois = sample_pois()[:3]
    matrix = poi_fetcher.travel_time_matrix(pois)
    check(len(matrix) == 3 and all(len(row) == 3 for row in matrix), "Matrice tempi con dimensioni errate.")
    check(all(matrix[i][i] == 0 for i in range(3)), "La diagonale della matrice tempi deve essere zero.")
    check(all(matrix[i][j] >= 5 for i in range(3) for j in range(3) if i != j), "I tempi tra POI diversi devono essere almeno 5 minuti.")


@run_test("10. JSON strutturato: parsing robusto della risposta AI")
def test_parsing_json_timeline() -> None:
    timeline = import_project_module("timeline")
    raw = "Ecco il risultato:\n{\"citta\": \"Roma\", \"giorni\": [{\"giorno\": 1}]}\nFine."
    parsed = timeline._parse_ai_json(raw)
    check(isinstance(parsed, dict), "Il parser non ha estratto il JSON da testo extra.")
    check(parsed.get("citta") == "Roma", "Il JSON estratto non contiene i dati attesi.")
    check(timeline._parse_ai_json("testo senza json") is None, "Testo non JSON dovrebbe restituire None.")


@run_test("11. Modifica timeline: ricalcolo orari dopo eliminazione/spostamento")
def test_ricalcolo_orari() -> None:
    timeline = import_project_module("timeline")
    attivita = [
        {"titolo": "A", "ora": "08:00", "durata_minuti": 60},
        {"titolo": "B", "ora": "10:30", "durata_minuti": 45},
        {"titolo": "C", "ora": "14:00", "durata_minuti": 30},
    ]
    out = timeline._ricalcola_orari(attivita)
    check([a["ora"] for a in out] == ["08:00", "09:00", "09:45"], "Gli orari non sono stati ricalcolati in cascata.")


@run_test("12. Pipeline end-to-end mockata: fetch POI + AI + optimizer + JSON finale")
def test_pipeline_end_to_end_mockata() -> None:
    ai_generator = import_project_module("ai_generator")
    poi_fetcher = import_project_module("poi_fetcher")

    original_groq = ai_generator.Groq
    original_fetch = ai_generator.fetch_poi
    original_matrix = ai_generator.travel_time_matrix

    try:
        ai_generator.Groq = FakeGroq
        ai_generator.fetch_poi = lambda citta, max_poi=30: sample_pois()
        ai_generator.travel_time_matrix = poi_fetcher.travel_time_matrix

        raw = ai_generator.genera_itinerario_ai(
            citta="Roma",
            data_inizio="01/07/2026",
            data_fine="03/07/2026",
            interessi="musei, monumenti, cucina locale",
            budget=900,
            tipo_budget="Totale del gruppo",
            nome_utente="Mario",
            hotel="Hotel Test",
            num_persone=2,
            tipo_vacanza="Piacere",
        )
        data = json.loads(raw)
        check(data.get("citta") == "Roma", "La città non è presente nel JSON finale.")
        check(len(data.get("giorni", [])) == 3, "Il JSON finale non contiene 3 giorni.")
        check(data.get("consigli_eco"), "Mancano consigli eco nel JSON finale.")
        check(data.get("packing_list"), "Manca la packing list nel JSON finale.")
        check(data["giorni"][0].get("meteo"), "Manca il meteo associato ai giorni.")
        check(any(a.get("tipo") == "ristorante" for g in data["giorni"] for a in g.get("attivita", [])), "Mancano ristoranti/pranzo-cena nella timeline.")
    finally:
        ai_generator.Groq = original_groq
        ai_generator.fetch_poi = original_fetch
        ai_generator.travel_time_matrix = original_matrix


# ---------------------------------------------------------------------------
# Controlli extra utili per la relazione, ma non bloccanti
# ---------------------------------------------------------------------------


def extra_security_warning() -> None:
    secrets = PROJECT_DIR / ".streamlit" / "secrets.toml"
    if not secrets.exists():
        record("Extra sicurezza: file secrets.toml non presente nel progetto", True, "OK", warning=True)
        return
    text = secrets.read_text(encoding="utf-8", errors="ignore")
    # Cerca un possibile token Groq reale. È volutamente prudente: segnala warning, non fallisce i test.
    if re.search(r"gsk_[A-Za-z0-9_-]{20,}", text):
        record(
            "Extra sicurezza: secrets.toml contiene una possibile chiave API reale",
            True,
            "WARNING: prima della consegna sostituire la chiave con un placeholder o usare variabili d'ambiente.",
            warning=True,
        )
    else:
        record("Extra sicurezza: nessuna chiave API reale rilevata in secrets.toml", True, "OK", warning=True)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def find_default_project_dir() -> Path:
    here = Path.cwd()
    if (here / "app.py").exists() and (here / "optimizer.py").exists():
        return here
    possible = here / "travel_planner_completo"
    if (possible / "app.py").exists() and (possible / "optimizer.py").exists():
        return possible
    # Caso tipico quando il file viene eseguito da /mnt/data e il progetto è stato estratto accanto
    possible2 = Path("/mnt/data/tp/travel_planner_completo")
    if (possible2 / "app.py").exists() and (possible2 / "optimizer.py").exists():
        return possible2
    return here


def main() -> int:
    global PROJECT_DIR

    parser = argparse.ArgumentParser(description="Test validazione/verifica Travel Planner sostenibile")
    parser.add_argument("--project-dir", default=None, help="Cartella del progetto Travel Planner")
    args = parser.parse_args()

    PROJECT_DIR = Path(args.project_dir).resolve() if args.project_dir else find_default_project_dir().resolve()

    required = ["app.py", "database.py", "optimizer.py", "poi_fetcher.py", "ai_generator.py", "timeline.py", "crea_itinerario.py"]
    missing = [f for f in required if not (PROJECT_DIR / f).exists()]
    if missing:
        print("ERRORE: cartella progetto non valida.")
        print(f"Percorso usato: {PROJECT_DIR}")
        print("File mancanti:", ", ".join(missing))
        print("Suggerimento: esegui con --project-dir /percorso/travel_planner_completo")
        return 2

    # Import del progetto
    sys.path.insert(0, str(PROJECT_DIR))
    install_import_stubs()

    tests = [
        test_inserimento_dati_corretti_db,
        test_inserimento_dati_incompleti_source_validation,
        test_budget_molto_basso_optimizer,
        test_viaggio_breve,
        test_viaggio_lungo,
        test_destinazione_non_valida_fallback,
        test_timeline_orari_pasti_ordine,
        test_sostenibilita_mezzi_co2,
        test_haversine_e_matrice_tempi,
        test_parsing_json_timeline,
        test_ricalcolo_orari,
        test_pipeline_end_to_end_mockata,
    ]

    print("=" * 78)
    print("TEST VALIDAZIONE E VERIFICA - TRAVEL PLANNER SOSTENIBILE")
    print("=" * 78)
    print(f"Cartella progetto: {PROJECT_DIR}")
    print("Nota: i test end-to-end usano mock locali, quindi non chiamano API esterne.\n")

    for test in tests:
        test()

    extra_security_warning()

    passed = sum(1 for r in RESULTS if r.passed and not r.warning)
    failed = sum(1 for r in RESULTS if (not r.passed) and not r.warning)
    warnings = sum(1 for r in RESULTS if r.warning)
    total_blocking = sum(1 for r in RESULTS if not r.warning)

    for i, r in enumerate(RESULTS, 1):
        if r.warning:
            status = "WARN"
        else:
            status = "PASS" if r.passed else "FAIL"
        print(f"[{status}] {i:02d}. {r.name}")
        if r.details and r.details != "OK":
            print(f"       Dettagli: {r.details}")

    print("\n" + "-" * 78)
    print(f"Risultato: {passed}/{total_blocking} test bloccanti superati, {failed} falliti, {warnings} warning.")

    if failed == 0:
        print("ESITO FINALE: tutti i punti principali di Validazione e Verifica risultano soddisfatti.")
        return 0
    else:
        print("ESITO FINALE: alcuni punti NON risultano soddisfatti. Vedi i FAIL sopra.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
