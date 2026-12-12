# MissionRadar Free  --  Source Indeed Publisher API
# Gratuit : 25 000 requetes/mois
# Doc: https://ads.indeed.com/jobroll/xmlfeed

import httpx
import xml.etree.ElementTree as ET
from typing import List, Dict, Any
from datetime import datetime, timezone
from urllib.parse import quote_plus

from config import get_profile
from ingest.normalize import JobOffer, FREELANCE_KEYWORDS, EXCLUDED_CONTRACT_KEYWORDS
from ingest.http_client import get_http_client


BASE_URL = "https://api.indeed.net/ads/apisearch"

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
    """Recupere les offres via Indeed Publisher API"""

    publisher_id = params.get("publisher_id")
    if not publisher_id:
        print("[WARN] Indeed: INDEED_PUBLISHER_ID manquant")
        return []

    limit = params.get("limit", 100)
    country = params.get("country", "fr")
    radius = params.get("radius", 50)

    # Construire requete depuis profil
    profile = get_profile()
    cv_skills = profile.get("cv", {}).get("skills", [])

    # Mots-cles prioritaires pour Indeed (requete courte)
    priority_keywords = [
        "oracle", "pl/sql", "informatica", "business analyst",
        "data analyst", "data engineer", "amoa", "product owner"
    ]

    query = " OR ".join([f'"{kw}"' for kw in priority_keywords[:5]])  # Max 5 pour URL
    query += " freelance"

    # Parametres API
    api_params = {
        "publisher": publisher_id,
        "q": query,
        "l": "France",
        "co": country,
        "radius": radius,
        "jt": "contract",  # contract = freelance/contract
        "limit": min(limit, 25),  # Max 25 par requete Indeed
        "sort": "date",
        "format": "xml",
        "v": "2",
        "userip": "1.2.3.4",  # Requis mais peut etre fictif pour server-to-server
        "useragent": "MissionRadarFree/1.0"
    }

    all_offers = []

    with get_http_client(timeout=30.0) as client:
        try:
            resp = client.get(BASE_URL, params=api_params)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
        except Exception as e:
            print(f"[ERROR] Indeed API error: {e}")
            return []

    # Parser XML
    for job_elem in root.findall(".//result"):
        try:
            job = parse_indeed_job(job_elem)
            if job:
                all_offers.append(job)
        except Exception as e:
            print(f"[WARN] Parse error: {e}")
            continue

    # Filtrer pertinence (Indeed renvoie large)
    filtered = filter_relevant(all_offers)

    return filtered[:limit]


def parse_indeed_job(elem) -> Dict[str, Any]:
    """Parse un element XML Indeed"""

    def get_text(tag: str) -> str:
        child = elem.find(tag)
        return child.text if child is not None and child.text else ""

    title = get_text("jobtitle")
    company = get_text("company")
    url = get_text("url")
    description = get_text("snippet")
    location = get_text("formattedLocation")
    date_str = get_text("date")
    jobtype = get_text("jobtype")
    salary = get_text("salary")

    # URL nettoyee (Indeed ajoute des params de tracking)
    from ingest.dedup import normalize_url
    clean_url = normalize_url(url)

    # TJM depuis salary (format: "500-600 € par jour" ou similaire)
    tjm_min, tjm_max, tjm_raw = parse_salary(salary)

    return {
        "id": clean_url,
        "url": clean_url,
        "title": title,
        "company": company,
        "company_url": "",
        "description": description,
        "contract_type": detect_contract(jobtype, description),
        "location_raw": location,
        "city": extract_city(location),
        "remote_policy": detect_remote_policy_from_text(description + " " + location),
        "publication_date": parse_indeed_date(date_str),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "tjm_min": tjm_min,
        "tjm_max": tjm_max,
        "tjm_raw": tjm_raw,
        "duration": "",
        "start_date": "",
        "seniority": "",
        "raw_payload": {
            "title": title,
            "company": company,
            "location": location,
            "date": date_str,
            "jobtype": jobtype,
            "salary": salary
        }
    }


def parse_salary(salary: str) -> tuple:
    """Extrait TJM min/max depuis string salary"""
    import re
    if not salary:
        return (None, None, "")

    # Patterns: "500-600 € par jour", "500 €/jour", "500 a 600 € par jour"
    numbers = re.findall(r'(\d[\d\s]*)', salary.replace(' ', ''))
    if len(numbers) >= 2:
        try:
            return (int(numbers[0]), int(numbers[1]), salary)
        except ValueError:
            pass
    elif len(numbers) == 1:
        try:
            return (int(numbers[0]), int(numbers[0]), salary)
        except ValueError:
            pass
    return (None, None, salary)


def detect_contract(jobtype: str, description: str) -> str:
    text = f"{jobtype} {description}".lower()
    for kw in EXCLUDED_CONTRACT_KEYWORDS:
        if kw in text:
            return "excluded"
    for kw in FREELANCE_KEYWORDS:
        if kw in text:
            return "freelance"
    return "unknown"


def extract_city(location: str) -> str:
    """Extrait ville depuis location Indeed (ex: 'Paris (75)')"""
    import re
    # Format typique: "Paris (75)" ou "Paris, Ile-de-France"
    match = re.search(r'^([^,(]+)', location)
    if match:
        return match.group(1).strip()
    return ""


def detect_remote_policy_from_text(text: str) -> str:
    text_lower = text.lower()
    remote_kws = ["full remote", "100% remote", "teletravail integral", "remote france"]
    hybrid_kws = ["hybride", "hybrid", "teletravail partiel", "partial remote"]
    onsite_kws = ["presentiel", "sur site", "on site"]

    for kw in remote_kws:
        if kw in text_lower:
            return "full_remote"
    for kw in hybrid_kws:
        if kw in text_lower:
            return "hybrid"
    for kw in onsite_kws:
        if kw in text_lower:
            return "onsite"
    return "unknown"


def parse_indeed_date(date_str: str) -> str:
    """Parse date Indeed (format: 'Mon, 09 Dec 2024 10:30:00 GMT')"""
    from dateutil import parser as date_parser
    try:
        dt = date_parser.parse(date_str)
        return dt.isoformat()
    except Exception:
        return datetime.now(timezone.utc).isoformat()


def filter_relevant(jobs: List[Dict]) -> List[Dict]:
    """Filtre local par mots-cles"""
    relevant = []
    for job in jobs:
        text = f"{job.get('title', '')} {job.get('description', '')}".lower()

        if job.get("contract_type") == "excluded":
            continue

        has_freelance = any(kw in text for kw in FREELANCE_KEYWORDS)
        if not has_freelance:
            continue

        if not any(kw in text for kw in TARGET_KEYWORDS):
            continue

        relevant.append(job)

    return relevant


if __name__ == "__main__":
    import os
    os.environ["INDEED_PUBLISHER_ID"] = "test"
    offers = fetch({"publisher_id": "test", "limit": 5})
    print(f"Found {len(offers)} relevant offers")