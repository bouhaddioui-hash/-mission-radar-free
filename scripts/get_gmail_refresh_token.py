#!/usr/bin/env python3
# MissionRadar Free — Génération Gmail Refresh Token (One-shot LOCAL)
# Exécuter UNE SEULE FOIS en local pour obtenir refresh_token → mettre dans GitHub Secrets

"""
PRÉREQUIS:
1. Google Cloud Console → APIs & Services → Credentials
2. Créer OAuth 2.0 Client ID (Type: Application de bureau)
3. Télécharger credentials.json → placer à la racine du projet
4. Activer Gmail API dans le projet
5. Exécuter ce script → autoriser dans navigateur → copier refresh_token
"""

import json
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
CREDENTIALS_PATH = Path(__file__).parent.parent / "credentials.json"


def main():
    if not CREDENTIALS_PATH.exists():
        print(f"❌ Fichier credentials.json non trouvé: {CREDENTIALS_PATH}")
        print("   Téléchargez-le depuis Google Cloud Console > Credentials")
        return

    print("🔐 Lancement flux OAuth Gmail...")
    print("   Une fenêtre navigateur va s'ouvrir pour autorisation")

    flow = InstalledAppFlow.from_client_secrets_file(
        str(CREDENTIALS_PATH),
        SCOPES
    )

    # run_local_server ouvre le navigateur automatiquement
    creds = flow.run_local_server(port=0, prompt='consent')

    print("\n" + "="*60)
    print("✅ AUTHENTIFICATION RÉUSSIE")
    print("="*60)
    print(f"\n📋 COPIER CES 3 VALEURS DANS GITHUB SECRETS:")
    print(f"\n  GMAIL_CLIENT_ID: {creds.client_id}")
    print(f"\n  GMAIL_CLIENT_SECRET: {creds.client_secret}")
    print(f"\n  GMAIL_REFRESH_TOKEN: {creds.refresh_token}")
    print("\n" + "="*60)
    print("⚠️ NE JAMAIS COMMITER credentials.json ni ces secrets!")
    print("="*60)


if __name__ == "__main__":
    main()