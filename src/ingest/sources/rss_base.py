# MissionRadar Free  --  Base RSS Parser
# Utilise par toutes les sources RSS

import httpx
import feedparser
import hashlib
import ssl
import certifi
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from urllib.parse import urlparse

from ingest.normalize import (
    JobOffer, FREELANCE_KEYWORDS, EXCLUDED_CONTRACT_KEYWORDS,
    detect_contract_type, detect_remote_policy, detect_formation_jury,
    detect_vigilances, clean_html
)

# SSL context with certifi CA bundle
import os
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()
os.environ["SSL_CERT_FILE"] = certifi.where()


def fetch_rss_feed(url: str, timeout: int = 30) -> feedparser.FeedParserDict:
    """Recupere et parse un flux RSS/Atom"""
    headers = {
        "User-Agent": "MissionRadarFree/1.0 (+https://github.com/your-repo/mission-radar-free)",
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"
    }

    # Disable SSL verification for problematic sites on Windows
    transport = httpx.HTTPTransport(verify=False)
    with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True, transport=transport) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return feedparser.parse(resp.content)


def parse_rss_entry(entry: feedparser.FeedParserDict, source_name: str, feed_url: str) -> Optional[Dict[str, Any]]:
    """Convertit une entree RSS en dict brut"""

    # Titre
    title = entry.get("title", "").strip()
    if not title:
        return None

    # URL (link ou guid)
    url = entry.get("link", entry.get("guid", "")).strip()
    if not url or not url.startswith("http"):
        return None

    # Description / Contenu
    description = ""
    for field in ["content", "summary", "description"]:
        if field in entry:
            if isinstance(entry[field], list) and entry[field]:
                description = entry[field][0].get("value", "")
            elif isinstance(entry[field], str):
                description = entry[field]
            if description:
                break

    # Date publication
    pub_date = ""
    for field in ["published", "updated", "created", "pubDate"]:
        if field in entry and entry[field]:
            pub_date = entry[field]
            break

    # Auteur/Entreprise (souvent dans author ou tags)
    company = ""
    author = entry.get("author", "")
    if author:
        company = author

    # Tags/Categories
    tags = []
    if "tags" in entry:
        tags = [t.get("term", "") for t in entry["tags"] if isinstance(t, dict)]
    elif "categories" in entry:
        tags = entry["categories"]

    # ID unique
    offer_id = entry.get("guid", entry.get("id", url))

    return {
        "id": str(offer_id),
        "url": url,
        "title": title,
        "company": company,
        "company_url": "",
        "description": description,
        "tags": tags,
        "publication_date": pub_date,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source_feed": feed_url,
        "raw_payload": dict(entry)
    }


def filter_rss_relevant(raw: Dict[str, Any], target_keywords: List[str]) -> bool:
    """Filtre une entree RSS par pertinence"""
    text = f"{raw.get('title', '')} {raw.get('description', '')}".lower()

    # Exclusions contrat
    for kw in EXCLUDED_CONTRACT_KEYWORDS:
        if kw in text:
            # Mais si freelance explicite aussi, on garde
            has_freelance = any(fw in text for fw in FREELANCE_KEYWORDS)
            if not has_freelance:
                return False

    # Au moins un mot-cle cible
    for kw in target_keywords:
        if kw.lower() in text:
            return True

    return False


def rss_to_normalized(raw: Dict[str, Any], source: str, target_keywords: List[str]) -> Optional[JobOffer]:
    """Convertit entree RSS filtree -> JobOffer normalisee"""

    if not filter_rss_relevant(raw, target_keywords):
        return None

    # Detections automatiques
    full_text = f"{raw.get('title', '')} {raw.get('description', '')}"

    contract_type = detect_contract_type(full_text)
    if contract_type == "excluded":
        return None

    remote_policy = detect_remote_policy(full_text)
    is_fj, fj_type, fj_org = detect_formation_jury(full_text)
    vigilances = detect_vigilances(full_text)

    # Nettoyage description
    clean_desc = clean_html(raw.get("description", ""))

    # Localisation depuis tags ou titre
    location_raw = ""
    tags = raw.get("tags", [])
    for tag in tags:
        tag_lower = tag.lower()
        if any(loc in tag_lower for loc in ["paris", "lyon", "marseille", "lille", "toulouse", "bordeaux", "nantes", "strasbourg", "montpellier", "remote", "teletravail", "france"]):
            location_raw = tag
            break

    if not location_raw:
        # Essayer de deviner depuis titre/description
        for loc in ["paris", "lyon", "marseille", "lille", "toulouse", "bordeaux", "nantes", "remote", "teletravail"]:
            if loc in full_text.lower():
                location_raw = loc.title()
                break

    # Hash ID
    offer_id = hashlib.sha256(f"{source}|{raw['url']}".encode()).hexdigest()[:16]

    offer = JobOffer(
        id=offer_id,
        source=source,
        source_id=raw.get("id", raw["url"]),
        url=raw["url"],
        title=raw["title"],
        company=raw.get("company", ""),
        company_url="",
        description=raw.get("description", ""),
        description_clean=clean_desc,
        contract_type=contract_type,
        location_raw=location_raw,
        city="",
        department="",
        region="",
        remote_policy=remote_policy,
        publication_date=raw.get("publication_date", ""),
        fetched_at=raw.get("fetched_at", datetime.now(timezone.utc).isoformat()),
        skills=[],
        seniority="",
        remote_ok=1 if remote_policy in ("full_remote", "hybrid") else 0,
        is_formation_jury=is_fj,
        formation_type=fj_type,
        formation_organisme=fj_org,
        raw_payload=json.dumps(raw.get("raw_payload", raw), ensure_ascii=False)
    )

    return offer


import json


def fetch_rss_source(urls: List[str], source_name: str, target_keywords: List[str], max_per_feed: int = 50) -> List[JobOffer]:
    """Point d'entree principal pour une source RSS multi-flux"""
    all_offers = []

    for url in urls:
        try:
            print(f"  [FETCH] Fetching {source_name}: {url}")
            feed = fetch_rss_feed(url)

            if feed.bozo and feed.bozo_exception:
                print(f"  [WARN] Parse warning: {feed.bozo_exception}")

            entries = feed.entries[:max_per_feed]
            print(f"  [FILE] {len(entries)} entrees")

            for entry in entries:
                raw = parse_rss_entry(entry, source_name, url)
                if raw:
                    offer = rss_to_normalized(raw, source_name, target_keywords)
                    if offer:
                        all_offers.append(offer)

        except Exception as e:
            print(f"  [ERROR] Error fetching {url}: {e}")
            continue

    return all_offers