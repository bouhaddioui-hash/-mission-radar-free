# MissionRadar Free — Source Kicklox
# API publique : https://api.kicklox.com (documentation limitée, reverse-engineered)

import httpx
import json
from typing import List, Dict, Any
from datetime import datetime, timezone

from src.ingest.normalize import JobOffer, FREELANCE_KEYWORDS, EXCLUDED_CONTRACT_KEYWORDS


BASE_URL = "https://api.kicklox.com/api/v1/missions"

TARGET_KEYWORDS = [
    "oracle", "pl/sql", "plsql", "informatica", "powercenter", "idmc", "iics",
    "business analyst", "amoa", "product owner", "data product", "data analyst",
    "data engineer", "data governance", "data quality", "chef de projet data",
    "décisionnel", "decisionnel", "reporting", "bi", "power bi", "talend",
    "etl", "elt", "sql", "postgresql", "mysql", "dba", "administration",
    "tuning", "modélisation", "merise", "uml", "recueil", "pilotage",
    "agile", "scrum", "data management", "gouvernance", "qualité"
]


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Récupère les missions depuis Kicklox API"""

    limit = params.get("limit", 100)

    all_offers = []
    page = 1
    per_page = min(50, limit)

    headers = {
        "Accept": "application/json",
        "User-Agent": "MissionRadarFree/1.0"
    }

    with httpx.Client(timeout=30.0, headers=headers) as client:
        while len(all_offers) < limit:
            request_params = {
                "page": page,
                "per_page": per_page,
                "contract_type": "freelance",
                "country": "FR"
            }

            try:
                resp = client.get(BASE_URL, params=request_params)
                if resp.status_code == 404:
                    # Essayer endpoint alternatif
                    resp = client.get("https://api.kicklox.com/missions", params=request_params)
                resp.raise_for_status()
                data = resp.json()
            except Exception as e:
                print(f"❌ Kicklox API error: {e}")
                # Fallback: essayer de scraper la page web
                return fetch_fallback(limit)

            jobs = data.get("data", data.get("missions", []))
            if not jobs:
                break

            all_offers.extend(jobs)

            # Pagination
            if isinstance(data, dict):
                pagination = data.get("pagination", data.get("meta", {}))
                if page >= pagination.get("last_page", pagination.get("total_pages", 1)):
                    break
            page += 1

    # Filtrer pertinence
    filtered = filter_relevant(all_offers)

    raw_offers = []
    for job in filtered[:limit]:
        raw_offers.append(kicklox_to_raw(job))

    return raw_offers


def fetch_fallback(limit: int) -> List[Dict[str, Any]]:
    """Fallback: scraping page web Kicklox"""
    # À implémenter si API ne marche pas
    print("⚠️ Kicklox fallback non implémenté")
    return []


def filter_relevant(jobs: List[Dict]) -> List[Dict]:
    """Filtre local par mots-clés"""
    relevant = []
    for job in jobs:
        text = f"{job.get('title', '')} {job.get('description', '')}".lower()

        has_freelance = any(kw in text for kw in FREELANCE_KEYWORDS)
        has_excluded = any(kw in text for kw in EXCLUDED_CONTRACT_KEYWORDS)

        if not has_freelance or has_excluded:
            continue

        if not any(kw in text for kw in TARGET_KEYWORDS):
            continue

        relevant.append(job)

    return relevant


def kicklox_to_raw(job: Dict) -> Dict[str, Any]:
    """Convertit format Kicklox → dict brut"""

    # Kicklox structure peut varier
    location = job.get("location", {})
    city = location.get("city", "") if isinstance(location, dict) else str(location)
    remote = job.get("remote", False)

    tjm_min = job.get("daily_rate_min", job.get("tjm_min"))
    tjm_max = job.get("daily_rate_max", job.get("tjm_max"))
    tjm_raw = ""
    if tjm_min and tjm_max:
        tjm_raw = f"{tjm_min}-{tjm_max}€/jour"
    elif tjm_min:
        tjm_raw = f"≥{tjm_min}€/jour"
    elif tjm_max:
        tjm_raw = f"≤{tjm_max}€/jour"

    return {
        "id": str(job.get("id", job.get("slug", ""))),
        "url": job.get("url", job.get("link", f"https://kicklox.com/missions/{job.get('id', job.get('slug', ''))}")),
        "title": job.get("title", job.get("name", "")),
        "company": job.get("company", {}).get("name", "") if isinstance(job.get("company"), dict) else job.get("company_name", ""),
        "company_url": job.get("company", {}).get("url", "") if isinstance(job.get("company"), dict) else "",
        "description": job.get("description", job.get("content", "")),
        "contract_type": "freelance",
        "location_raw": f"{city}, France".strip(", "),
        "city": city,
        "remote_policy": "full_remote" if remote else "unknown",
        "publication_date": job.get("published_at", job.get("created_at", "")),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "tjm_min": tjm_min,
        "tjm_max": tjm_max,
        "tjm_raw": tjm_raw,
        "duration": job.get("duration", job.get("mission_duration", "")),
        "start_date": job.get("starts_at", job.get("start_date", "")),
        "seniority": job.get("experience_level", job.get("seniority", "")),
        "raw_payload": job
    }


if __name__ == "__main__":
    offers = fetch({"limit": 10})
    print(f"Found {len(offers)} relevant offers")
    for o in offers[:3]:
        print(f"  - {o['title']} @ {o['company']} ({o['tjm_raw']})")