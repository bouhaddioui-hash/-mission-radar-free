# MissionRadar Free  --  Normalisation & Schema JobOffer
# Schema unifie pour toutes les sources

from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import json
import hashlib
from pydantic import BaseModel, Field, field_validator
import re


class JobOffer(BaseModel):
    """Schema unifie d'une offre de mission  --  Toutes sources convergent ici"""

    # Identifiants
    id: str = Field(..., description="Hash unique source+URL (16 chars)")
    source: str = Field(..., description="Nom source: collective, malt, linkedin, google_alerts, etc.")
    source_id: str = Field(..., description="ID natif dans la source")
    url: str = Field(..., description="URL candidature directe")

    # Contenu principal
    title: str = Field(..., description="Titre de la mission")
    company: str = Field(default="", description="Entreprise cliente")
    company_url: str = Field(default="", description="URL entreprise")
    description: str = Field(default="", description="HTML brut de la source")
    description_clean: str = Field(default="", description="Texte nettoye (sans HTML)")

    # Contrat
    contract_type: str = Field(default="unknown", description="freelance, portage, cdi, cdd, unknown")

    # Localisation
    location_raw: str = Field(default="", description="Localisation brute source")
    city: str = Field(default="", description="Ville normalisee")
    department: str = Field(default="", description="Departement (75, 92, etc.)")
    region: str = Field(default="", description="Region normalisee")
    remote_policy: str = Field(default="unknown", description="full_remote, hybrid, onsite, unknown")
    max_commute_min: Optional[int] = Field(default=None, description="Trajets max si hybride")

    # Dates
    publication_date: str = Field(default="", description="Date publication source (ISO 8601)")
    fetched_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # TJM
    tjm_min: Optional[int] = Field(default=None, description="TJM minimum €/jour")
    tjm_max: Optional[int] = Field(default=None, description="TJM maximum €/jour")
    tjm_currency: str = Field(default="EUR")
    tjm_raw: str = Field(default="", description="TJM brut source (ex: '500-600€')")

    # Mission details
    duration: str = Field(default="", description="Duree (ex: '6 mois')")
    start_date: str = Field(default="", description="Date demarrage (ISO ou 'ASAP')")
    skills: List[str] = Field(default_factory=list, description="Competences extraites (normalisees)")
    seniority: str = Field(default="", description="junior, confirme, senior, expert, unknown")

    # Flags
    remote_ok: int = Field(default=0, description="1 si remote explicite")
    is_formation_jury: int = Field(default=0, description="1 si formation/jury")

    # Formation/Jury details
    formation_type: str = Field(default="", description="formateur, jury, vacataire, intervenant")
    formation_organisme: str = Field(default="", description="Organisme (DAWAN, AFPA, etc.)")
    formation_subjects: List[str] = Field(default_factory=list)
    formation_format: str = Field(default="", description="presentiel, distanciel, hybride")
    formation_duration_days: Optional[int] = Field(default=None)
    formation_tjm_per_candidate: Optional[int] = Field(default=None)

    # Payload source original (pour debug/reprocessing)
    raw_payload: str = Field(default="", description="JSON brut de la source")

    # Resultats matching (remplis par match engine)
    match_score: Optional[int] = Field(default=None, description="Score final 0-100")
    match_verdict: Optional[str] = Field(default=None, description="EXCLU, FAIBLE, MOYEN, FORT, TRES_FORT")
    match_skills_score: Optional[float] = Field(default=None)
    match_semantic_score: Optional[float] = Field(default=None)
    match_llm_score: Optional[float] = Field(default=None)
    match_gaps: List[str] = Field(default_factory=list)
    match_strengths: List[str] = Field(default_factory=list)
    match_tjm_fit: Optional[str] = Field(default=None, description="OK, LOW, HIGH, UNKNOWN")
    match_location_fit: Optional[str] = Field(default=None, description="OK, LONG_COMMUTE, REMOTE_ONLY, UNKNOWN")
    match_contract_fit: Optional[str] = Field(default=None, description="OK, EXCLUDED, UNKNOWN")
    match_reasoning: str = Field(default="")
    match_recommendation: Optional[str] = Field(default=None, description="CANDIDATER_MAINTENANT, CANDIDATER_RAPIDEMENT, SURVEILLER, IGNORER")
    matched_at: Optional[str] = Field(default=None)

    @field_validator('id', mode='before')
    @classmethod
    def generate_id_if_missing(cls, v: str, info) -> str:
        if v:
            return v
        # Genere depuis source + url si pas fourni
        source = info.data.get('source', '')
        url = info.data.get('url', '')
        if source and url:
            return hashlib.sha256(f"{source}|{url}".encode()).hexdigest()[:16]
        return ""

    @field_validator('publication_date', mode='before')
    @classmethod
    def normalize_date(cls, v: str) -> str:
        if not v:
            return ""
        # Essayer de parser et normaliser en ISO
        try:
            from dateutil import parser as date_parser
            dt = date_parser.parse(v, fuzzy=True)
            return dt.isoformat()
        except Exception:
            return v  # Garder tel quel si parsing echoue

    @field_validator('skills', mode='before')
    @classmethod
    def normalize_skills(cls, v) -> List[str]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return [s.strip() for s in v.split(',') if s.strip()]
        return v or []

    @field_validator('formation_subjects', mode='before')
    @classmethod
    def normalize_formation_subjects(cls, v) -> List[str]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return [s.strip() for s in v.split(',') if s.strip()]
        return v or []

    def to_dict(self) -> Dict[str, Any]:
        """Conversion dict pour stockage SQLite"""
        d = self.model_dump()
        # Convertir listes en JSON string pour SQLite
        d['skills'] = json.dumps(d['skills'], ensure_ascii=False)
        d['formation_subjects'] = json.dumps(d['formation_subjects'], ensure_ascii=False)
        d['match_gaps'] = json.dumps(d['match_gaps'], ensure_ascii=False)
        d['match_strengths'] = json.dumps(d['match_strengths'], ensure_ascii=False)
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'JobOffer':
        """Reconstruction depuis dict SQLite"""
        for key in ['skills', 'formation_subjects', 'match_gaps', 'match_strengths']:
            if key in d and isinstance(d[key], str):
                try:
                    d[key] = json.loads(d[key])
                except Exception:
                    d[key] = []
        return cls(**d)


