# MissionRadar Free  --  Source TechMeUp API

import httpx
import json
from typing import List, Dict, Any
from datetime import datetime, timezone

from ingest.normalize import JobOffer, FREELANCE_KEYWORDS, EXCLUDED_CONTRACT_KEYWORDS
from ingest.http_client import get_http_client


BASE_URL = "https://api.techmeup.io/v1/jobs"

TARGET_KEYWORDS = [
    "oracle", "pl/sql", "plsql", "informatica", "powercenter", "idmc", "iics",
    "business analyst", "amoa", "product owner", "data product", "data analyst",
    "data engineer", "data governance", "data quality", "chef de projet data",
    "decisionnel", "decisionnel", "reporting", "bi", "power bi", "talend",
    "etl", "elt", "sql", "postgresql", "mysql", "dba", "administration",
    "tuning", "modelisation", "merise", "uml", "recueil", "pilotage",
    "agile", "scrum", "data management", "gouvernance", "qualite"
]


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    api_key = params.get("api_key")
    if not api_key:
        print("[WARN] TechMeUp: API key manquante")
        return []

    limit = params.get("limit", 50)

    all_offers = []
    page = 1
    per_page = min(50, limit)

    with get_http_client(timeout=30.0, headers={
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json"
    }) as client:
        while len(all_offers) < limit:
            request_params = {"page": page, "per_page": per_page}

            try:
                resp = client.get(BASE_URL, params=request_params)
                resp.raise_for_status()
                data = resp.json()
            except Exception as e:
                print(f"[ERROR] TechMeUp API error: {e}")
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

    filtered = filter_relevant(all_offers)
    raw_offers = [techmeup_to_raw(j) for j in filtered[:limit]]
    return raw_offers


def filter_relevant(jobs: List[Dict]) -> List[Dict]:
    relevant = []
    for job in jobs:
        text = f"{job.get('title', '')} {job.get('description', '')}".lower()
        if not any(kw in text for kw in FREELANCE_KEYWORDS):
            continue
        if any(kw in text for kw in EXCLUDED_CONTRACT_KEYWORDS):
            continue
        if not any(kw in text for kw in TARGET_KEYWORDS):
            continue
        relevant.append(job)
    return relevant


def techmeup_to_raw(job: Dict) -> Dict[str, Any]:
    location = job.get("location", {})
    city = location.get("city", "") if isinstance(location, dict) else str(location)
    remote = job.get("remote", False)

    tjm_min = job.get("daily_rate_min")
    tjm_max = job.get("daily_rate_max")
    tjm_raw = ""
    if tjm_min and tjm_max:
        tjm_raw = f"{tjm_min}-{tjm_max}€/jour"
    elif tjm_min:
        tjm_raw = f"≥{tjm_min}€/jour"
    elif tjm_max:
        tjm_raw = f"≤{tjm_max}€/jour"

    return {
        "id": str(job.get("id", job.get("slug", ""))),
        "url": job.get("url", f"https://techmeup.io/jobs/{job.get('id', job.get('slug', ''))}"),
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
        "duration": job.get("duration", ""),
        "start_date": job.get("starts_at", ""),
        "seniority": job.get("experience_level", ""),
        "raw_payload": job
    }


if __name__ == "__main__":
    import os
    os.environ["TECHMEUP_API_KEY"] = "test"
    offers = fetch({"api_key": "test", "limit": 5})
    print(f"Found {len(offers)} offers")