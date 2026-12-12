# MissionRadar Free  --  Client Resend (Email API Gratuit 3000/mois)

import os
import resend
from typing import Dict, Any, List, Optional

from config import get_profile


def get_resend_client():
    """Configure et retourne le client Resend"""
    api_key = os.getenv("RESEND_API_KEY")
    if not api_key:
        raise ValueError("RESEND_API_KEY requis (gratuit sur resend.com)")

    resend.api_key = api_key
    return resend


def send_email(
    to: str,
    subject: str,
    html: str,
    from_email: str = None
) -> Dict[str, Any]:
    """Envoie un email via Resend"""

    profile = get_profile()
    notifications = profile.get("notifications", {})
    email_cfg = notifications.get("email", {})

    from_email = from_email or email_cfg.get("sender", "MissionRadar <onboarding@resend.dev>")

    try:
        params = {
            "from": from_email,
            "to": [to],
            "subject": subject,
            "html": html
        }

        response = resend.Emails.send(params)
        return {"success": True, "id": response.get("id")}

    except Exception as e:
        return {"success": False, "error": str(e)}


def send_immediate_alert(offer: Dict[str, Any], match: Dict[str, Any]) -> bool:
    """Envoie alerte immediate pour une offre (score ≥ seuil)"""

    profile = get_profile()
    email_cfg = profile.get("notifications", {}).get("email", {})
    recipient = email_cfg.get("recipient")

    if not recipient:
        print("[WARN] Email destinataire non configure")
        return False

    from notify.email_templates import render_single_alert

    subject = f"[TARGET] [{match.get('match_verdict', '')} {match.get('match_score', 0)}%] {offer.get('title', 'Nouvelle mission')}"
    html = render_single_alert(offer, match)

    result = send_email(recipient, subject, html)

    if result["success"]:
        print(f"[EMAIL] Alerte envoyee: {offer.get('title', '')[:50]}... (ID: {result['id']})")
        return True
    else:
        print(f"[ERROR] Echec envoi alerte: {result['error']}")
        return False


def send_daily_digest(offers: List[Dict[str, Any]]) -> bool:
    """Envoie digest quotidien"""

    profile = get_profile()
    email_cfg = profile.get("notifications", {}).get("email", {})
    recipient = email_cfg.get("recipient")

    if not recipient:
        print("[WARN] Email destinataire non configure")
        return False

    from notify.email_templates import render_daily_digest
    from datetime import datetime

    date_str = datetime.now().strftime("%d/%m/%Y")
    subject = f"[STATS] MissionRadar Digest - {date_str} ({len([o for o in offers if o.get('match_score', 0) >= 55])} missions)"
    html = render_daily_digest(offers, date_str)

    result = send_email(recipient, subject, html)

    if result["success"]:
        print(f"[EMAIL] Digest envoye (ID: {result['id']})")
        return True
    else:
        print(f"[ERROR] Echec envoi digest: {result['error']}")
        return False