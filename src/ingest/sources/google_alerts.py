# MissionRadar Free  --  Source Google Alerts via Gmail API
# Recupere les alertes Google envoyees par email (label Gmail "Veille Missions")
# Couvre TOUT ce que Google indexe : LinkedIn, WTTJ, entreprises, sites niche, etc.

import os
import base64
import json
import hashlib
import re
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from email.mime.text import MIMEText

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from src.config import get_profile
from src.ingest.normalize import (
    JobOffer, FREELANCE_KEYWORDS, EXCLUDED_CONTRACT_KEYWORDS,
    detect_contract_type, detect_remote_policy, detect_formation_jury,
    detect_vigilances, clean_html
)


SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
LABEL_NAME = "Veille Missions"  # Doit correspondre au label Gmail cree


def get_gmail_service():
    """Cree le service Gmail API avec refresh token"""
    refresh_token = os.getenv("GMAIL_REFRESH_TOKEN")
    client_id = os.getenv("GMAIL_CLIENT_ID")
    client_secret = os.getenv("GMAIL_CLIENT_SECRET")

    if not all([refresh_token, client_id, client_secret]):
        raise ValueError("Gmail credentials missing: GMAIL_REFRESH_TOKEN, GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET")

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        client_id=client_id,
        client_secret=client_secret,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES
    )

    return build('gmail', 'v1', credentials=creds, cache_discovery=False)


def get_label_id(service, label_name: str) -> Optional[str]:
    """Trouve l'ID du label Gmail"""
    try:
        labels = service.users().labels().list(userId='me').execute()
        for label in labels.get('labels', []):
            if label['name'].lower() == label_name.lower():
                return label['id']
    except HttpError as e:
        print(f"[ERROR] Gmail labels error: {e}")
    return None


