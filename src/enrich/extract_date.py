# MissionRadar Free  --  Extraction Date Publication + Duree/Demarrage via Ollama

import json
from typing import List, Dict, Any
from enrich.ollama_client import get_ollama_client
from enrich.prompts import DATE_EXTRACTION_PROMPT, DURATION_START_PROMPT


def extract_publication_date(title: str, description: str, raw_date: str) -> Dict[str, Any]:
    """Extrait date de publication normalisee ISO 8601"""

    client = get_ollama_client()

    prompt = DATE_EXTRACTION_PROMPT.format(
        title=title[:200],
        description=description[:3000],
        raw_date=raw_date[:200]
    )

    try:
        result = client.generate_json(
            model="qwen2.5:7b",
            prompt=prompt,
            options={"temperature": 0.1, "num_predict": 256}
        )

        pub_date = result.get("publication_date", "")
        confidence = result.get("confidence", "low")

        # Valider format ISO
        if pub_date:
            from dateutil import parser as date_parser
            try:
                dt = date_parser.parse(pub_date)
                pub_date = dt.isoformat()
            except Exception:
                pub_date = ""
                confidence = "low"

        return {
            "publication_date": pub_date,
            "pub_date_confidence": confidence
        }

    except Exception as e:
        print(f"[WARN] Date extraction failed: {e}")
        return fallback_date_extract(raw_date)


def fallback_date_extract(raw_date: str) -> Dict[str, Any]:
    """Fallback parsing date brute"""
    if not raw_date:
        return {"publication_date": "", "pub_date_confidence": "low"}

    from dateutil import parser as date_parser
    try:
        dt = date_parser.parse(raw_date, fuzzy=True)
        return {"publication_date": dt.isoformat(), "pub_date_confidence": "medium"}
    except Exception:
        return {"publication_date": "", "pub_date_confidence": "low"}


def extract_duration_start(title: str, description: str) -> Dict[str, Any]:
    """Extrait duree mission et date de demarrage"""

    client = get_ollama_client()

    prompt = DURATION_START_PROMPT.format(
        title=title[:200],
        description=description[:3000]
    )

    try:
        result = client.generate_json(
            model="qwen2.5:7b",
            prompt=prompt,
            options={"temperature": 0.1, "num_predict": 256}
        )

        duration = result.get("duration", "")
        start_date = result.get("start_date", "")

        # Normaliser start_date
        if start_date and start_date.upper() != "ASAP":
            from dateutil import parser as date_parser
            try:
                dt = date_parser.parse(start_date)
                start_date = dt.date().isoformat()
            except Exception:
                start_date = ""

        return {
            "duration": duration,
            "start_date": start_date
        }

    except Exception as e:
        print(f"[WARN] Duration/start extraction failed: {e}")
        return {"duration": "", "start_date": ""}


def extract_seniority(title: str, description: str) -> str:
    """Detecte niveau seniority depuis texte"""
    full_text = f"{title} {description}".lower()

    if any(kw in full_text for kw in ["expert", "lead", "architecte", "principal", "15 ans", "20 ans"]):
        return "expert"
    elif any(kw in full_text for kw in ["senior", "confirme", "confirmee", "10 ans", "12 ans", "8 ans"]):
        return "senior"
    elif any(kw in full_text for kw in ["junior", "debutant", "2 ans", "3 ans", "1 an"]):
        return "junior"
    elif any(kw in full_text for kw in ["confirme", "3 ans", "4 ans", "5 ans", "6 ans", "7 ans"]):
        return "confirme"

    return "unknown"


def enrich_offers_dates(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    for offer in offers:
        title = offer.get("title", "")
        desc = offer.get("description_clean", offer.get("description", ""))
        raw_date = offer.get("publication_date", "")

        # Date publication
        date_data = extract_publication_date(title, desc, raw_date)
        offer.update(date_data)

        # Duree/Demarrage
        dur_data = extract_duration_start(title, desc)
        offer.update(dur_data)

        # Seniority
        offer["seniority"] = extract_seniority(title, desc)

    return offers