# Mots-cles pour detection contrat freelance
FREELANCE_KEYWORDS = [
    "freelance", "freelancing", "independant", "independante",
    "portage", "portage salarial", "mission", "contractor",
    "auto-entrepreneur", "micro-entrepreneur", "consultant independant"
]

EXCLUDED_CONTRACT_KEYWORDS = [
    "cdi", "cdd", "stage", "alternance", "apprentissage",
    "permanent", "salarie", "salariee", "full-time", "temps plein",
    "emploi permanent", "contrat a duree indeterminee", "contrat a duree determinee"
]

REMOTE_KEYWORDS = [
    "full remote", "100% remote", "teletravail integral", "teletravail total",
    "remote france", "remote france entiere", "teletravail france",
    "anywhere in france", "partout en france"
]

HYBRID_KEYWORDS = [
    "hybride", "hybrid", "teletravail partiel", "partial remote",
    "jours sur site", "days on site", "presentiel partiel"
]

ONSITE_KEYWORDS = [
    "presentiel", "sur site", "on site", "bureau", "office"
]

FORMATION_JURY_KEYWORDS = {
    "formation": [
        "formateur", "formatrice", "enseignant", "enseignante",
        "vacataire", "intervenant", "intervenante", "pedagogique",
        "trainer", "instructor", "teacher", "professeur", "professeure"
    ],
    "jury": [
        "jury", "titre professionnel", "rncp", "certification",
        "soutenance", "examen", "evaluateur", "evaluatrice",
        "correcteur", "correctrice", "assesseur", "assesseure",
        "membre de jury", "president de jury", "president de jury"
    ]
}

VIGILANCE_KEYWORDS = [
    "oracle ebs", "oracle financials", "oracle erp", "e-business suite",
    "corporate actions", "withholding tax", "asset servicing",
    "titres", "fiscalite", "corporate action", "withholding"
]


def detect_contract_type(text: str) -> str:
    """Detecte le type de contrat depuis le texte"""
    text_lower = text.lower()

    # Verifier exclusions d'abord
    for kw in EXCLUDED_CONTRACT_KEYWORDS:
        if kw in text_lower:
            # Mais si freelance explicite aussi present, c'est freelance
            for fw in FREELANCE_KEYWORDS:
                if fw in text_lower:
                    return "freelance"
            return "excluded"

    # Verifier freelance explicite
    for kw in FREELANCE_KEYWORDS:
        if kw in text_lower:
            if "portage" in kw:
                return "portage"
            return "freelance"

    return "unknown"


def detect_remote_policy(text: str) -> str:
    """Detecte la politique remote"""
    text_lower = text.lower()

    for kw in REMOTE_KEYWORDS:
        if kw in text_lower:
            return "full_remote"

    for kw in HYBRID_KEYWORDS:
        if kw in text_lower:
            return "hybrid"

    for kw in ONSITE_KEYWORDS:
        if kw in text_lower:
            return "onsite"

    return "unknown"


def detect_formation_jury(text: str) -> tuple[int, str, str]:
    """Detecte si formation/jury et retourne (flag, type, organisme)"""
    text_lower = text.lower()

    # Jury
    for kw in FORMATION_JURY_KEYWORDS["jury"]:
        if kw in text_lower:
            return (1, "jury", extract_organisme(text))

    # Formation
    for kw in FORMATION_JURY_KEYWORDS["formation"]:
        if kw in text_lower:
            return (1, "formateur", extract_organisme(text))

    return (0, "", "")


