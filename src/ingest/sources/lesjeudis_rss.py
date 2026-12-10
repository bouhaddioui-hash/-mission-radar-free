# MissionRadar Free — Source LesJeudis RSS

from typing import List, Dict, Any
from src.config import get_target_keywords
from src.ingest.sources.rss_base import fetch_rss_source
from src.ingest.normalize import JobOffer


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    urls = params.get("urls", [])
    if not urls:
        print("⚠️ LesJeudis: pas d'URLs configurées")
        return []

    keywords = get_target_keywords().include
    offers = fetch_rss_source(urls, "lesjeudis", keywords, max_per_feed=30)

    return [offer.model_dump() for offer in offers]


if __name__ == "__main__":
    test_url = "https://www.lesjeudis.com/rss/offres?contrat=freelance&motscles=oracle"
    offers = fetch({"urls": [test_url]})
    print(f"Found {len(offers)} offers")