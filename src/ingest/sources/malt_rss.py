# MissionRadar Free  --  Source Malt RSS
# Utilise le parser RSS de base

from typing import List, Dict, Any
from config import get_target_keywords
from ingest.sources.rss_base import fetch_rss_source
from ingest.normalize import JobOffer


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Point d'entree pour le runner d'ingestion"""
    urls = params.get("urls", [])
    if not urls:
        print("[WARN] Malt: pas d'URLs configurees")
        return []

    keywords = get_target_keywords().include
    offers = fetch_rss_source(urls, "malt", keywords, max_per_feed=50)

    # Convertir en dict brut pour le runner
    return [offer.model_dump() for offer in offers]


# Test standalone
if __name__ == "__main__":
    import asyncio
    offers = fetch({"urls": ["https://www.malt.fr/projects/rss?skills=oracle,pl-sql,informatica&contract=freelance&location=paris,remote"]})
    print(f"Found {len(offers)} offers")
    for o in offers[:3]:
        print(f"  - {o['title']} @ {o['company']}")