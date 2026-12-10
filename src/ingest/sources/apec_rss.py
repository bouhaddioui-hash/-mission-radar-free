# MissionRadar Free — Source APEC RSS
# 10 flux RSS ciblés configurés dans sources.yaml

from typing import List, Dict, Any
from src.config import get_target_keywords
from src.ingest.sources.rss_base import fetch_rss_source
from src.ingest.normalize import JobOffer


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    urls = params.get("urls", [])
    if not urls:
        print("⚠️ APEC: pas d'URLs configurées")
        return []

    keywords = get_target_keywords().include
    offers = fetch_rss_source(urls, "apec", keywords, max_per_feed=30)

    return [offer.model_dump() for offer in offers]


if __name__ == "__main__":
    test_url = "https://www.apec.fr/candidat/recherche-emploi.html/emploi?motsCles=oracle+pl%2Fsql&typeContrat=M&lieux=75&teletravail=true&page=0&rss=true"
    offers = fetch({"urls": [test_url]})
    print(f"Found {len(offers)} offers")
    for o in offers[:3]:
        print(f"  - {o['title']}")