# MissionRadar Free  --  Source Freelance-info.fr RSS

from typing import List, Dict, Any
from config import get_target_keywords
from ingest.sources.rss_base import fetch_rss_source
from ingest.normalize import JobOffer


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    urls = params.get("urls", [])
    if not urls:
        print("[WARN] Freelance-info: pas d'URLs configurees")
        return []

    keywords = get_target_keywords().include
    offers = fetch_rss_source(urls, "freelance_info", keywords, max_per_feed=30)

    return [offer.model_dump() for offer in offers]