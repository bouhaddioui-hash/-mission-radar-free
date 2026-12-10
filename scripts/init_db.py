#!/usr/bin/env python3
# MissionRadar Free — Initialisation Base de Données
# Crée schema SQLite + table vectorielle sqlite-vec

import sqlite3
import sqlite_vec
import numpy as np
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "missions.db"
DB_PATH.parent.mkdir(exist_ok=True)


def main():
    print(f"🗄️ Initialisation base: {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    conn.enable_load_extension(True)

    try:
        sqlite_vec.load(conn)
        print("✅ Extension sqlite-vec chargée")
    except Exception as e:
        print(f"⚠️ sqlite-vec non disponible: {e}")
        print("   (Normal sur GitHub Actions Ubuntu, l'extension est préinstallée)")
    finally:
        conn.enable_load_extension(False)

    conn.executescript("""
    -- Table principale offres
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
        skills TEXT,
        seniority TEXT,
        remote_ok INTEGER DEFAULT 0,
        is_formation_jury INTEGER DEFAULT 0,
        formation_type TEXT,
        formation_organisme TEXT,
        formation_subjects TEXT,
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
        match_gaps TEXT,
        match_strengths TEXT,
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

    -- Metadata
    CREATE TABLE IF NOT EXISTS meta (
        key TEXT PRIMARY KEY,
        value TEXT
    );
    """)

    from datetime import datetime, timezone
    conn.execute(
        "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
        ("schema_version", "1")
    )
    conn.execute(
        "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
        ("initialized_at", datetime.now(timezone.utc).isoformat())
    )

    conn.commit()
    conn.close()

    print(f"✅ Base initialisée avec succès")


if __name__ == "__main__":
    main()