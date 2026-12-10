# MissionRadar Free — Similarité Sémantique (Cosine Similarity)
# Embeddings CV vs Offre via nomic-embed-text (768 dim)

import numpy as np
from typing import Dict, Any, Optional
from src.enrich.embed import cosine_similarity as embed_cosine_sim, load_cv_embedding
from src.ingest.store import get_embedding


def compute_semantic_score(
    offer: Dict[str, Any],
    cv_embedding: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Calcule similarité cosinus entre CV et offre"""

    # Charger embedding CV si pas fourni
    if cv_embedding is None:
        cv_embedding = load_cv_embedding()
        if cv_embedding is None:
            return {
                "semantic_score": 0.0,
                "cv_embedding_available": False,
                "offer_embedding_available": False,
                "reason": "CV embedding non trouvé"
            }

    # Récupérer embedding offre
    offer_id = offer.get("id")
    if not offer_id:
        return {
            "semantic_score": 0.0,
            "cv_embedding_available": True,
            "offer_embedding_available": False,
            "reason": "Offer ID manquant"
        }

    offer_embedding = get_embedding(offer_id)
    if offer_embedding is None:
        return {
            "semantic_score": 0.0,
            "cv_embedding_available": True,
            "offer_embedding_available": False,
            "reason": "Offer embedding non trouvé"
        }

    # Calculer similarité
    score = embed_cosine_sim(cv_embedding, offer_embedding)

    return {
        "semantic_score": round(score * 100, 1),  # 0-100
        "cv_embedding_available": True,
        "offer_embedding_available": True,
        "raw_similarity": score
    }


def batch_semantic_scores(
    offers: List[Dict[str, Any]],
    cv_embedding: np.ndarray
) -> Dict[str, Dict[str, Any]]:
    """Calcule scores sémantiques pour une batch d'offres"""
    results = {}
    for offer in offers:
        offer_id = offer.get("id")
        if offer_id:
            results[offer_id] = compute_semantic_score(offer, cv_embedding)
    return results