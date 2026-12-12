# MissionRadar Free  --  Stockage SQLite + sqlite-vec
# CRUD offres, embeddings, index vectoriel

import sqlite3
import sqlite_vec
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone

from ingest.normalize import JobOffer

DB_PATH = Path(__file__).parent.parent.parent / "data" / "missions.db"
DB_PATH.parent.mkdir(exist_ok=True)

SCHEMA_VERSION = 1


def get_connection() -> sqlite3.Connection:
    """Connexion SQLite avec extension vec chargee"""
    conn = sqlite3.connect(DB_PATH)
    conn.enable_load_extension(True)
    try:
        sqlite_vec.load(conn)
    except Exception:
        pass  # Extension pas dispo (ex: local sans vec)
    conn.enable_load_extension(False)
    conn.row_factory = sqlite3.Row
    return conn


def init_database() -> None:
    """Initialise la base avec schema complet + table vectorielle"""
    conn = get_connection()
    try:
        # Table principale offres
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS offers (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            source_id TEXT,
            url TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            company TEXT,
            company_url TEXT,
            description TEXT,
            description_clean TEXT,
            contract_type TEXT,
            location_raw TEXT,
            city TEXT,
            department TEXT,
            region TEXT,
            remote_policy TEXT,
            max_commute_min INTEGER,
            publication_date TEXT,
            fetched_at TEXT NOT NULL,
            tjm_min INTEGER,
            tjm_max INTEGER,
            tjm_currency TEXT DEFAULT 'EUR',
            tjm_raw TEXT,
            duration TEXT,
            start_date TEXT,
            skills TEXT,                    -- JSON array
            seniority TEXT,
            remote_ok INTEGER DEFAULT 0,
            is_formation_jury INTEGER DEFAULT 0,
            formation_type TEXT,
            formation_organisme TEXT,
            formation_subjects TEXT,        -- JSON array
            formation_format TEXT,
            formation_duration_days INTEGER,
            formation_tjm_per_candidate INTEGER,
            raw_payload TEXT,

            -- Matching results
            match_score INTEGER,
            match_verdict TEXT,
            match_skills_score REAL,
            match_semantic_score REAL,
            match_llm_score REAL,
            match_gaps TEXT,                -- JSON array
            match_strengths TEXT,           -- JSON array
            match_tjm_fit TEXT,
            match_location_fit TEXT,
            match_contract_fit TEXT,
            match_reasoning TEXT,
            match_recommendation TEXT,
            matched_at TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_offers_source ON offers(source);
        CREATE INDEX IF NOT EXISTS idx_offers_fetched ON offers(fetched_at);
        CREATE INDEX IF NOT EXISTS idx_offers_pub ON offers(publication_date);
        CREATE INDEX IF NOT EXISTS idx_offers_match ON offers(match_score);
        CREATE INDEX IF NOT EXISTS idx_offers_contract ON offers(contract_type);
        CREATE INDEX IF NOT EXISTS idx_offers_remote ON offers(remote_policy);
        CREATE INDEX IF NOT EXISTS idx_offers_city ON offers(city);
        CREATE INDEX IF NOT EXISTS idx_offers_fj ON offers(is_formation_jury);

        -- Table vectorielle embeddings (sqlite-vec)
        CREATE VIRTUAL TABLE IF NOT EXISTS offer_embeddings USING vec0(
            offer_id TEXT PRIMARY KEY,
            embedding FLOAT[768]
        );

        -- Table metadata (version, stats)
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """)

        # Version schema
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
            ("schema_version", str(SCHEMA_VERSION))
        )
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
            ("initialized_at", datetime.now(timezone.utc).isoformat())
        )

        conn.commit()
        print(f"[OK] Database initialized at {DB_PATH}")

    finally:
        conn.close()


def store_offers(offers: List[JobOffer]) -> int:
    """Insere ou met a jour une liste d'offres"""
    if not offers:
        return 0

    conn = get_connection()
    inserted = 0

    try:
        for offer in offers:
            d = offer.to_dict()

            # UPSERT (INSERT OR REPLACE)
            columns = list(d.keys())
            placeholders = ', '.join(['?'] * len(columns))
            updates = ', '.join([f"{c}=excluded.{c}" for c in columns if c != 'id'])

            sql = f"""
            INSERT INTO offers ({', '.join(columns)})
            VALUES ({placeholders})
            ON CONFLICT(id) DO UPDATE SET {updates}
            """

            conn.execute(sql, list(d.values()))
            inserted += 1

        conn.commit()
        print(f"[SAVE] Stored {inserted} offers")
        return inserted

    finally:
        conn.close()


def store_embeddings(embeddings: Dict[str, np.ndarray]) -> int:
    """Stocke les embeddings dans la table vectorielle"""
    if not embeddings:
        return 0

    conn = get_connection()
    stored = 0

    try:
        for offer_id, emb in embeddings.items():
            if emb is None:
                continue
            # S'assurer que c'est float32
            emb = np.asarray(emb, dtype=np.float32)
            if emb.shape != (768,):
                print(f"[WARN] Embedding shape mismatch for {offer_id}: {emb.shape}")
                continue

            # Convertir en bytes pour sqlite-vec
            emb_bytes = emb.tobytes()

            conn.execute(
                "INSERT OR REPLACE INTO offer_embeddings (offer_id, embedding) VALUES (?, ?)",
                (offer_id, emb_bytes)
            )
            stored += 1

        conn.commit()
        print(f"🧮 Stored {stored} embeddings")
        return stored

    finally:
        conn.close()


def get_offer(offer_id: str) -> Optional[JobOffer]:
    """Recupere une offre par ID"""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,))
        row = cursor.fetchone()
        if row:
            return JobOffer.from_dict(dict(row))
        return None
    finally:
        conn.close()


