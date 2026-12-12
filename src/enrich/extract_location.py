# MissionRadar Free  --  Extraction Localisation via Ollama

import json
from typing import List, Dict, Any
from enrich.ollama_client import get_ollama_client
from enrich.prompts import LOCATION_EXTRACTION_PROMPT, LOCATION_SCHEMA


DEPT_REGION_MAP = {
    "75": "Ile-de-France", "77": "Ile-de-France", "78": "Ile-de-France",
    "91": "Ile-de-France", "92": "Ile-de-France", "93": "Ile-de-France",
    "94": "Ile-de-France", "95": "Ile-de-France",
    "69": "Auvergne-Rhone-Alpes", "42": "Auvergne-Rhone-Alpes",
    "13": "Provence-Alpes-Cote d'Azur", "31": "Occitanie",
    "59": "Hauts-de-France", "67": "Grand Est", "44": "Pays de la Loire",
    "33": "Nouvelle-Aquitaine", "35": "Bretagne", "67": "Grand Est",
}

CITY_DEPT_MAP = {
    "paris": "75", "bologne-billancourt": "92", "saint-denis": "93",
    "montreuil": "93", "nanterre": "92", "creteil": "94",
    "versailles": "78", "courbevoie": "92", "ruel-malmaison": "92",
    "levallois-perret": "92", "issy-les-moulineaux": "92",
    "vincennes": "94", "neuilly-sur-seine": "92", "rouen": "76",
    "lyon": "69", "villeurbanne": "69", "marseille": "13",
    "toulouse": "31", "lille": "59", "bordeaux": "33",
    "nantes": "44", "strasbourg": "67", "montpellier": "34",
}


def extract_location(title: str, description: str, location_raw: str) -> Dict[str, Any]:
    """Extrait localisation normalisee via Ollama + fallback heuristique"""

    client = get_ollama_client()

    prompt = LOCATION_EXTRACTION_PROMPT.format(
        title=title[:200],
        description=description[:3000],
        location_raw=location_raw[:500]
    )

    try:
        result = client.generate_json(
            model="qwen2.5:7b",
            prompt=prompt,
            schema=LOCATION_SCHEMA,
            options={"temperature": 0.1, "num_predict": 512}
        )

        # Completer departement/region si ville trouvee
        city = result.get("city", "").lower().strip()
        if city and not result.get("department"):
            result["department"] = CITY_DEPT_MAP.get(city, "")
        if result.get("department") and not result.get("region"):
            result["region"] = DEPT_REGION_MAP.get(result["department"], "")

        return result

    except Exception as e:
        print(f"[WARN] Location extraction failed: {e}")
        return fallback_location_extract(title, description, location_raw)


def fallback_location_extract(title: str, description: str, location_raw: str) -> Dict[str, Any]:
    """Fallback heuristique sans LLM"""
    full_text = f"{title} {description} {location_raw}".lower()

    # Remote policy
    remote_policy = "unknown"
    if any(kw in full_text for kw in ["full remote", "100% remote", "teletravail integral", "remote france", "anywhere in france"]):
        remote_policy = "full_remote"
    elif any(kw in full_text for kw in ["hybride", "hybrid", "teletravail partiel", "partial remote", "jours sur site"]):
        remote_policy = "hybrid"
    elif any(kw in full_text for kw in ["presentiel", "sur site", "on site", "bureau"]):
        remote_policy = "onsite"

    # Ville depuis location_raw ou texte
    city = ""
    for known_city in CITY_DEPT_MAP.keys():
        if known_city in full_text:
            city = known_city.title()
            break

    if not city and location_raw:
        city = location_raw.split(',')[0].strip().title()

    department = CITY_DEPT_MAP.get(city.lower(), "")
    region = DEPT_REGION_MAP.get(department, "")

    # Max commute si hybride
    max_commute = None
    if remote_policy == "hybrid":
        import re
        matches = re.findall(r'(?:moins de|max|maximum|jusqu\'?\s?a|up to)\s*(\d+)\s*min', full_text)
        if matches:
            max_commute = int(matches[0])

    return {
        "city": city,
        "department": department,
        "region": region,
        "remote_policy": remote_policy,
        "max_commute_min": max_commute
    }


def enrich_offers_location(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    for offer in offers:
        title = offer.get("title", "")
        desc = offer.get("description_clean", offer.get("description", ""))
        loc_raw = offer.get("location_raw", "")
        loc_data = extract_location(title, desc, loc_raw)
        offer.update(loc_data)
    return offers