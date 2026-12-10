# MissionRadar Free — Extraction Compétences via Ollama

import json
from typing import List, Dict, Any
from src.enrich.ollama_client import get_ollama_client, build_extraction_prompt
from src.enrich.prompts import SKILLS_EXTRACTION_PROMPT, TARGET_SKILLS, SKILLS_SCHEMA


def extract_skills(title: str, description: str) -> List[str]:
    """Extrait les compétences normalisées depuis titre + description"""

    client = get_ollama_client()

    prompt = SKILLS_EXTRACTION_PROMPT.format(
        title=title[:200],
        description=description[:3000]
    )

    try:
        result = client.generate_json(
            model="qwen2.5:7b",
            prompt=prompt,
            schema=SKILLS_SCHEMA,
            options={"temperature": 0.1, "num_predict": 1024}
        )

        skills = result.get("skills", [])

        # Normalisation et validation contre liste cible
        normalized = []
        for skill in skills:
            if not skill:
                continue
            # Match fuzzy contre TARGET_SKILLS
            skill_clean = str(skill).strip()
            for target in TARGET_SKILLS:
                if target.lower() in skill_clean.lower() or skill_clean.lower() in target.lower():
                    if target not in normalized:
                        normalized.append(target)
                    break
            else:
                # Si pas dans liste cible mais technique, garder (normalisé PascalCase)
                normalized.append(skill_clean.title())

        return normalized[:20]

    except Exception as e:
        print(f"⚠️ Skills extraction failed: {e}")
        return fallback_skills_extract(title, description)


def fallback_skills_extract(title: str, description: str) -> List[str]:
    """Fallback sans LLM: regex sur mots-clés connus"""
    found = []
    full_text = f"{title} {description}".lower()
    for skill in TARGET_SKILLS:
        if skill.lower() in full_text:
            found.append(skill)
    return found[:15]


def enrich_offers_skills(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Enrichit une liste d'offres avec compétences"""
    for offer in offers:
        title = offer.get("title", "")
        desc = offer.get("description_clean", offer.get("description", ""))
        offer["skills"] = extract_skills(title, desc)
    return offers