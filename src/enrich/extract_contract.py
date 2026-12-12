# MissionRadar Free  --  Extraction Contrat + Formation/Jury via Ollama

import json
from typing import List, Dict, Any
from enrich.ollama_client import get_ollama_client
from enrich.prompts import CONTRACT_EXTRACTION_PROMPT, CONTRACT_SCHEMA


def extract_contract(title: str, description: str) -> Dict[str, Any]:
    """Extrait type de contrat et detection formation/jury"""

    client = get_ollama_client()

    prompt = CONTRACT_EXTRACTION_PROMPT.format(
        title=title[:200],
        description=description[:3000]
    )

    try:
        result = client.generate_json(
            model="qwen2.5:7b",
            prompt=prompt,
            schema=CONTRACT_SCHEMA,
            options={"temperature": 0.1, "num_predict": 512}
        )

        return {
            "contract_type": result.get("contract_type", "unknown"),
            "is_formation_jury": result.get("is_formation_jury", 0),
            "formation_type": result.get("formation_type", ""),
            "formation_organisme": result.get("formation_organisme", "")
        }

    except Exception as e:
        print(f"[WARN] Contract extraction failed: {e}")
        return fallback_contract_extract(title, description)


def fallback_contract_extract(title: str, description: str) -> Dict[str, Any]:
    """Fallback heuristique"""
    from ingest.normalize import (
        detect_contract_type, detect_formation_jury, FREELANCE_KEYWORDS,
        EXCLUDED_CONTRACT_KEYWORDS, FORMATION_JURY_KEYWORDS
    )

    full_text = f"{title} {description}".lower()

    contract_type = detect_contract_type(full_text)
    is_fj, fj_type, fj_org = detect_formation_jury(full_text)

    return {
        "contract_type": contract_type,
        "is_formation_jury": is_fj,
        "formation_type": fj_type,
        "formation_organisme": fj_org
    }


def enrich_offers_contract(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    for offer in offers:
        title = offer.get("title", "")
        desc = offer.get("description_clean", offer.get("description", ""))
        contract_data = extract_contract(title, desc)
        offer.update(contract_data)
    return offers