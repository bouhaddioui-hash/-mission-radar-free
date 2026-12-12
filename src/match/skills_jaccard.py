# MissionRadar Free  --  Similarite Competences (Jaccard + Ponderation Expertise)

from typing import List, Dict, Set, Any
from config import get_profile


def load_expertise_levels() -> Dict[str, str]:
    """Charge niveaux d'expertise depuis profil"""
    profile = get_profile()
    return profile.get("cv", {}).get("expertise_level", {})


EXPERTISE_WEIGHTS = {
    "expert": 1.5,
    "senior": 1.2,
    "confirme": 1.0,
    "junior": 0.7,
    "unknown": 0.5
}


def normalize_skill(skill: str) -> str:
    """Normalise skill pour comparaison"""
    return skill.strip().lower().replace("/", " ").replace("-", " ")


def jaccard_similarity(set_a: Set[str], set_b: Set[str]) -> float:
    """Jaccard standard"""
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union > 0 else 0.0


def weighted_jaccard(
    candidate_skills: List[str],
    offer_skills: List[str],
    expertise_levels: Dict[str, str] = None
) -> float:
    """Jaccard pondere par niveau d'expertise du candidat"""

    if not candidate_skills or not offer_skills:
        return 0.0

    expertise = expertise_levels or load_expertise_levels()

    # Normaliser
    cand_norm = {normalize_skill(s): s for s in candidate_skills}
    offer_norm = {normalize_skill(s): s for s in offer_skills}

    cand_set = set(cand_norm.keys())
    offer_set = set(offer_norm.keys())

    if not cand_set or not offer_set:
        return 0.0

    # Intersection avec poids
    intersection_weight = 0.0
    for skill_norm in cand_set & offer_set:
        original_skill = cand_norm[skill_norm]
        weight = EXPERTISE_WEIGHTS.get(expertise.get(original_skill, "unknown"), 1.0)
        intersection_weight += weight

    # Union avec poids (cote candidat)
    union_weight = 0.0
    for skill_norm in cand_set | offer_set:
        if skill_norm in cand_set:
            original_skill = cand_norm[skill_norm]
            weight = EXPERTISE_WEIGHTS.get(expertise.get(original_skill, "unknown"), 1.0)
        else:
            # Skill seulement dans l'offre: poids de base
            weight = 1.0
        union_weight += weight

    return intersection_weight / union_weight if union_weight > 0 else 0.0


def skills_coverage(candidate_skills: List[str], offer_skills: List[str]) -> Dict[str, Any]:
    """Analyse detaillee couverture competences"""

    cand_norm = {normalize_skill(s): s for s in candidate_skills}
    offer_norm = {normalize_skill(s): s for s in offer_skills}

    cand_set = set(cand_norm.keys())
    offer_set = set(offer_norm.keys())

    matched = cand_set & offer_set
    missing = offer_set - cand_set
    extra = cand_set - offer_set

    return {
        "matched_count": len(matched),
        "missing_count": len(missing),
        "extra_count": len(extra),
        "offer_total": len(offer_set),
        "coverage_ratio": len(matched) / len(offer_set) if offer_set else 0,
        "matched_skills": [offer_norm[s] for s in matched],
        "missing_skills": [offer_norm[s] for s in missing],
        "extra_skills": [cand_norm[s] for s in extra]
    }


def compute_skills_score(
    candidate_skills: List[str],
    offer_skills: List[str],
    expertise_levels: Dict[str, str] = None
) -> Dict[str, Any]:
    """Score competences complet"""

    # Jaccard pondere (0-1)
    weighted_jac = weighted_jaccard(candidate_skills, offer_skills, expertise_levels)

    # Couverture simple (0-1)
    coverage = skills_coverage(candidate_skills, offer_skills)

    # Score final: 70% weighted jaccard + 30% coverage
    final_score = 0.7 * weighted_jac + 0.3 * coverage["coverage_ratio"]

    return {
        "skills_score": round(final_score * 100, 1),  # 0-100
        "weighted_jaccard": round(weighted_jac * 100, 1),
        "coverage_ratio": round(coverage["coverage_ratio"] * 100, 1),
        "matched_skills": coverage["matched_skills"],
        "missing_skills": coverage["missing_skills"][:10],  # Top 10 manquants
        "extra_skills": coverage["extra_skills"][:10]
    }