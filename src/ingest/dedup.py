# MissionRadar Free — Déduplication
# Hash source+URL pour dédup global + fenêtre temporelle

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import List, Set, Dict, Any, Optional
from datetime import datetime, timedelta, timezone

from src.ingest.normalize import JobOffer


DB_PATH = Path(__file__).parent.parent.parent / "data" / "missions.db"
DB_PATH.parent.mkdir(exist_ok=True)


def compute_offer_hash(source: str, url: str) -> str:
    """Hash unique pour une offre (source + URL normalisée)"""
    # Normaliser URL (retirer params tracking, fragments, trailing slash)
    normalized_url = normalize_url(url)
    return hashlib.sha256(f"{source}|{normalized_url}".encode()).hexdigest()[:16]


def normalize_url(url: str) -> str:
    """Normalise URL pour dédup robuste"""
    if not url:
        return ""
    # Retirer fragment
    url = url.split('#')[0]
    # Retirer paramètres de tracking courants
    tracking_params = [
        'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
        'ref', 'source', 'campaign', 'medium', 'tracking', 'trk',
        'fbclid', 'gclid', 'msclkid', 'dclid', 'yclid', '_ga'
    ]
    from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
    parsed = urlparse(url)
    query_params = parse_qs(parsed.query, keep_blank_values=True)
    filtered = {k: v for k, v in query_params.items() if k.lower() not in tracking_params}
    new_query = urlencode(filtered, doseq=True)
    # Retirer trailing slash
    path = parsed.path.rstrip('/')
    return urlunparse(parsed._replace(path=path, query=new_query))


def get_existing_hashes(window_days: int = 30) -> Set[str]:
    """Récupère les hashes existants en base (fenêtre glissante)"""
    if not DB_PATH.exists():
        return set()

    cutoff = (datetime.now(timezone.utc) - timedelta(days=window_days)).isoformat()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            "SELECT id FROM offers WHERE fetched_at >= ?",
            (cutoff,)
        )
        return {row['id'] for row in cursor.fetchall()}
    finally:
        conn.close()


def deduplicate_offers(
    offers: List[JobOffer],
    existing_hashes: Optional[Set[str]] = None,
    window_days: int = 30
) -> List[JobOffer]:
    """Déduplique une liste d'offres contre l'existant + intra-lot"""

    if existing_hashes is None:
        existing_hashes = get_existing_hashes(window_days)

    seen_in_batch = set()
    unique_offers = []

    for offer in offers:
        # Calculer hash si pas déjà fait
        offer_hash = offer.id or compute_offer_hash(offer.source, offer.url)

        # Dédup intra-lot
        if offer_hash in seen_in_batch:
            continue

        # Dédup contre base
        if offer_hash in existing_hashes:
            continue

        seen_in_batch.add(offer_hash)
        offer.id = offer_hash  # Assigner le hash comme ID
        unique_offers.append(offer)

    return unique_offers


def deduplicate_by_company_title(
    offers: List[JobOffer],
    similarity_threshold: float = 0.9
) -> List[JobOffer]:
    """Déduplication fuzzy par entreprise+titre (optionnel, plus coûteux)"""
    # Pour v1, on garde seulement le hash exact
    # Version fuzzy possible plus tard avec rapidfuzz
    return offers