def fetch_google_alerts(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Point d'entree principal - recupere les alertes Google depuis Gmail"""

    label = params.get("label", LABEL_NAME)
    since_hours = params.get("since_hours", 24)
    max_messages = params.get("max_messages", 500)

    try:
        service = get_gmail_service()
    except Exception as e:
        print(f"[ERROR] Gmail auth failed: {e}")
        return []

    label_id = get_label_id(service, label)
    if not label_id:
        print(f"[WARN] Label '{label}' non trouve dans Gmail")
        return []

    # Query: messages du label, des dernieres X heures, de Google Alerts
    query = f'label:{label_id} newer_than:{since_hours}h from:googlealerts-noreply@google.com'

    all_offers = []
    page_token = None
    fetched = 0

    while fetched < max_messages:
        try:
            resp = service.users().messages().list(
                userId='me',
                q=query,
                maxResults=min(100, max_messages - fetched),
                pageToken=page_token
            ).execute()
        except HttpError as e:
            print(f"[ERROR] Gmail list error: {e}")
            break

        messages = resp.get('messages', [])
        if not messages:
            break

        for msg in messages:
            if fetched >= max_messages:
                break

            try:
                full_msg = service.users().messages().get(
                    userId='me', id=msg['id'], format='full'
                ).execute()

                offers = parse_alert_email(full_msg)
                all_offers.extend(offers)
                fetched += 1

            except Exception as e:
                print(f"[WARN] Erreur parsing message {msg['id']}: {e}")
                continue

        page_token = resp.get('nextPageToken')
        if not page_token:
            break

    print(f"[EMAIL] Google Alerts: {len(all_offers)} offres extraites depuis {fetched} emails")
    return all_offers


def parse_alert_email(msg: Dict) -> List[Dict[str, Any]]:
    """Parse un email Google Alerts et extrait les liens/offres"""

    payload = msg.get('payload', {})
    headers = {h['name'].lower(): h['value'] for h in payload.get('headers', [])}

    subject = headers.get('subject', '')
    date_header = headers.get('date', '')

    # Body HTML
    html = extract_html_body(payload)
    if not html:
        return []

    # Google Alerts structure: chaque resultat dans un conteneur avec lien + snippet
    offers = extract_google_alert_links(html, subject, date_header, msg['id'])

    return offers


def extract_html_body(payload: Dict) -> str:
    """Extrait le HTML depuis payload Gmail (multipart ou simple)"""
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/html':
                data = part['body'].get('data', '')
                if data:
                    return base64.urlsafe_b64decode(data).decode('utf-8')
            elif part['mimeType'] == 'multipart/alternative':
                # Recursif
                nested = extract_html_body(part)
                if nested:
                    return nested
    elif payload['mimeType'] == 'text/html':
        data = payload['body'].get('data', '')
        if data:
            return base64.urlsafe_b64decode(data).decode('utf-8')
    return ""


def extract_google_alert_links(html: str, subject: str, date_header: str, msg_id: str) -> List[Dict[str, Any]]:
    """Extrait les liens des resultats Google Alerts depuis le HTML"""

    offers = []

    # Google Alerts HTML structure: chaque resultat a un lien avec classe specifique
    # Pattern: <a href="https://www.google.com/url?q=REAL_URL&amp;sa=...">TITLE</a>
    # Suivi d'un snippet dans un div/span adjacent

    # Regex pour liens Google redirect
    link_pattern = re.compile(
        r'<a[^>]+href=["\'](https://www\.google\.com/url\?q=[^"\'>]+)["\'][^>]*>([^<]+)</a>',
        re.IGNORECASE
    )

    for match in link_pattern.finditer(html):
        redirect_url = match.group(1)
        title = match.group(2).strip()

        # Decoder l'URL reelle depuis le redirect Google
        real_url = decode_google_redirect(redirect_url)
        if not real_url:
            continue

        # Filtrer domaines parasites
        if is_noise_domain(real_url):
            continue

        # Extraire snippet environnant (500 chars avant/apres le lien)
        start = max(0, match.start() - 500)
        end = min(len(html), match.end() + 500)
        context = html[start:end]
        snippet = clean_html(context)[:300]

        offers.append({
            "title": title,
            "url": real_url,
            "snippet": snippet,
            "source_domain": extract_domain(real_url),
            "alert_subject": subject,
            "alert_date": date_header,
            "alert_msg_id": msg_id
        })

    return offers


def decode_google_redirect(redirect_url: str) -> Optional[str]:
    """Decode l'URL reelle depuis un redirect Google Alerts"""
    # Format: https://www.google.com/url?q=REAL_URL_ENCODED&amp;sa=...&amp;ust=...
    match = re.search(r'[?&]q=([^&]+)', redirect_url)
    if not match:
        return None

    encoded = match.group(1)
    # Remplacer &amp; par &
    encoded = encoded.replace('&amp;', '&')

    try:
        from urllib.parse import unquote
        return unquote(encoded)
    except Exception:
        return None


def is_noise_domain(url: str) -> bool:
    """Filtre les domaines non pertinents (Google News, YouTube, Maps, etc.)"""
    noise_domains = [
        'youtube.com', 'youtu.be',
        'google.com/search', 'google.com/maps', 'maps.google',
        'play.google.com', 'news.google.com',
        'books.google.com', 'scholar.google.com',
        'translate.google.com', 'drive.google.com',
        'docs.google.com', 'sheets.google.com',
        'forms.gle', 'meet.google.com',
        'calendar.google.com', 'photos.google.com',
        'keep.google.com', 'sites.google.com',
        'classroom.google.com', 'earth.google.com',
        'flights.google.com', 'hotels.google.com',
        'shopping.google.com', 'finance.google.com'
    ]

    url_lower = url.lower()
    for domain in noise_domains:
        if domain in url_lower:
            return True
    return False


def extract_domain(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url).netloc.replace('www.', '')


def alerts_to_raw_offers(alerts: List[Dict]) -> List[Dict[str, Any]]:
    """Convertit alertes Google -> format brut pour normalisation"""

    raw_offers = []
    profile = get_profile()

    # Mots-cles cibles depuis profil
    target_keywords = profile.get("cv", {}).get("skills", [])
    target_keywords_lower = [k.lower() for k in target_keywords]

    for alert in alerts:
        # Verifier pertinence avant conversion
        text = f"{alert.get('title', '')} {alert.get('snippet', '')}".lower()

        # Exclusions
        if any(kw in text for kw in EXCLUDED_CONTRACT_KEYWORDS):
            if not any(fw in text for fw in FREELANCE_KEYWORDS):
                continue

        # Au moins un mot-cle cible
        if not any(kw in text for kw in target_keywords_lower):
            continue

        # Hash unique
        offer_id = hashlib.sha256(f"google_alerts|{alert['url']}".encode()).hexdigest()[:16]

        # Detecter source reelle depuis domaine
        source_map = {
            'linkedin.com': 'linkedin',
            'welcometothejungle.com': 'welcometothejungle',
            'malt.com': 'malt',
            'comet.co': 'comet',
            'collective.work': 'collective',
            'kicklox.com': 'kicklox',
            'freelance.com': 'freelance_com',
            'free-work.com': 'free_work',
            'apec.fr': 'apec',
            'lesjeudis.com': 'lesjeudis',
            'techmeup.io': 'techmeup',
            'welovedevs.com': 'welovedevs',
            'codeur.com': 'codeur',
            'hopwork.com': 'hopwork',
            'octopus.com': 'octopus',
            '404works.com': '404works',
            'regionsjob.com': 'regionsjob',
            'cadremploi.fr': 'cadremploi',
            'monster.fr': 'monster',
            'stepstone.fr': 'stepstone',
            'jobteaser.com': 'jobteaser',
            'indeed.fr': 'indeed',
            'indeed.com': 'indeed',
            'glassdoor.fr': 'glassdoor',
            'glassdoor.com': 'glassdoor',
            'freelance-info.fr': 'freelance_info',
            'dawan.fr': 'formation_dawan',
            'ouicoding.fr': 'formation_ouicoding',
            'afpa.fr': 'formation_afpa',
            'cci.fr': 'formation_cci',
            'greta.fr': 'formation_greta',
            'certifopac.fr': 'formation_certifopac',
            'francecompetences.fr': 'formation_francecompetences',
        }

        source = source_map.get(alert['source_domain'], 'google_alerts')

        raw_offers.append({
            "id": offer_id,
            "url": alert['url'],
            "title": alert['title'],
            "company": "",  # A enrichir plus tard
            "company_url": "",
            "description": alert['snippet'],
            "contract_type": "unknown",  # Detecte en normalisation
            "location_raw": "",
            "remote_policy": "unknown",
            "publication_date": alert.get('alert_date', ''),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "raw_payload": alert
        })

    return raw_offers


def fetch(params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Point d'entree pour le runner d'ingestion"""
    alerts = fetch_google_alerts(params)
    return alerts_to_raw_offers(alerts)


if __name__ == "__main__":
    # Test local (necessite credentials dans env)
    import os
    if all(k in os.environ for k in ["GMAIL_REFRESH_TOKEN", "GMAIL_CLIENT_ID", "GMAIL_CLIENT_SECRET"]):
        offers = fetch({"since_hours": 24, "max_messages": 10})
        print(f"Found {len(offers)} relevant offers")
        for o in offers[:3]:
            print(f"  - {o['title']} ({o['url'][:80]}...)")
    else:
        print("[WARN] Credentials Gmail non configures pour test local")