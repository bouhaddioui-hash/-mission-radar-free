# MissionRadar Free  --  Healthcheck Sources
# Verifie accessibilite de chaque source -> Ping Healthchecks.io

import os
import httpx
import feedparser
from typing import Dict, Any, List
from datetime import datetime, timezone

from config import get_enabled_sources


HEALTHCHECKS_URL = "https://hc-ping.com"


def check_rss_feed(url: str, timeout: int = 10) -> Dict[str, Any]:
    """Verifie un flux RSS"""
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url, headers={"User-Agent": "MissionRadarHealthcheck/1.0"})
            if resp.status_code == 200:
                feed = feedparser.parse(resp.content)
                return {
                    "status": "ok",
                    "http_code": 200,
                    "entries": len(feed.entries),
                    "title": feed.feed.get("title", "")[:100]
                }
            else:
                return {"status": "error", "http_code": resp.status_code}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def check_api_endpoint(url: str, params: Dict = None, timeout: int = 10) -> Dict[str, Any]:
    """Verifie un endpoint API"""
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(url, params=params)
            if resp.status_code == 200:
                try:
                    data = resp.json()
                    count = len(data.get("data", data.get("results", [])))
                except Exception:
                    count = 0
                return {"status": "ok", "http_code": 200, "items": count}
            else:
                return {"status": "error", "http_code": resp.status_code}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def check_gmail_api() -> Dict[str, Any]:
    """Verifie Gmail API (label Veille Missions)"""
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials(
            token=None,
            refresh_token=os.getenv("GMAIL_REFRESH_TOKEN"),
            client_id=os.getenv("GMAIL_CLIENT_ID"),
            client_secret=os.getenv("GMAIL_CLIENT_SECRET"),
            token_uri="https://oauth2.googleapis.com/token",
            scopes=['https://www.googleapis.com/auth/gmail.readonly']
        )

        service = build('gmail', 'v1', credentials=creds, cache_discovery=False)
        labels = service.users().labels().list(userId='me').execute()

        label_found = any(l['name'] == 'Veille Missions' for l in labels.get('labels', []))

        return {
            "status": "ok" if label_found else "warning",
            "label_found": label_found,
            "total_labels": len(labels.get('labels', []))
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def check_rsshub(url: str) -> Dict[str, Any]:
    """Verifie instance RSSHub"""
    if not url or "${RSSHUB_URL}" in url:
        return {"status": "skipped", "reason": "RSSHUB_URL non configure"}
    return check_rss_feed(url)


def run_healthchecks() -> Dict[str, Any]:
    """Lance tous les healthchecks"""
    sources = get_enabled_sources()

    results = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": {},
        "summary": {"ok": 0, "warning": 0, "error": 0, "skipped": 0}
    }

    for source in sources:
        name = source.name
        params = source.params or {}

        try:
            if source.type == "rss":
                urls = params.get("urls", [])
                if urls:
                    # Tester premier URL seulement
                    result = check_rss_feed(urls[0])
                else:
                    result = {"status": "skipped", "reason": "Pas d'URLs"}

            elif source.type == "api":
                if name == "indeed":
                    result = check_api_endpoint("https://api.indeed.net/ads/apisearch", {"publisher": params.get("publisher_id"), "q": "test", "limit": 1})
                elif name == "techmeup":
                    result = check_api_endpoint("https://api.techmeup.io/v1/jobs", {"limit": 1})
                elif name == "collective":
                    result = check_api_endpoint("https://api.collective.work/v1/jobs", {"limit": 1})
                elif name == "kicklox":
                    result = check_api_endpoint("https://api.kicklox.com/api/v1/missions", {"limit": 1})
                else:
                    result = {"status": "skipped", "reason": "API non testee"}

            elif source.type == "gmail":
                result = check_gmail_api()

            elif source.type == "rsshub":
                result = check_rsshub(params.get("url", ""))

            else:
                result = {"status": "skipped", "reason": "Type inconnu"}

        except Exception as e:
            result = {"status": "error", "error": str(e)}

        results["checks"][name] = result

        # Compter
        status = result.get("status", "error")
        if status in results["summary"]:
            results["summary"][status] += 1
        else:
            results["summary"]["error"] += 1

    return results


def ping_healthchecks_io(results: Dict[str, Any]) -> bool:
    """Envoie ping vers Healthchecks.io"""
    key = os.getenv("HEALTHCHECKS_IO_KEY")
    if not key:
        print("[WARN] HEALTHCHECKS_IO_KEY non configure")
        return False

    # Determiner statut global
    summary = results["summary"]
    if summary["error"] > 0:
        status = "fail"
    elif summary["warning"] > 0:
        status = "degraded"
    else:
        status = "ok"

    url = f"{HEALTHCHECKS_URL}/{key}/mission-radar"

    try:
        with httpx.Client(timeout=10) as client:
            resp = client.post(url, json={"status": status, "data": results})
            return resp.status_code == 200
    except Exception as e:
        print(f"[ERROR] Healthchecks.io ping failed: {e}")
        return False


def main():
    print("ðŸ¥ MissionRadar Free  --  Healthcheck")
    print(f"[TIME] {datetime.now(timezone.utc).isoformat()}")

    results = run_healthchecks()

    print(f"\n[STATS] Resultats:")
    for name, check in results["checks"].items():
        status = check.get("status", "unknown")
        icon = {"ok": "[OK]", "warning": "[WARN]", "error": "[ERROR]", "skipped": "[SKIP]"}.get(status, "[UNKNOWN]")
        print(f"  {icon} {name}: {status}")
        if status == "error":
            print(f"      -> {check.get('error', check.get('http_code', 'Unknown'))}")

    print(f"\n[CHART] Resume: {results['summary']}")

    # Ping Healthchecks.io
    if ping_healthchecks_io(results):
        print("ðŸ“¡ Healthchecks.io ping envoye")
    else:
        print("[WARN] Healthchecks.io ping echoue (cle manquante ou erreur)")

    # Exit code pour GitHub Actions : toujours 0 (informatif seulement)\r?\n    # Les erreurs de sources sont loggees mais ne font pas echouer le workflow\r?\n    if results["summary"]["error"] > 0:\r?\n        print("[WARN] Certaines sources en erreur - workflow continue quand meme")\r?\n    exit(0)


if __name__ == "__main__":
    main()
