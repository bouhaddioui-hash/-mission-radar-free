# MissionRadar Free — Agrégation Score Final
# Combine: Hard Filters + Skills (Jaccard) + Semantic (Cosine) + LLM Judge

from typing import Dict, Any, Optional
import numpy as np
from datetime import datetime, timezone

from src.match.hard_filters import apply_hard_filters, get_filter_verdict
from src.match.skills_jaccard import compute_skills_score
from src.match.cosine_sim import compute_semantic_score
from src.match.llm_judge import llm_judge
from src.config import get_profile
from src.enrich.embed import load_cv_embedding


def compute_final_score(offer: Dict[str, Any]) -> Dict[str, Any]:
    """Calcule score final complet pour une offre"""

    profile = get_profile()
    matching_cfg = profile.get("matching", {})
    weights = matching_cfg.get("weights", {
        "skills_jaccard": 0.30,
        "semantic_similarity": 0.30,
        "llm_judge": 0.40
    })
    thresholds = matching_cfg.get("thresholds", {
        "tres_fort": 85,
        "fort": 70,
        "moyen": 55,
        "faible": 40,
        "exclu": 0
    })

    # 1. HARD FILTERS (éliminatoires)
    hard_passed, hard_reasons = apply_hard_filters(offer)
    if not hard_passed:
        return {
            "match_score": 0,
            "match_verdict": "EXCLU",
            "match_skills_score": 0,
            "match_semantic_score": 0,
            "match_llm_score": 0,
            "match_gaps": [],
            "match_strengths": [],
            "match_tjm_fit": "UNKNOWN",
            "match_location_fit": "EXCLUDED",
            "match_contract_fit": "EXCLUDED",
            "match_reasoning": "Filtres durs échoués: " + "; ".join(hard_reasons),
            "match_recommendation": "IGNORER",
            "matched_at": datetime.now(timezone.utc).isoformat()
        }

    # 2. SKILLS SCORE (Jaccard pondéré)
    cand_skills = profile.get("cv", {}).get("skills", [])
    offer_skills = offer.get("skills", [])
    expertise = profile.get("cv", {}).get("expertise_level", {})

    skills_result = compute_skills_score(cand_skills, offer_skills, expertise)
    skills_score = skills_result["skills_score"]  # 0-100

    # 3. SEMANTIC SCORE (Cosine similarity)
    cv_emb = load_cv_embedding()
    semantic_result = compute_semantic_score(offer, cv_emb)
    semantic_score = semantic_result["semantic_score"]  # 0-100

    # 4. LLM JUDGE SCORE
    llm_result = llm_judge(profile, offer)
    llm_score = llm_result.get("score", 50)  # 0-100

    # 5. AGRÉGATION PONDÉRÉE
    final_score = (
        weights.get("skills_jaccard", 0.30) * skills_score +
        weights.get("semantic_similarity", 0.30) * semantic_score +
        weights.get("llm_judge", 0.40) * llm_score
    )

    final_score = round(final_score)

    # 6. VERDICT FINAL
    if final_score >= thresholds["tres_fort"]:
        verdict = "TRES_FORT"
    elif final_score >= thresholds["fort"]:
        verdict = "FORT"
    elif final_score >= thresholds["moyen"]:
        verdict = "MOYEN"
    elif final_score >= thresholds["faible"]:
        verdict = "FAIBLE"
    else:
        verdict = "EXCLU"

    # 7. RECOMMANDATION
    if verdict == "TRES_FORT":
        recommendation = "CANDIDATER_MAINTENANT"
    elif verdict == "FORT":
        recommendation = "CANDIDATER_RAPIDEMENT"
    elif verdict == "MOYEN":
        recommendation = "SURVEILLER"
    else:
        recommendation = "IGNORER"

    # 8. CONSTRUIRE RÉSULTAT COMPLET
    return {
        "match_score": final_score,
        "match_verdict": verdict,
        "match_skills_score": skills_score,
        "match_semantic_score": semantic_score,
        "match_llm_score": llm_score,
        "match_gaps": llm_result.get("gaps", skills_result.get("missing_skills", [])),
        "match_strengths": llm_result.get("strengths", skills_result.get("matched_skills", [])),
        "match_tjm_fit": llm_result.get("tjm_fit", "UNKNOWN"),
        "match_location_fit": llm_result.get("location_fit", "UNKNOWN"),
        "match_contract_fit": llm_result.get("contract_fit", "OK"),
        "match_reasoning": llm_result.get("reasoning", ""),
        "match_recommendation": recommendation,
        "matched_at": datetime.now(timezone.utc).isoformat()
    }


def compute_batch_scores(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Calcule scores pour une batch d'offres"""
    results = []
    for offer in offers:
        try:
            score_data = compute_final_score(offer)
            # Merge avec offre
            offer.update(score_data)
            results.append(offer)
        except Exception as e:
            print(f"⚠️ Scoring failed for {offer.get('id', 'unknown')}: {e}")
            # Score par défaut
            offer.update({
                "match_score": 0,
                "match_verdict": "EXCLU",
                "match_reasoning": f"Erreur scoring: {e}",
                "match_recommendation": "IGNORER",
                "matched_at": datetime.now(timezone.utc).isoformat()
            })
            results.append(offer)
    return results


# Import List for type hint
from typing import List