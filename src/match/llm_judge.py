# MissionRadar Free  --  LLM Judge (Groq 70B)
# Evaluation qualitative finale de l'adequation profil/mission

import json
from typing import Dict, Any, List
from match.groq_client import get_groq_client
from config import get_profile


JUDGE_PROMPT = """Tu es un expert recrutement freelance Data/BI/Oracle avec 15 ans d'experience. Evalue l'adequation entre un profil candidat et une mission.

=== PROFIL CANDIDAT ===
Competences cles: {candidate_skills}
Niveau d'expertise: {expertise_level}
TJM vise: {cand_tjm_min}-{tjm_target} €/jour
Contrats acceptes: {contract_prefs}
Localisation: {location_base}, max {max_commute} min trajet, remote France: {remote_france}
Vigilances (exclure si present): {vigilances}
Formation/Jury accepte: {formation_accept} (TJM {formation_tjm_min}-{formation_tjm_max}, sujets: {formation_subjects})

=== MISSION ===
Titre: {title}
Entreprise: {company}
Description: {description}
Competences demandees: {offer_skills}
Contrat: {contract_type}
Lieu: {location_raw} (Remote: {remote_policy})
TJM: {off_tjm_min}-{off_tjm_max} €/jour
Duree: {duration}
Demarrage: {start_date}
Type formation/jury: {is_formation_jury} ({formation_type}, {formation_organisme})

=== INSTRUCTIONS ===
1. EXCLUSIONS DURES (score 0, verdict EXCLU):
   - Vigilance detectee dans la mission
   - Contrat non compatible (CDI/CDD/stage si pas freelance/portage)
   - Lieu incompatible (ni remote France, ni IDF ≤90min)
   - Formation/Jury non acceptee si concernee

2. EVALUATION (si pas exclu):
   - Competences: match, niveau, gaps critiques
   - TJM: dans fourchette, au-dessus, en-dessous
   - Localisation: compatible, trajet acceptable, remote
   - Duree/Demarrage: compatible avec dispo
   - Formation/Jury: si concernee, sujets/TJM/organisme OK

3. REPONSE JSON STRICTE:
{
  "score": 0-100,
  "verdict": "EXCLU|FAIBLE|MOYEN|FORT|TRES_FORT",
  "reasoning": "Explication 2-3 phrases en francais",
  "gaps": ["competence manquante 1", "competence manquante 2"],
  "strengths": ["point fort 1", "point fort 2"],
  "tjm_fit": "OK|LOW|HIGH|UNKNOWN",
  "location_fit": "OK|LONG_COMMUTE|REMOTE_ONLY|UNKNOWN",
  "contract_fit": "OK|EXCLUDED|UNKNOWN",
  "recommendation": "CANDIDATER_MAINTENANT|CANDIDATER_RAPIDEMENT|SURVEILLER|IGNORER"
}

VERDICTS:
- TRES_FORT (85+): Match excellent, candidater immediatement
- FORT (70-84): Bon match, candidater rapidement
- MOYEN (55-69): Match correct, surveiller
- FAIBLE (40-54): Match faible, peu prioritaire
- EXCLU (0-39): Incompatible"""


