# MissionRadar Free — Filtres Durs (Élimination)
# Appliqués AVANT matching pour exclure offres incompatibles

from typing import Dict, Any, List, Tuple
from datetime import datetime, timezone, timedelta
from dateutil import parser as date_parser

from src.config import get_profile


def load_profile() -> Dict[str, Any]:
    return get_profile()


def check_contract_type(offer: Dict[str, Any]) -> Tuple[bool, str]:
    """Vérifie compatibilité contrat"""
    profile = load_profile()
    accepted = profile.get("preferences", {}).get("contract_types", {}).get("accepted", ["freelance", "portage"])
    excluded = profile.get("preferences", {}).get("contract_types", {}).get("excluded", ["CDI", "CDD", "stage", "alternance"])

    offer_contract = offer.get("contract_type", "unknown").lower()

    # Exclus explicite
    for ex in excluded:
        if ex.lower() in offer_contract:
            return False, f"Contrat exclu: {ex}"

    # Accepté
    for acc in accepted:
        if acc.lower() in offer_contract:
            return True, ""

    # Inconnu = toléré mais flaggé
    if offer_contract == "unknown":
        return True, "Contrat non détecté (unknown)"

    return False, f"Contrat non accepté: {offer_contract}"


def check_location(offer: Dict[str, Any]) -> Tuple[bool, str]:
    """Vérifie compatibilité localisation"""
    profile = load_profile()
    loc_prefs = profile.get("preferences", {}).get("location", {})

    remote_policy = offer.get("remote_policy", "unknown")
    city = offer.get("city", "").lower()
    department = offer.get("department", "")
    region = offer.get("region", "").lower()

    # Full remote France = OK
    if remote_policy == "full_remote" and loc_prefs.get("remote_france", True):
        return True, ""

    # Remote policy acceptée
    accepted_remote = loc_prefs.get("remote_policy_preference", ["full_remote", "hybrid"])
    if remote_policy in accepted_remote:
        pass  # Continue to check city
    elif remote_policy == "unknown":
        pass  # Toléré
    else:
        return False, f"Remote policy non acceptée: {remote_policy}"

    # Villes acceptées
    accepted_cities = [c.lower() for c in loc_prefs.get("accepted_cities", [])]
    base_city = loc_prefs.get("base_city", "").lower()
    max_commute = loc_prefs.get("max_commute_minutes", 90)

    if city and (city in accepted_cities or city == base_city):
        return True, ""

    # Si pas de ville mais département IDF
    idf_departments = ["75", "77", "78", "91", "92", "93", "94", "95"]
    if department in idf_departments:
        return True, ""

    # Si remote hybride, vérifier max_commute
    offer_max_commute = offer.get("max_commute_min")
    if remote_policy == "hybrid" and offer_max_commute and offer_max_commute <= max_commute:
        return True, f"Hybride OK: {offer_max_commute}min ≤ {max_commute}min"

    return False, f"Localisation incompatible: {city}/{department} (remote: {remote_policy})"


def check_freshness(offer: Dict[str, Any]) -> Tuple[bool, str]:
    """Vérifie fraîcheur publication ≤ 72h"""
    profile = load_profile()
    max_hours = profile.get("matching", {}).get("hard_filters", {}).get("require_publication_fresh_hours", 72)

    pub_date_str = offer.get("publication_date", "")
    if not pub_date_str:
        # Pas de date = toléré mais flaggé
        return True, "Date publication inconnue"

    try:
        pub_date = date_parser.parse(pub_date_str)
        now = datetime.now(timezone.utc)
        age_hours = (now - pub_date).total_seconds() / 3600

        if age_hours > max_hours:
            return False, f"Publication trop ancienne: {age_hours:.0f}h > {max_hours}h"

        return True, f"Fraicheur OK: {age_hours:.0f}h"
    except Exception:
        return True, "Date non parsable"


def check_vigilances(offer: Dict[str, Any]) -> Tuple[bool, str]:
    """Vérifie vigilances métier (exclusion si détectée)"""
    profile = load_profile()
    vigilances = profile.get("vigilances", [])

    if not vigilances:
        return True, ""

    full_text = f"{offer.get('title', '')} {offer.get('description_clean', '')}".lower()

    for vigilance in vigilances:
        if vigilance.lower() in full_text:
            return False, f"Vigilance détectée: {vigilance}"

    return True, ""


def check_tjm(offer: Dict[str, Any]) -> Tuple[bool, str]:
    """Vérifie TJM compatible (warning seulement, pas exclusion dure)"""
    profile = load_profile()
    tjm_min_pref = profile.get("preferences", {}).get("tjm", {}).get("min", 0)

    tjm_min = offer.get("tjm_min")
    tjm_max = offer.get("tjm_max")

    if tjm_min is None and tjm_max is None:
        return True, "TJM non communiqué"

    # Si TJM max < min préféré = warning
    check_val = tjm_max or tjm_min
    if check_val and check_val < tjm_min_pref:
        return True, f"TJM bas: {check_val}€ < {tjm_min_pref}€ (warning)"

    return True, ""


def check_formation_jury(offer: Dict[str, Any]) -> Tuple[bool, str]:
    """Vérifie compatibilité formation/jury"""
    profile = load_profile()
    fj_prefs = profile.get("preferences", {}).get("formation_jury", {})

    if not offer.get("is_formation_jury"):
        return True, ""

    if not fj_prefs.get("accept", True):
        return False, "Formation/Jury non acceptée"

    # Vérifier TJM formation
    fj_tjm_min = fj_prefs.get("min_tjm", 0)
    offer_tjm = offer.get("tjm_min") or offer.get("tjm_max") or offer.get("formation_tjm_per_candidate")

    if offer_tjm and offer_tjm < fj_tjm_min:
        return True, f"TJM formation bas: {offer_tjm}€ < {fj_tjm_min}€ (warning)"

    # Vérifier sujets
    subjects = fj_prefs.get("subjects", [])
    offer_subjects = offer.get("formation_subjects", [])
    if subjects and offer_subjects:
        match = any(s.lower() in [os.lower() for os in offer_subjects] for s in subjects)
        if not match:
            return True, "Sujets formation non correspondants (warning)"

    return True, ""


def apply_hard_filters(offer: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Applique tous les filtres durs - retourne (passed, reasons)"""

    checks = [
        ("contract", check_contract_type),
        ("location", check_location),
        ("freshness", check_freshness),
        ("vigilances", check_vigilances),
        ("formation_jury", check_formation_jury),
    ]

    passed_all = True
    reasons = []

    for name, check_fn in checks:
        try:
            passed, reason = check_fn(offer)
            if not passed:
                passed_all = False
                reasons.append(f"[{name}] {reason}")
            elif reason:
                reasons.append(f"[{name}] {reason}")
        except Exception as e:
            reasons.append(f"[{name}] Erreur: {e}")

    return passed_all, reasons


def get_filter_verdict(offer: Dict[str, Any]) -> str:
    """Retourne verdict basé sur filtres durs"""
    passed, reasons = apply_hard_filters(offer)

    if not passed:
        return "EXCLU"

    # Compter warnings
    warnings = [r for r in reasons if "warning" in r.lower() or "inconnu" in r.lower() or "non communiqué" in r.lower()]

    if len(warnings) >= 2:
        return "FAIBLE"
    elif len(warnings) == 1:
        return "MOYEN"

    return "OK"