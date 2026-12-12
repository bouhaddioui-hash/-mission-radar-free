# MissionRadar Free  --  Embeddings via Ollama (nomic-embed-text)

import numpy as np
from typing import List, Dict, Any, Optional
from enrich.ollama_client import get_ollama_client
from config import get_ollama_config


def embed_text(text: str, model: str = None) -> np.ndarray:
    """Genere embedding 768-dim pour un texte unique"""
    client = get_ollama_client()
    config = get_ollama_config()

    model = model or config.pull_order[0]  # nomic-embed-text

    # Tronquer si trop long (nomic-embed-text max ~8192 tokens)
    text = text[:8000]

    try:
        embedding = client.embed(model, text)
        return np.array(embedding, dtype=np.float32)
    except Exception as e:
        print(f"[WARN] Embedding failed: {e}")
        # Retourner vecteur nul en cas d'echec
        return np.zeros(768, dtype=np.float32)


def embed_offers_batch(offers: List[Dict[str, Any]], model: str = None) -> Dict[str, np.ndarray]:
    """Genere embeddings pour une liste d'offres"""
    client = get_ollama_client()
    config = get_ollama_config()

    model = model or config.pull_order[0]

    embeddings = {}
    for offer in offers:
        offer_id = offer.get("id")
        if not offer_id:
            continue

        # Construire texte riche pour embedding
        parts = [
            offer.get("title", ""),
            " ".join(offer.get("skills", [])),
            offer.get("description_clean", offer.get("description", ""))[:1000],
            offer.get("company", ""),
            offer.get("location_raw", "")
        ]
        text = " | ".join([p for p in parts if p])

        try:
            emb = client.embed(model, text)
            embeddings[offer_id] = np.array(emb, dtype=np.float32)
        except Exception as e:
            print(f"[WARN] Embedding failed for {offer_id}: {e}")
            embeddings[offer_id] = np.zeros(768, dtype=np.float32)

    return embeddings


def embed_cv(cv_text: str, model: str = None) -> np.ndarray:
    """Genere embedding CV (une seule fois au setup)"""
    return embed_text(cv_text[:8000], model)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity entre deux vecteurs"""
    if a is None or b is None:
        return 0.0

    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return float(np.dot(a, b) / (norm_a * norm_b))


def save_cv_embedding(embedding: np.ndarray, path: str = "data/cv_embedding.npy") -> None:
    """Sauvegarde embedding CV"""
    np.save(path, embedding.astype(np.float32))
    print(f"[SAVE] CV embedding saved: {path}")


def load_cv_embedding(path: str = "data/cv_embedding.npy") -> Optional[np.ndarray]:
    """Charge embedding CV"""
    try:
        return np.load(path).astype(np.float32)
    except Exception:
        return None