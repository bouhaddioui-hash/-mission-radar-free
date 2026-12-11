# MissionRadar Free — Source Collective.work
# API publique : https://api.collective.work/v1/jobs

import httpx
import json
from typing import List, Dict, Any
from datetime import datetime, timezone

from src.ingest.normalize import JobOffer, FREELANCE_KEYWORDS, EXCLUDED_CONTRACT_KEYWORDS
from src.ingest.http_client import get_http_client


BASE_URL = "https://api.collective.work/v1/jobs"

TARGET_KEYWORDS = [
    "oracle", "pl/sql", "plsql", "informatica", "powercenter", "idmc", "iics",
    "business analyst", "amoa", "product owner", "data product", "data analyst",
    "data engineer", "data governance", "data quality", "chef de projet data",
    "décisionnel", "decisionnel", "reporting", "bi", "power bi", "talend",
    "etl", "elt", "sql", "postgresql", "mysql", "dba", "administration",
    "tuning", "modélisation", "merise", "uml", "recueil", "pilotage",
    "agile", "scrum", "data management", "gouvernance", "qualité",
    "formateur", "enseignant", "vacataire", "intervenant", "pédagogique",
    "jury", "titre professionnel", "rncp", "certification", "soutenance",
    "examen", "évaluateur", "correcteur", "membre de jury", "président de jury"
]


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Récupère les missions depuis Collective.work API"""

    limit = params.get("limit", 200)
    contract_types = params.get("contract_types", ["freelance"])
    locations = params.get("locations", ["france"])

    all_offers = []
    page = 1
    per_page = min(50, limit)

    # Headers anti-bot plus réalistes pour Collective (Cloudflare)
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
        "Referer": "https://collective.work/",
        "Origin": "https://collective.work",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "Sec-CH-UA": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        "Sec-CH-UA-Mobile": "?0",
        "Sec-CH-UA-Platform": '"Windows"',
    }

    with get_http_client(timeout=30.0, headers=headers) as client:
        while len(all_offers) < limit:
            request_params = {
                "page": page,
                "per_page": per_page,
            }

            # Ajouter filtres si supportés par l'API
            if contract_types:
                for ct in contract_types:
                    request_params.setdefault("contract_types[]", []).append(ct)
            if locations:
                for loc in locations:
                    request_params.setdefault("locations[]", []).append(loc)

            try:
                resp = client.get(BASE_URL, params=request_params)
                if resp.status_code == 403:
                    print(f"[WARN] Collective 403 - tentative avec délai...")
                    import time
                    time.sleep(2)
                    # Retry once with extra headers
                    resp = client.get(BASE_URL, params=request_params)
                resp.raise_for_status()
                data = resp.json()
            except Exception as e:
                print(f"[ERROR] Collective API error: {e}")
                break

            jobs = data.get("data", [])
            if not jobs:
                break

            all_offers.extend(jobs)

            # Pagination
            meta = data.get("meta", {})
            if page >= meta.get("last_page", 1):
                break
            page += 1

    # Filtrer pertinence localement (API ne filtre pas par mots-clés métier)
    filtered = filter_relevant(all_offers)

    # Convertir au format brut attendu
    raw_offers = []
    for job in filtered[:limit]:
        raw_offers.append(collective_to_raw(job))

    return raw_offers


def filter_relevant(jobs: List[Dict]) -> List[Dict]:
    """Filtre local par mots-clés métier + freelance explicite"""
    relevant = []
    for job in jobs:
        text = f"{job.get('title', '')} {job.get('description', '')}".lower()

        # Freelance obligatoire
        has_freelance = any(kw in text for kw in FREELANCE_KEYWORDS)
        has_excluded = any(kw in text for kw in EXCLUDED_CONTRACT_KEYWORDS)

        if not has_freelance or has_excluded:
            continue

        # Mots-clés métier
        if not any(kw in text for kw in TARGET_KEYWORDS):
            continue

        relevant.append(job)

    return relevant


def collective_to_raw(job: Dict) -> Dict[str, Any]:
    """Convertit format Collective → dict brut pour normalisation"""

    # Localisation
    location = job.get("location", {})
    city = location.get("city", "")
    country = location.get("country", "France")
    remote = location.get("remote", False)

    # TJM
    tjm_min = job.get("daily_rate_min")
    tjm_max = job.get("daily_rate_max")
    tjm_raw = ""
    if tjm_min and tjm_max:
        tjm_raw = f"{tjm_min}-{tjm_max}€/jour"
    elif tjm_min:
        tjm_raw = f"≥{tjm_min}€/jour"
    elif tjm_max:
        tjm_raw = f"≤{tjm_max}€/jour"

    # URL
    url = job.get("url", f"https://collective.work/jobs/{job.get('id')}")

    return {
        "id": str(job.get("id", "")),
        "url": url,
        "title": job.get("title", ""),
        "company": job.get("company", {}).get("name", ""),
        "company_url": job.get("company", {}).get("url", ""),
        "description": job.get("description", ""),
        "contract_type": "freelance",  # Collective = freelance only
        "location_raw": f"{city}, {country}".strip(", "),
        "city": city,
        "remote_policy": "full_remote" if remote else "unknown",
        "publication_date": job.get("published_at", ""),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "tjm_min": tjm_min,
        "tjm_max": tjm_max,
        "tjm_raw": tjm_raw,
        "duration": job.get("duration", ""),
        "start_date": job.get("starts_at", ""),
        "seniority": job.get("experience_level", ""),
        "raw_payload": job
    }


# Test standalone
if __name__ == "__main__":
    offers = fetch({"limit": 10})
    print(f"Found {len(offers)} relevant offers")
    for o in offers[:3]:
        print(f"  - {o['title']} @ {o['company']} ({o['tjm_raw']})")