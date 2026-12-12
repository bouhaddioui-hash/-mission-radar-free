# MissionRadar Free  --  Runner Matching & Alerting
# Charge offres enrichies -> Hard filters -> Skills + Semantic + LLM Judge -> Alertes

#!/usr/bin/env python3

import json
import sys
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone

from ingest.store import get_unmatched_offers, store_offers, init_database
from match.score import compute_batch_scores
from notify.resend_client import send_immediate_alert
from notify.slack_webhook import send_slack_alert
from config import get_profile


def load_offers_from_file(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text())


def save_offers_to_file(offers: List[Dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(offers, ensure_ascii=False, indent=2))


def main():
    print("[MissionRadar Free] Matching Started")
    print(f"[{datetime.now(timezone.utc).isoformat()}]")

    init_database()

    # Charger offres enrichies non matchees
    input_path = Path(__file__).parent.parent.parent / "data" / "enrich_latest.json"
    offers = load_offers_from_file(input_path)

    if not offers:
        # Fallback DB
        from ingest.store import get_unmatched_offers
        from ingest.normalize import JobOffer
        db_offers = get_unmatched_offers(limit=500)
        offers = [o.model_dump() for o in db_offers]
        print(f"[FILE] Fallback DB: {len(offers)} offres")

    if not offers:
        print("[EMPTY] Aucune offre a matcher")
        return

    print(f"[INFO] Matching de {len(offers)} offres...")

    # Calcul scores
    scored_offers = compute_batch_scores(offers)

    # Separer par verdict
    immediate_alerts = []
    digest_offers = []

    profile = get_profile()
    email_cfg = profile.get("notifications", {}).get("email", {})
    min_immediate = email_cfg.get("min_score_for_alert", 70)
    min_digest = email_cfg.get("min_score_for_digest", 55)

    for offer in scored_offers:
        score = offer.get("match_score", 0)
        verdict = offer.get("match_verdict", "EXCLU")

        if score >= min_immediate and verdict in ("TRES_FORT", "FORT"):
            immediate_alerts.append(offer)
        elif score >= min_digest:
            digest_offers.append(offer)

    print(f"[RESULTS]")
    print(f"  - Alertes immediates (≥{min_immediate}): {len(immediate_alerts)}")
    print(f"  - Pour digest (≥{min_digest}): {len(digest_offers)}")

    # Envoyer alertes immediates
    email_sent = 0
    slack_sent = 0

    for offer in immediate_alerts:
        match_data = {k: v for k, v in offer.items() if k.startswith("match_")}

        # Email
        if send_immediate_alert(offer, match_data):
            email_sent += 1

        # Slack (optionnel)
        if send_slack_alert(offer, match_data):
            slack_sent += 1

    print(f"[EMAIL] Emails envoyes: {email_sent}")
    print(f"[SLACK] Slack envoyes: {slack_sent}")

    # Stocker resultats en base
    from ingest.normalize import JobOffer
    job_offers = [JobOffer(**o) for o in scored_offers]
    stored = store_offers(job_offers)
    print(f"[DB] {stored} offres mises a jour en base")

    # Sauvegarder pour digest
    output_path = Path(__file__).parent.parent.parent / "data" / "match_latest.json"
    save_offers_to_file(scored_offers, output_path)

    # Sauvegarder liste digest separement
    digest_path = Path(__file__).parent.parent.parent / "data" / "digest_latest.json"
    save_offers_to_file(digest_offers, digest_path)

    print("\n[OK] Matching termine")


if __name__ == "__main__":
    main()