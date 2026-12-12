# MissionRadar Free  --  Runner d'ingestion principal
# Lance toutes les sources activees, normalise, dedup, stocke

#!/usr/bin/env python3

import sys
import json
import traceback
from pathlib import Path
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

# Imports locaux
from config import get_enabled_sources, get_ingestion_config, get_target_keywords
from ingest.normalize import JobOffer, normalize_job_offer, is_relevant
from ingest.dedup import get_existing_hashes, deduplicate_offers
from ingest.store import store_offers, init_database


def import_source_module(module_path: str):
    """Importe dynamiquement un module source"""
    import importlib
    try:
        return importlib.import_module(module_path)
    except ImportError as e:
        print(f"[ERROR] Module non trouve: {module_path}  --  {e}")
        return None


def run_source(source_config) -> List[JobOffer]:
    """Execute une source et retourne des JobOffers normalisees"""
    module = import_source_module(source_config.module)
    if not module:
        return []

    params = source_config.params or {}

    try:
        # Chaque source doit exposer une fonction fetch(params) -> List[Dict]
        if hasattr(module, 'fetch'):
            raw_offers = module.fetch(params)
        elif hasattr(module, 'main'):
            raw_offers = module.main(params)
        else:
            print(f"[WARN] {source_config.name}: pas de fonction fetch() ou main()")
            return []

        if not raw_offers:
            print(f"[EMPTY] {source_config.name}: 0 offres brutes")
            return []

        print(f"[FILE] {source_config.name}: {len(raw_offers)} offres brutes")

        # Normalisation
        normalized = []
        for raw in raw_offers:
            try:
                if isinstance(raw, JobOffer):
                    offer = raw
                elif isinstance(raw, dict):
                    offer = normalize_job_offer(raw, source_config.name)
                else:
                    print(f"[WARN] Format inattendu: {type(raw)}")
                    continue

                # Verifier ID
                if not offer.id:
                    print(f"[WARN] Offre sans ID: {offer.title[:50]}")
                    continue

                normalized.append(offer)
            except Exception as e:
                print(f"[WARN] Erreur normalisation: {e}")
                continue

        print(f"[OK] {source_config.name}: {len(normalized)} normalisees")
        return normalized

    except Exception as e:
        print(f"[ERROR] {source_config.name} failed: {e}")
        traceback.print_exc()
        return []


def main():
    print("[START] MissionRadar Free  --  Ingestion Started")
    print(f"[TIME] {datetime.now(timezone.utc).isoformat()}")

    # Init DB
    init_database()

    # Config
    sources = get_enabled_sources()
    ingestion_cfg = get_ingestion_config()
    keywords = get_target_keywords()

    print(f"[LIST] Sources activees: {len(sources)}")
    for s in sources:
        print(f"  - {s.name} ({s.type})")

    # Hashes existants pour dedup
    existing_hashes = get_existing_hashes(ingestion_cfg.dedup_window_days)
    print(f"[SEARCH] Hashes existants (derniers {ingestion_cfg.dedup_window_days}j): {len(existing_hashes)}")

    # Execution parallele
    all_offers = []
    max_workers = min(ingestion_cfg.max_workers, len(sources))

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(run_source, s): s.name for s in sources}

        for future in as_completed(futures):
            name = futures[future]
            try:
                offers = future.result()
                all_offers.extend(offers)
            except Exception as e:
                print(f"[ERROR] {name} exception: {e}")

    print(f"\n[STATS] Total brut: {len(all_offers)} offres")

    # Filtrage pertinence (mots-cles)
    relevant_offers = []
    for offer in all_offers:
        if is_relevant(offer, keywords.include, keywords.exclude):
            relevant_offers.append(offer)
        else:
            # Debug: pourquoi exclue?
            pass

    print(f"[TARGET] Pertinentes (mots-cles): {len(relevant_offers)}")

    # Deduplication globale
    unique_offers = deduplicate_offers(
        relevant_offers,
        existing_hashes,
        ingestion_cfg.dedup_window_days
    )

    print(f"[CYCLE] Uniques apres dedup: {len(unique_offers)}")

    # Stockage
    if unique_offers:
        stored = store_offers(unique_offers)
        print(f"[SAVE] Stockees: {stored}")
    else:
        print("[EMPTY] Aucune nouvelle offre a stocker")

    # Sauvegarder liste pour etape enrichissement
    output_path = Path(__file__).parent.parent.parent / "data" / "ingest_latest.json"
    output_path.parent.mkdir(exist_ok=True)
    output_path.write_text(
        json.dumps([o.model_dump() for o in unique_offers], ensure_ascii=False, indent=2)
    )
    print(f"[FILE] Liste sauvegardee: {output_path}")

    print(f"\n[OK] Ingestion terminee  --  {len(unique_offers)} nouvelles offres")


if __name__ == "__main__":
    main()