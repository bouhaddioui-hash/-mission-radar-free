#!/usr/bin/env python3
# MissionRadar Free  --  Runner Digest Quotidien
# Charge offres matchees -> Envoie email resume

import json
import sys
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone

from ingest.store import get_matched_offers
from notify.resend_client import send_daily_digest
from config import get_profile


def load_offers_from_file(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text())


def main():
    print("[STATS] MissionRadar Free  --  Daily Digest")
    print(f"[TIME] {datetime.now(timezone.utc).isoformat()}")

    # Charger depuis artefact matching
    input_path = Path(__file__).parent.parent.parent / "data" / "digest_latest.json"
    offers = load_offers_from_file(input_path)

    if not offers:
        # Fallback DB
        print("[FILE] Fallback: chargement depuis DB...")
        offers = [o.model_dump() for o in get_matched_offers(min_score=55, limit=200)]

    if not offers:
        print("[EMPTY] Aucune offre pour le digest")
        return

    # Filtrer score ≥ 55 (seuil digest)
    profile = get_profile()
    min_digest = profile.get("notifications", {}).get("email", {}).get("min_score_for_digest", 55)

    digest_offers = [o for o in offers if o.get("match_score", 0) >= min_digest]
    digest_offers.sort(key=lambda x: x.get("match_score", 0), reverse=True)

    print(f"[LIST] {len(digest_offers)} offres pour digest (score ≥ {min_digest})")

    # Envoyer
    if send_daily_digest(digest_offers):
        print("[OK] Digest envoye avec succes")
    else:
        print("[ERROR] Echec envoi digest")
        sys.exit(1)


if __name__ == "__main__":
    main()