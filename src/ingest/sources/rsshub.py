# MissionRadar Free — Source RSSHub (self-hosted)
# Pour sites sans RSS natif : LinkedIn, Glassdoor, entreprises, etc.
# Nécessite une instance RSSHub déployée (Render free tier, Railway, ou GitHub Actions)

from typing import List, Dict, Any
from src.config import get_target_keywords
from src.ingest.sources.rss_base import fetch_rss_source
from src.ingest.normalize import JobOffer


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    url = params.get("url")
    if not url:
        print("⚠️ RSSHub: URL manquante")
        return []

    # Vérifier que l'URL est accessible (RSSHub déployé)
    if "${RSSHUB_URL}" in url:
        print("⚠️ RSSHub: Variable RSSHUB_URL non résolue (configurer secret GitHub)")
        return []

    keywords = get_target_keywords().include
    offers = fetch_rss_source([url], "rsshub", keywords, max_per_feed=50)

    return [offer.model_dump() for offer in offers]


if __name__ == "__main__":
    # Test avec URL locale si RSSHub tourne en local
    import os
    test_url = os.getenv("RSSHUB_TEST_URL", "http://localhost:1200/linkedin/jobs/oracle+informatica+data+freelance/france")
    offers = fetch({"url": test_url})
    print(f"Found {len(offers)} offers")