#questo file permette le connessione ad OpenStreetMap
import math
import json
import urllib.request
import urllib.parse
from typing import List, Dict, Optional

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

OSM_CATEGORY_MAP = {
    "tourism=museum":          {"tipo": "museo",        "emoji": "🏛️",  "durata_base": 90,  "score_base": 85},
    "tourism=attraction":      {"tipo": "monumento",    "emoji": "🗿",   "durata_base": 45,  "score_base": 80},
    "tourism=gallery":         {"tipo": "museo",        "emoji": "🎨",   "durata_base": 60,  "score_base": 78},
    "tourism=viewpoint":       {"tipo": "natura",       "emoji": "🌄",   "durata_base": 25,  "score_base": 72},
    "historic=monument":       {"tipo": "monumento",    "emoji": "🏛️",  "durata_base": 30,  "score_base": 75},
    "historic=castle":         {"tipo": "monumento",    "emoji": "🏰",  "durata_base": 60,  "score_base": 82},
    "historic=ruins":          {"tipo": "monumento",    "emoji": "🏚️",  "durata_base": 40,  "score_base": 70},
    "leisure=park":            {"tipo": "relax",        "emoji": "🌳",   "durata_base": 40,  "score_base": 60},
    "leisure=garden":          {"tipo": "natura",       "emoji": "🌸",   "durata_base": 35,  "score_base": 65},
    "natural=beach":           {"tipo": "spiaggia",     "emoji": "🏖️",  "durata_base": 120, "score_base": 85},
    "amenity=restaurant":      {"tipo": "ristorante",   "emoji": "🍽️",  "durata_base": 75,  "score_base": 70},
    "amenity=cafe":            {"tipo": "colazione",    "emoji": "☕",   "durata_base": 30,  "score_base": 55},
    "amenity=bar":             {"tipo": "bar",          "emoji": "🍸",   "durata_base": 45,  "score_base": 58},
    "amenity=theatre":         {"tipo": "vita_notturna","emoji": "🎭",  "durata_base": 120, "score_base": 80},
    "shop=mall":               {"tipo": "shopping",     "emoji": "🛍️",  "durata_base": 60,  "score_base": 50},
    "leisure=nature_reserve":  {"tipo": "natura",       "emoji": "🌿",   "durata_base": 90,  "score_base": 75},
}

DURATA_CATEGORIA = {
    "museo": 90, "monumento": 40, "natura": 50, "relax": 45,
    "ristorante": 75, "colazione": 30, "bar": 40, "aperitivo": 45,
    "shopping": 60, "vita_notturna": 120, "spiaggia": 120,
    "trasporto": 20, "sveglia": 20, "hotel": 15, "altro": 30,
}


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat/2)**2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon/2)**2)
    return R * 2 * math.asin(math.sqrt(a))


def _geocode_city(city: str): #geolocalizzazione della città
    try:
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({
            "q": city, "format": "json", "limit": 1
        })
        req = urllib.request.Request(url, headers={"User-Agent": "TravelPlannerApp/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception:
        pass
    return None, None


def _overpass_query(lat: float, lon: float, radius_m: int, tag: str) -> List[Dict]: #uso una query overpass per interrogare OSM

    key, value = tag.split("=", 1)
    query = f"""
[out:json][timeout:25];
(
  node["{key}"="{value}"](around:{radius_m},{lat},{lon});
  way["{key}"="{value}"](around:{radius_m},{lat},{lon});
);
out center tags 30;
"""
    try:
        data_encoded = urllib.parse.urlencode({"data": query}).encode()
        req = urllib.request.Request(
            OVERPASS_URL, data=data_encoded,
            headers={"User-Agent": "TravelPlannerApp/1.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read()).get("elements", [])
    except Exception:
        return []


def fetch_poi(city: str, max_poi: int = 30, radius_m: int = 5000) -> List[Dict]: #le query vengono raggruppate raccogliendo i risultati in una lista unica
    
    lat, lon = _geocode_city(city)
    if lat is None:
        return []

    pois_raw = []
    seen_names = set()

    for tag, cat in OSM_CATEGORY_MAP.items():
        elements = _overpass_query(lat, lon, radius_m, tag)
        for el in elements:
            tags = el.get("tags", {})
            name = (tags.get("name") or tags.get("name:it") or
                    tags.get("name:en") or "").strip()
            if not name or name.lower() in seen_names:
                continue

            
            if el.get("type") == "node":
                p_lat, p_lon = el.get("lat"), el.get("lon")
            else:
                center = el.get("center", {})
                p_lat, p_lon = center.get("lat"), center.get("lon")

            if not p_lat or not p_lon:
                continue

            dist_km = _haversine(lat, lon, p_lat, p_lon)
            seen_names.add(name.lower())

            pois_raw.append({
                "nome": name,
                "tipo": cat["tipo"],
                "emoji": cat["emoji"],
                "lat": p_lat,
                "lng": p_lon,
                "dist_centro_km": round(dist_km, 2),
                "durata_minuti": DURATA_CATEGORIA.get(cat["tipo"], cat["durata_base"]),
                "score": cat["score_base"],
                "costo_stimato": 0,
                "indirizzo": (tags.get("addr:street", "") + " " +
                              tags.get("addr:housenumber", "")).strip(),
                "website": tags.get("website", ""),
                "orario_apertura": tags.get("opening_hours", ""),
                "descrizione_ai": "",
                "consiglio_pro_ai": "",
                "mezzo_trasporto": "",
                "eco_score": 10,
                "co2_saved": 0,
            })

    
    pois_raw.sort(key=lambda x: x["score"], reverse=True)
    return pois_raw[:max_poi]


def travel_time_matrix(pois: List[Dict]) -> List[List[int]]: #creazione della matrice di tempi necessaria per optimizer.py

    n = len(pois)
    matrix = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            dist = _haversine(pois[i]["lat"], pois[i]["lng"],
                              pois[j]["lat"], pois[j]["lng"])
            speed = 4.5 if dist <= 1.5 else (14 if dist <= 5.0 else 22)
            matrix[i][j] = max(5, int((dist / speed) * 60))
    return matrix