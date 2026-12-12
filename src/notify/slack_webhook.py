# MissionRadar Free  --  Slack Webhook (Optionnel)
# Notifications Slack pour scores eleves

import os
import json
import httpx
from typing import Dict, Any, Optional


def get_slack_webhook_url() -> Optional[str]:
    return os.getenv("SLACK_WEBHOOK_URL")


def send_slack_alert(offer: Dict[str, Any], match: Dict[str, Any]) -> bool:
    """Envoie alerte Slack pour offre score ≥ seuil"""

    webhook_url = get_slack_webhook_url()
    if not webhook_url:
        return False

    verdict = match.get("match_verdict", "EXCLU")
    score = match.get("match_score", 0)

    # Couleurs Slack
    color_map = {
        "TRES_FORT": "#10b981",  # green
        "FORT": "#22c55e",
        "MOYEN": "#f59e0b",      # amber
        "FAIBLE": "#ef4444",     # red
        "EXCLU": "#6b7280"       # gray
    }

    color = color_map.get(verdict, "#6b7280")

    # Construire message
    fields = [
        {"title": "Entreprise", "value": offer.get("company", "Non communique"), "short": True},
        {"title": "Lieu", "value": offer.get("location_raw", "Non precise"), "short": True},
        {"title": "TJM", "value": f"{offer.get('tjm_min', '?')}-{offer.get('tjm_max', '?')}€" if offer.get("tjm_min") else "Non communique", "short": True},
        {"title": "Contrat", "value": offer.get("contract_type", "Inconnu").title(), "short": True},
        {"title": "Remote", "value": offer.get("remote_policy", "Inconnu").replace("_", " ").title(), "short": True},
        {"title": "Duree", "value": offer.get("duration", "Non precisee"), "short": True},
    ]

    strengths = match.get("match_strengths", [])[:5]
    if strengths:
        fields.append({"title": "[OK] Competences", "value": ", ".join(strengths), "short": False})

    gaps = match.get("match_gaps", [])[:3]
    if gaps:
        fields.append({"title": "[WARN] Manquantes", "value": ", ".join(gaps), "short": False})

    payload = {
        "attachments": [{
            "color": color,
            "title": f"{offer.get('title', 'Sans titre')}",
            "title_link": offer.get("url", ""),
            "text": f"*Score: {score}%*  --  {verdict}\n{match.get('match_reasoning', '')[:200]}",
            "fields": fields,
            "footer": "MissionRadar Free",
            "ts": int(__import__('time').time())
        }]
    }

    try:
        with httpx.Client(timeout=10) as client:
            resp = client.post(webhook_url, json=payload)
            resp.raise_for_status()
        print(f"📱 Slack alert sent: {offer.get('title', '')[:50]}")
        return True
    except Exception as e:
        print(f"[ERROR] Slack webhook failed: {e}")
        return False