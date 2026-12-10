# MissionRadar Free — Runner Enrichissement
# Charge offres brutes → Ollama extraction → embeddings → stocke

#!/usr/bin/env python3

import json
import sys
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone

from src.ingest.store import get_unmatched_offers, store_offers, store_embeddings, init_database
from src.enrich.extract_skills import enrich_offers_skills
from src.enrich.extract_tjm import enrich_offers_tjm
from src.enrich.extract_location import enrich_offers_location
from src.enrich.extract_contract import enrich_offers_contract
from src.enrich.extract_date import enrich_offers_dates
from src.enrich.embed import embed_offers_batch


def load_offers_from_file(path: Path) -> List[Dict[str, Any]]:
    """Charge offres depuis fichier JSON (artefact ingestion)"""
    if not path.exists():
        print(f"⚠️ Fichier non trouvé: {path}")
        return []

    data = json.loads(path.read_text())
    print(f"📥 Chargé {len(data)} offres depuis {path}")
    return data


def save_offers_to_file(offers: List[Dict[str, Any]], path: Path) -> None:
    """Sauvegarde offres enrichies pour étape matching"""
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(offers, ensure_ascii=False, indent=2))
    print(f"📄 Offres enrichies sauvegardées: {path}")


def main():
    print("🔮 MissionRadar Free — Enrichment Started")
    print(f"⏰ {datetime.now(timezone.utc).isoformat()}")

    # Init DB
    init_database()

    # Charger offres depuis artefact ingestion
    input_path = Path(__file__).parent.parent.parent / "data" / "ingest_latest.json"
    offers = load_offers_from_file(input_path)

    if not offers:
        # Fallback: charger depuis DB (non matchées)
        from src.ingest.store import get_unmatched_offers
        offers = [o.model_dump() for o in get_unmatched_offers(limit=500)]
        print(f"📥 Fallback DB: {len(offers)} offres non enrichies")

    if not offers:
        print("📭 Aucune offre à enrichir")
        return

    print(f"🔄 Enrichissement de {len(offers)} offres...")

    # Pipeline d'enrichissement séquentiel
    print("\n📝 Extraction compétences...")
    offers = enrich_offers_skills(offers)

    print("💰 Extraction TJM...")
    offers = enrich_offers_tjm(offers)

    print("📍 Extraction localisation...")
    offers = enrich_offers_location(offers)

    print("📋 Extraction contrat + formation/jury...")
    offers = enrich_offers_contract(offers)

    print("📅 Extraction dates + seniority...")
    offers = enrich_offers_dates(offers)

    print("🧮 Génération embeddings...")
    embeddings = embed_offers_batch(offers)

    # Stocker en base
    from src.ingest.normalize import JobOffer
    job_offers = [JobOffer(**o) for o in offers]
    stored = store_offers(job_offers)
    print(f"💾 {stored} offres mises à jour en base")

    # Stocker embeddings
    stored_emb = store_embeddings(embeddings)
    print(f"🧮 {stored_emb} embeddings stockés")

    # Sauvegarder pour matching
    output_path = Path(__file__).parent.parent.parent / "data" / "enrich_latest.json"
    save_offers_to_file(offers, output_path)

    # Stats
    with_skills = sum(1 for o in offers if o.get("skills"))
    with_tjm = sum(1 for o in offers if o.get("tjm_min") or o.get("tjm_max"))
    with_loc = sum(1 for o in offers if o.get("city"))
    fj_count = sum(1 for o in offers if o.get("is_formation_jury"))

    print(f"\n📊 Stats enrichissement:")
    print(f"  - Avec compétences: {with_skills}/{len(offers)}")
    print(f"  - Avec TJM: {with_tjm}/{len(offers)}")
    print(f"  - Avec localisation: {with_loc}/{len(offers)}")
    print(f"  - Formation/Jury: {fj_count}")

    print("\n✅ Enrichment terminé")


if __name__ == "__main__":
    main()