def extract_organisme(text: str) -> str:
    """Extrait l'organisme depuis le texte"""
    # Organismes connus
    known = [
        "DAWAN", "OUICODING", "AFPA", "CCI", "GRETA", "CERTIFOPAC",
        "FRANCE COMPETENCES", "FRANCECOMPETENCES", "OPCO", "UNIVERSITE",
        "ECOLE", "CFA", "INSTITUT", "CENTRE DE FORMATION"
    ]
    text_upper = text.upper()
    for org in known:
        if org in text_upper:
            return org.title()
    return ""


def detect_vigilances(text: str) -> List[str]:
    """Detecte les vigilances metier"""
    found = []
    text_lower = text.lower()
    for kw in VIGILANCE_KEYWORDS:
        if kw in text_lower:
            found.append(kw.title())
    return found


def clean_html(html: str) -> str:
    """Nettoie HTML -> texte brut"""
    if not html:
        return ""
    # Supprimer scripts/styles
    html = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Remplacer balises bloc par saut de ligne
    html = re.sub(r'</(p|div|br|li|tr|h[1-6])>', '\n', html, flags=re.IGNORECASE)
    # Supprimer autres balises
    html = re.sub(r'<[^>]+>', ' ', html)
    # Decoder entites HTML
    html = html.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&#39;', "'")
    # Normaliser espaces
    html = re.sub(r'\s+', ' ', html).strip()
    return html


def normalize_job_offer(raw: Dict[str, Any], source: str) -> JobOffer:
    """Point d'entree normalisation depuis dict brut source"""

    # Generer ID si absent
    offer_id = raw.get('id') or hashlib.sha256(f"{source}|{raw.get('url', '')}".encode()).hexdigest()[:16]

    # Texte complet pour detection
    full_text = f"{raw.get('title', '')} {raw.get('description', '')} {raw.get('description_clean', '')}"
    clean_desc = clean_html(raw.get('description', ''))

    # Detections automatiques
    contract_type = raw.get('contract_type') or detect_contract_type(full_text)
    remote_policy = raw.get('remote_policy') or detect_remote_policy(full_text)
    is_fj, fj_type, fj_org = detect_formation_jury(full_text)
    vigilances = detect_vigilances(full_text)

    # Remote ok flag
    remote_ok = 1 if remote_policy in ('full_remote', 'hybrid') else 0

    # Construire l'objet
    offer = JobOffer(
        id=offer_id,
        source=source,
        source_id=str(raw.get('source_id', raw.get('url', ''))),
        url=raw.get('url', ''),
        title=raw.get('title', '').strip(),
        company=raw.get('company', '').strip(),
        company_url=raw.get('company_url', '').strip(),
        description=raw.get('description', ''),
        description_clean=clean_desc or raw.get('description_clean', ''),
        contract_type=contract_type,
        location_raw=raw.get('location_raw', '').strip(),
        city=raw.get('city', '').strip(),
        department=raw.get('department', '').strip(),
        region=raw.get('region', '').strip(),
        remote_policy=remote_policy,
        max_commute_min=raw.get('max_commute_min'),
        publication_date=raw.get('publication_date', ''),
        fetched_at=raw.get('fetched_at', datetime.now(timezone.utc).isoformat()),
        tjm_min=raw.get('tjm_min'),
        tjm_max=raw.get('tjm_max'),
        tjm_currency=raw.get('tjm_currency', 'EUR'),
        tjm_raw=raw.get('tjm_raw', ''),
        duration=raw.get('duration', '').strip(),
        start_date=raw.get('start_date', '').strip(),
        skills=raw.get('skills', []),
        seniority=raw.get('seniority', '').strip(),
        remote_ok=remote_ok,
        is_formation_jury=is_fj,
        formation_type=fj_type,
        formation_organisme=fj_org or raw.get('formation_organisme', ''),
        formation_subjects=raw.get('formation_subjects', []),
        formation_format=raw.get('formation_format', '').strip(),
        formation_duration_days=raw.get('formation_duration_days'),
        formation_tjm_per_candidate=raw.get('formation_tjm_per_candidate'),
        raw_payload=json.dumps(raw.get('raw_payload', raw), ensure_ascii=False)
    )

    return offer


def is_relevant(offer: JobOffer, target_keywords: List[str], exclude_keywords: List[str]) -> bool:
    """Filtre pertinence post-normalisation"""
    if not offer.title or not offer.url:
        return False

    # Exclusions contrat
    if offer.contract_type == "excluded":
        return False

    full_text = f"{offer.title} {offer.description_clean}".lower()

    # Mots-cles exclus
    for kw in exclude_keywords:
        if kw.lower() in full_text:
            return False

    # Au moins un mot-cle cible
    for kw in target_keywords:
        if kw.lower() in full_text:
            return True

    return False