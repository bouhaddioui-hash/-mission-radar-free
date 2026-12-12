# MissionRadar Free  --  Source Welcome to the Jungle RSS

from typing import List, Dict, Any
from config import get_target_keywords
from ingest.sources.rss_base import fetch_rss_source
from ingest.normalize import JobOffer


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    urls = params.get("urls", [])
    if not urls:
        print("[WARN] WTTJ: pas d'URLs configurees")
        return []

    keywords = get_target_keywords().include
    offers = fetch_rss_source(urls, "welcometothejungle", keywords, max_per_feed=30)

    return [offer.model_dump() for offer in offers]


if __name__ == "__main__":
    test_url = "https://www.welcometothejungle.com/fr/jobs/rss?query=freelance+oracle&refinementList%5Bcontract_type%5D%5B%5D=freelance&refinementList%5Boffice_location%5D%5B%5D=France"
    offers = fetch({"urls": [test_url]})
    print(f"Found {len(offers)} offers")