# MissionRadar Free  --  Extraction TJM via Ollama

import json
from typing import List, Dict, Any, Tuple
from enrich.ollama_client import get_ollama_client
from enrich.prompts import TJM_EXTRACTION_PROMPT, TJM_SCHEMA


def extract_tjm(title: str, description: str) -> Dict[str, Any]:
    """Extrait TJM min/max depuis titre + description"""

    client = get_ollama_client()

    prompt = TJM_EXTRACTION_PROMPT.format(
        title=title[:200],
        description=description[:3000]
    )

    try:
        result = client.generate_json(
            model="qwen2.5:7b",
            prompt=prompt,
            schema=TJM_SCHEMA,
            options={"temperature": 0.1, "num_predict": 512}
        )

        # Validation
        tjm_min = result.get("tjm_min")
        tjm_max = result.get("tjm_max")
        tjm_raw = result.get("tjm_raw", "")

        # Normaliser
        if tjm_min is not None:
            tjm_min = int(tjm_min)
        if tjm_max is not None:
            tjm_max = int(tjm_max)

        return {
            "tjm_min": tjm_min,
            "tjm_max": tjm_max,
            "tjm_raw": tjm_raw or "",
            "currency": "EUR"
        }

    except Exception as e:
        print(f"[WARN] TJM extraction failed: {e}")
        return fallback_tjm_extract(title, description)


def fallback_tjm_extract(title: str, description: str) -> Dict[str, Any]:
    """Fallback regex pour TJM"""
    import re
    full_text = f"{title} {description}"

    # Patterns: 500-600€, 500€/jour, 500 € par jour, 500 a 600 euros
    patterns = [
        r'(\d{3,4})\s*[-a]\s*(\d{3,4})\s*€',           # 500-600€
        r'(\d{3,4})\s*€\s*/\s*jour',                    # 500€/jour
        r'(\d{3,4})\s*€\s*par\s*jour',                  # 500€ par jour
        r'(\d{3,4})\s*euros?\s*/\s*jour',               # 500 euros/jour
        r'TJM\s*[=:]\s*(\d{3,4})\s*[-a]\s*(\d{3,4})',   # TJM: 500-600
        r'taux\s*journalier\s*[=:]\s*(\d{3,4})',        # taux journalier: 500
    ]

    for pattern in patterns:
        matches = re.findall(pattern, full_text, re.IGNORECASE)
        if matches:
            if isinstance(matches[0], tuple) and len(matches[0]) == 2:
                try:
                    return {
                        "tjm_min": int(matches[0][0]),
                        "tjm_max": int(matches[0][1]),
                        "tjm_raw": f"{matches[0][0]}-{matches[0][1]}€/jour",
                        "currency": "EUR"
                    }
                except ValueError:
                    pass
            elif isinstance(matches[0], str):
                try:
                    val = int(matches[0])
                    return {
                        "tjm_min": val,
                        "tjm_max": val,
                        "tjm_raw": f"{val}€/jour",
                        "currency": "EUR"
                    }
                except ValueError:
                    pass

    return {
        "tjm_min": None,
        "tjm_max": None,
        "tjm_raw": "",
        "currency": "EUR"
    }


def enrich_offers_tjm(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    for offer in offers:
        title = offer.get("title", "")
        desc = offer.get("description_clean", offer.get("description", ""))
        tjm_data = extract_tjm(title, desc)
        offer.update(tjm_data)
    return offers