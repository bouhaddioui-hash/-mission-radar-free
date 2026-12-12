# MissionRadar Free  --  Source Free-Work RSS

from typing import List, Dict, Any
from config import get_target_keywords
from ingest.sources.rss_base import fetch_rss_source
from ingest.normalize import JobOffer


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    urls = params.get("urls", [])
    if not urls:
        print("[WARN] Free-Work: pas d'URLs configurees")
        return []

    keywords = get_target_keywords().include
    offers = fetch_rss_source(urls, "free_work", keywords, max_per_feed=30)

    return [offer.model_dump() for offer in offers]


if __name__ == "__main__":
    test_url = "https://www.free-work.com/fr/tech-it/rss?contract=freelance&search=oracle+pl%2Fsql+informatica"
    offers = fetch({"urls": [test_url]})
    print(f"Found {len(offers)} offers")
    for o in offers[:3]:
        print(f"  - {o['title']}")