def get_offers_by_source(source: str, limit: int = 100) -> List[JobOffer]:
    """Recupere les offres d'une source"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM offers WHERE source = ? ORDER BY fetched_at DESC LIMIT ?",
            (source, limit)
        )
        return [JobOffer.from_dict(dict(row)) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_recent_offers(hours: int = 24, limit: int = 500) -> List[JobOffer]:
    """Recupere les offres recentes"""
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM offers WHERE fetched_at >= ? ORDER BY fetched_at DESC LIMIT ?",
            (cutoff, limit)
        )
        return [JobOffer.from_dict(dict(row)) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_unmatched_offers(limit: int = 500) -> List[JobOffer]:
    """Recupere les offres non encore matchees"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM offers WHERE match_score IS NULL ORDER BY fetched_at DESC LIMIT ?",
            (limit,)
        )
        return [JobOffer.from_dict(dict(row)) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_matched_offers(min_score: int = 0, limit: int = 500) -> List[JobOffer]:
    """Recupere les offres matchees avec score minimum"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM offers WHERE match_score >= ? ORDER BY match_score DESC, fetched_at DESC LIMIT ?",
            (min_score, limit)
        )
        return [JobOffer.from_dict(dict(row)) for row in cursor.fetchall()]
    finally:
        conn.close()


def update_match_results(offer_id: str, match_data: Dict[str, Any]) -> bool:
    """Met a jour les resultats de matching pour une offre"""
    conn = get_connection()
    try:
        columns = list(match_data.keys())
        placeholders = ', '.join(['?'] * len(columns))
        updates = ', '.join([f"{c}=?" for c in columns])

        sql = f"UPDATE offers SET {updates} WHERE id = ?"
        values = list(match_data.values()) + [offer_id]

        cursor = conn.execute(sql, values)
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def search_similar_offers(
    query_embedding: np.ndarray,
    limit: int = 10,
    min_score: float = 0.7
) -> List[Tuple[str, float]]:
    """Recherche vectorielle k-NN via sqlite-vec
    Retourne liste (offer_id, distance) - distance = 1 - cosine_similarity
    """
    conn = get_connection()
    try:
        emb_bytes = np.asarray(query_embedding, dtype=np.float32).tobytes()

        cursor = conn.execute(
            """
            SELECT offer_id, distance
            FROM offer_embeddings
            WHERE embedding MATCH ?
            AND distance < ?
            ORDER BY distance
            LIMIT ?
            """,
            (emb_bytes, 1.0 - min_score, limit)
        )

        return [(row['offer_id'], row['distance']) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_embedding(offer_id: str) -> Optional[np.ndarray]:
    """Recupere l'embedding d'une offre"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT embedding FROM offer_embeddings WHERE offer_id = ?",
            (offer_id,)
        )
        row = cursor.fetchone()
        if row and row['embedding']:
            return np.frombuffer(row['embedding'], dtype=np.float32)
        return None
    finally:
        conn.close()


def get_stats() -> Dict[str, Any]:
    """Statistiques globales"""
    conn = get_connection()
    try:
        stats = {}

        # Total offres
        cursor = conn.execute("SELECT COUNT(*) as c FROM offers")
        stats['total_offers'] = cursor.fetchone()['c']

        # Par source
        cursor = conn.execute("SELECT source, COUNT(*) as c FROM offers GROUP BY source")
        stats['by_source'] = {row['source']: row['c'] for row in cursor.fetchall()}

        # Par contrat
        cursor = conn.execute("SELECT contract_type, COUNT(*) as c FROM offers GROUP BY contract_type")
        stats['by_contract'] = {row['contract_type']: row['c'] for row in cursor.fetchall()}

        # Matches
        cursor = conn.execute("SELECT COUNT(*) as c FROM offers WHERE match_score IS NOT NULL")
        stats['matched'] = cursor.fetchone()['c']

        # Score distribution
        cursor = conn.execute("""
            SELECT
                CASE
                    WHEN match_score >= 85 THEN 'TRES_FORT'
                    WHEN match_score >= 70 THEN 'FORT'
                    WHEN match_score >= 55 THEN 'MOYEN'
                    WHEN match_score >= 40 THEN 'FAIBLE'
                    ELSE 'EXCLU'
                END as verdict,
                COUNT(*) as c
            FROM offers
            WHERE match_score IS NOT NULL
            GROUP BY verdict
        """)
        stats['verdict_distribution'] = {row['verdict']: row['c'] for row in cursor.fetchall()}

        # Dernieres 24h
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
        cursor = conn.execute("SELECT COUNT(*) as c FROM offers WHERE fetched_at >= ?", (cutoff,))
        stats['last_24h'] = cursor.fetchone()['c']

        return stats

    finally:
        conn.close()


def cleanup_old_offers(days: int = 90) -> int:
    """Nettoie les offres anciennes (garde les matchees)"""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    conn = get_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM offers WHERE fetched_at < ? AND match_score IS NULL",
            (cutoff,)
        )
        deleted = cursor.rowcount
        conn.commit()
        print(f"🗑️ Cleaned up {deleted} old unmatched offers")
        return deleted
    finally:
        conn.close()


# Import timedelta for cleanup
from datetime import timedelta