def build_judge_prompt(candidate_profile: Dict[str, Any], offer: Dict[str, Any]) -> str:
    """Construit le prompt pour le LLM Judge"""

    cv_skills = candidate_profile.get("cv", {}).get("skills", [])
    expertise = candidate_profile.get("cv", {}).get("expertise_level", {})
    tjm_prefs = candidate_profile.get("preferences", {}).get("tjm", {})
    contract_prefs = candidate_profile.get("preferences", {}).get("contract_types", {})
    loc_prefs = candidate_profile.get("preferences", {}).get("location", {})
    vigilances = candidate_profile.get("vigilances", [])
    fj_prefs = candidate_profile.get("preferences", {}).get("formation_jury", {})

    # Format expertise pour lisibilite
    expertise_str = ", ".join([f"{k}: {v}" for k, v in expertise.items()]) or "Non specifie"

    return JUDGE_PROMPT.format(
        candidate_skills=", ".join(cv_skills[:20]),
        expertise_level=expertise_str,
        cand_tjm_min=tjm_prefs.get("min", 0),
        tjm_target=tjm_prefs.get("target", 0),
        contract_prefs=", ".join(contract_prefs.get("accepted", ["freelance", "portage"])),
        location_base=loc_prefs.get("base_city", "Paris"),
        max_commute=loc_prefs.get("max_commute_minutes", 90),
        remote_france=loc_prefs.get("remote_france", True),
        vigilances=", ".join(vigilances) or "Aucune",
        formation_accept=fj_prefs.get("accept", True),
        formation_tjm_min=fj_prefs.get("min_tjm", 0),
        formation_tjm_max=fj_prefs.get("max_tjm", 0),
        formation_subjects=", ".join(fj_prefs.get("subjects", [])[:10]),
        title=offer.get("title", ""),
        company=offer.get("company", "Non communique"),
        description=offer.get("description_clean", offer.get("description", ""))[:2000],
        offer_skills=", ".join(offer.get("skills", [])[:15]),
        contract_type=offer.get("contract_type", "unknown"),
        location_raw=offer.get("location_raw", "Non precise"),
        remote_policy=offer.get("remote_policy", "unknown"),
        tjm_min=offer.get("tjm_min") or "Non communique",
        tjm_max=offer.get("tjm_max") or "Non communique",
        duration=offer.get("duration", "Non precisee"),
        start_date=offer.get("start_date", "Non precisee"),
        is_formation_jury=offer.get("is_formation_jury", 0),
        formation_type=offer.get("formation_type", ""),
        formation_organisme=offer.get("formation_organisme", "")
    )


def llm_judge(candidate_profile: Dict[str, Any], offer: Dict[str, Any]) -> Dict[str, Any]:
    """Appelle Groq 70B pour jugement matching"""

    client = get_groq_client()
    prompt = build_judge_prompt(candidate_profile, offer)

    try:
        result = client.judge_matching(prompt)

        # Validation champs requis
        required = ["score", "verdict", "reasoning", "gaps", "strengths",
                   "tjm_fit", "location_fit", "contract_fit", "recommendation"]
        for field in required:
            if field not in result:
                result[field] = [] if field in ["gaps", "strengths"] else "UNKNOWN"

        # Borner score
        result["score"] = max(0, min(100, int(result.get("score", 0))))

        return result

    except Exception as e:
        print(f"[WARN] Groq judge failed: {e}")
        return fallback_judge(candidate_profile, offer)


def fallback_judge(profile: Dict[str, Any], offer: Dict[str, Any]) -> Dict[str, Any]:
    """Fallback heuristique si Groq indisponible"""
    from match.hard_filters import apply_hard_filters
    from match.skills_jaccard import compute_skills_score
    from config import get_profile

    # Filtres durs
    passed, reasons = apply_hard_filters(offer)
    if not passed:
        return {
            "score": 0,
            "verdict": "EXCLU",
            "reasoning": "Filtres durs echoues: " + "; ".join(reasons),
            "gaps": [],
            "strengths": [],
            "tjm_fit": "UNKNOWN",
            "location_fit": "UNKNOWN",
            "contract_fit": "EXCLUDED",
            "recommendation": "IGNORER"
        }

    # Score competences
    cand_skills = profile.get("cv", {}).get("skills", [])
    offer_skills = offer.get("skills", [])
    expertise = profile.get("cv", {}).get("expertise_level", {})

    skills_result = compute_skills_score(cand_skills, offer_skills, expertise)
    skills_score = skills_result["skills_score"]

    # Verdict heuristique
    if skills_score >= 75:
        verdict = "FORT"
        rec = "CANDIDATER_RAPIDEMENT"
    elif skills_score >= 55:
        verdict = "MOYEN"
        rec = "SURVEILLER"
    elif skills_score >= 40:
        verdict = "FAIBLE"
        rec = "SURVEILLER"
    else:
        verdict = "EXCLU"
        rec = "IGNORER"

    return {
        "score": int(skills_score),
        "verdict": verdict,
        "reasoning": f"Matching heuristique: {len(skills_result['matched_skills'])}/{len(offer_skills)} competences communes. " + "; ".join(reasons[:3]),
        "gaps": skills_result["missing_skills"][:5],
        "strengths": skills_result["matched_skills"][:5],
        "tjm_fit": "UNKNOWN",
        "location_fit": "UNKNOWN",
        "contract_fit": "OK",
        "recommendation": rec
    }
