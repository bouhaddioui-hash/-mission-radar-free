#!/usr/bin/env python3
# MissionRadar Free — Calcul Embedding CV (One-shot au setup)
# Charge data/cv.txt → embedding nomic-embed-text → sauvegarde data/cv_embedding.npy

import sys
from pathlib import Path

# Ajouter src au path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Import direct depuis les modules source (pas via package installé)
from enrich.embed import embed_cv, save_cv_embedding


def main():
    cv_path = Path(__file__).parent.parent / "data" / "cv.txt"

    if not cv_path.exists():
        print(f"❌ Fichier CV non trouvé: {cv_path}")
        print("   Créez data/cv.txt avec votre CV complet en texte brut")
        sys.exit(1)

    cv_text = cv_path.read_text(encoding="utf-8").strip()

    if not cv_text:
        print("❌ CV vide")
        sys.exit(1)

    if len(cv_text) < 100:
        print("⚠️ CV très court, vérifiez le contenu")

    print(f"📄 CV chargé: {len(cv_text)} caractères")
    print("🧮 Génération embedding (nomic-embed-text)...")

    try:
        embedding = embed_cv(cv_text)
        print(f"✅ Embedding généré: shape={embedding.shape}, dtype={embedding.dtype}")

        save_cv_embedding(embedding)
        print("💾 Sauvegardé dans data/cv_embedding.npy")

    except Exception as e:
        print(f"❌ Erreur: {e}")
        print("   Assurez-vous qu'Ollama tourne avec 'nomic-embed-text' pullé")
        print("   ollama pull nomic-embed-text")
        sys.exit(1)


if __name__ == "__main__":
    main()