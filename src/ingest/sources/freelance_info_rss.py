# MissionRadar Free — Source Freelance-info.fr RSS

from typing import List, Dict, Any
from src.config import get_target_keywords
from src.ingest.sources.rss_base import fetch_rss_source
from src.ingest.normalize import JobOffer


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    urls = params.get("urls", [])
    if not urls:
        print("⚠️ Freelance-info: pas d'URLs configurées")
        return []

    keywords = get_target_keywords().include
    offers = fetch_rss_source(urls, "freelance_info", keywords, max_per_feed=30)

    return [offer.model_dump() for offer in offers]