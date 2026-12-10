# MissionRadar Free — Prompts Ollama pour Enrichissement
# Prompts structurés pour extraction JSON depuis offres brutes

import json
from typing import Dict, Any, List

# Compétences cibles normalisées (référence)
TARGET_SKILLS = [
    "Oracle", "PL/SQL", "SQL", "Informatica", "PowerCenter", "IDMC", "IICS",
    "Business Analysis", "AMOA", "Product Owner", "Data Product", "Data Analyst",
    "Data Engineer", "Data Governance", "Data Quality", "ETL", "ELT", "Talend",
    "Power BI", "BIRT", "Reporting", "PostgreSQL", "MySQL", "Sybase", "SQL Server",
    "T-SQL", "DBA", "Administration", "Tuning", "Modélisation", "Merise", "UML",
    "Power AMC", "Oracle Designer", "Recueil De Besoin", "Gestion De Projet",
    "Pilotage", "Agile", "Scrum", "Data Management", "Gouvernance", "Qualité",
    "Python", "Java", "JavaScript", "React", "Angular", "Node.js", "Spring",
    "Django", "Flask", "API", "Microservices", "Kubernetes", "Docker",
    "AWS", "Azure", "GCP", "Cloud", "DevOps", "CI/CD", "Git", "Linux"
]

# ============================================================
# PROMPT 1: EXTRACTION COMPÉTENCES
# ============================================================
SKILLS_EXTRACTION_PROMPT = f"""Tu es un expert extraction de compétences techniques pour offres freelance Data/BI/Oracle.

CHAMPS À EXTRAIRE:
- skills: liste de compétences techniques détectées (normalisées en PascalCase)

COMPÉTENCES DE RÉFÉRENCE (utilise ces termes exacts):
{', '.join(TARGET_SKILLS)}

CONTEXTE OFFRE:
Titre: {{title}}
Description: {{description}}

RÈGLES:
1. Extrais UNIQUEMENT les compétences présentes explicitement dans le texte
2. Normalise en PascalCase: "pl/sql" → "PL/SQL", "power bi" → "Power BI", "etl/elt" → "ETL, ELT"
3. Inclus les synonymes: "business analyst" → "Business Analysis", "amoa" → "AMOA"
4. Max 20 compétences, triées par pertinence
5. Si aucune: []

RÉPONSE JSON:
{{
  "skills": ["Competence1", "Competence2", ...]
}}"""

# ============================================================
# PROMPT 2: EXTRACTION TJM
# ============================================================
TJM_EXTRACTION_PROMPT = """Tu es un expert extraction de rémunération (TJM) pour missions freelance.

CHAMPS À EXTRAIRE:
- tjm_min: nombre entier (minimum €/jour) ou null
- tjm_max: nombre entier (maximum €/jour) ou null
- tjm_raw: string brute trouvée (ex: "500-600€/jour", "500€/j", "450 à 550 euros par jour")
- currency: "EUR" (par défaut)

CONTEXTE OFFRE:
Titre: {title}
Description: {description}

RÈGLES:
1. Cherche patterns: "X€/jour", "X € par jour", "X-X€", "X à Y euros", "TJM", "taux journalier", "daily rate"
2. Si fourchette: min/max. Si valeur unique: min=max=valeur
3. Ignore salaires annuels (ex: "50k€/an") sauf si conversion évidente
4. Si TJM non mentionné: null, null, ""
5. Nettoie: retire espaces, "€", "EUR", "euros", "/jour", "par jour"

RÉPONSE JSON:
{
  "tjm_min": 500,
  "tjm_max": 650,
  "tjm_raw": "500-650€/jour",
  "currency": "EUR"
}"""

# ============================================================
# PROMPT 3: EXTRACTION LOCALISATION
# ============================================================
LOCATION_EXTRACTION_PROMPT = """Tu es un expert extraction de localisation pour missions freelance France.

CHAMPS À EXTRAIRE:
- city: ville normalisée (ex: "Paris", "Boulogne-Billancourt", "Lyon") ou ""
- department: département 2 chiffres (ex: "75", "92", "69") ou ""
- region: région normalisée (ex: "Île-de-France", "Auvergne-Rhône-Alpes") ou ""
- remote_policy: "full_remote", "hybrid", "onsite", "unknown"
- max_commute_min: entier (minutes max trajet si hybride) ou null

CONTEXTE OFFRE:
Titre: {title}
Description: {description}
Localisation brute: {location_raw}

RÈGLES:
1. Ville: extrait depuis "Paris", "Boulogne", "La Défense", "Remote", "Télétravail", etc.
2. Département: déduit de la ville (75=Paris, 92=Hauts-de-Seine, 93=Seine-Saint-Denis, 94=Val-de-Marne, 78=Yvelines, 91=Essonne, 77=Seine-et-Marne, 95=Val-d'Oise)
3. Région: déduite du département
4. Remote policy:
   - "full_remote" si: "full remote", "100% remote", "télétravail intégral", "remote france", "anywhere in france"
   - "hybrid" si: "hybride", "X jours sur site", "partial remote", "télétravail partiel"
   - "onsite" si: "présentiel", "sur site", "on site", "bureau"
   - "unknown" sinon
5. Max commute: si hybride, extrait "X min", "X minutes", "moins de X min" depuis texte

RÉPONSE JSON:
{
  "city": "Paris",
  "department": "75",
  "region": "Île-de-France",
  "remote_policy": "hybrid",
  "max_commute_min": 45
}"""

# ============================================================
# PROMPT 4: EXTRACTION CONTRAT
# ============================================================
CONTRACT_EXTRACTION_PROMPT = """Tu es un expert classification de type de contrat pour missions freelance.

CHAMPS À EXTRAIRE:
- contract_type: "freelance", "portage", "cdi", "cdd", "stage", "alternance", "unknown"
- is_formation_jury: 0 ou 1
- formation_type: "formateur", "jury", "vacataire", "intervenant", ""
- formation_organisme: string (ex: "DAWAN", "AFPA", "OUICODING") ou ""

CONTEXTE OFFRE:
Titre: {title}
Description: {description}

RÈGLES CONTRAT:
1. "freelance" si: freelance, indépendant, mission, contractor, auto-entrepreneur
2. "portage" si: portage salarial, portage
3. "cdi"/"cdd"/"stage"/"alternance" si explicite ET pas freelance/portage
4. Priorité: freelance/portage > salarie si les deux mentionnés
5. "unknown" si pas clair

RÈGLES FORMATION/JURY:
1. is_formation_jury=1 si: formateur, enseignant, vacataire, jury, titre professionnel, RNCP, certification, soutenance, évaluateur, correcteur, membre de jury
2. formation_type: "jury" si jury/titre professionnel/RNCP/soutenance, sinon "formateur"
3. formation_organisme: DAWAN, OUICODING, AFPA, CCI, GRETA, Certifopac, France Compétences, école, CFA, université, institut

RÉPONSE JSON:
{
  "contract_type": "freelance",
  "is_formation_jury": 0,
  "formation_type": "",
  "formation_organisme": ""
}"""

# ============================================================
# PROMPT 5: EXTRACTION DATE PUBLICATION
# ============================================================
DATE_EXTRACTION_PROMPT = """Tu es un expert extraction de date de publication pour offres d'emploi.

CHAMPS À EXTRAIRE:
- publication_date: ISO 8601 (YYYY-MM-DDTHH:MM:SSZ) ou ""
- confidence: "high", "medium", "low"

CONTEXTE OFFRE:
Titre: {title}
Description: {description}
Date brute source: {raw_date}

RÈGLES:
1. Cherche: "Publié le", "Publiée le", "Posté le", "Mis en ligne le", "Date de publication"
2. Formats: "09/12/2024", "09-12-2024", "9 déc 2024", "9 décembre 2024", "2024-12-09"
3. Si heure présente: l'inclure. Sinon: 00:00:00
4. Timezone:假设 Europe/Paris (UTC+1/UTC+2)
5. Si date brute source fiable: l'utiliser
6. Si multiple dates: prendre la plus ancienne (publication originale)
7. Si aucune date: "", confidence: "low"

RÉPONSE JSON:
{
  "publication_date": "2024-12-09T10:30:00Z",
  "confidence": "high"
}"""

# ============================================================
# PROMPT 6: EXTRACTION DURÉE / DÉMARRAGE
# ============================================================
DURATION_START_PROMPT = """Tu es un expert extraction durée et date de démarrage mission.

CHAMPS À EXTRAIRE:
- duration: string normalisée (ex: "6 mois", "3 mois renouvelable", "Mission longue") ou ""
- start_date: ISO 8601 date only (YYYY-MM-DD) ou "ASAP" ou ""

CONTEXTE OFFRE:
Titre: {title}
Description: {description}

RÈGLES DURÉE:
1. Cherche: "durée", "mission de", "pour", "mois", "semaines", "année"
2. Normalise: "6 mois" → "6 mois", "3 mois renouvelable" → "3 mois renouvelable"
3. Si CDI/permanent: ""

RÈGLES DÉMARRAGE:
1. Cherche: "démarrage", "disponibilité", "début", "start", "asap", "immédiat"
2. "ASAP" si: asap, immédiat, dès que possible, tout de suite
3. Date précise: normaliser en YYYY-MM-DD
4. Si non mentionné: ""

RÉPONSE JSON:
{
  "duration": "6 mois renouvelable",
  "start_date": "ASAP"
}"""

# ============================================================
# PROMPT 7: ENRICHISSEMENT COMPLET (UN SEUL APPEL)
# ============================================================
FULL_ENRICHMENT_PROMPT = f"""Tu es un expert enrichissement d'offres freelance tech pour matching CV.

EXTRAITS À RETOURNER (JSON uniquement):
{{
  "skills": ["Competence1", "Competence2", ...],  // max 20, depuis: {', '.join(TARGET_SKILLS[:30])}...
  "tjm_min": 500,
  "tjm_max": 650,
  "tjm_raw": "500-650€/jour",
  "city": "Paris",
  "department": "75",
  "region": "Île-de-France",
  "remote_policy": "hybrid",
  "max_commute_min": 45,
  "contract_type": "freelance",
  "is_formation_jury": 0,
  "formation_type": "",
  "formation_organisme": "",
  "publication_date": "2024-12-09T10:30:00Z",
  "duration": "6 mois",
  "start_date": "ASAP",
  "seniority": "senior"
}}

CONTEXTE:
Titre: {{title}}
Description: {{description}}
Localisation brute: {{location_raw}}
Date brute: {{raw_date}}

RÈGLES GLOBALES:
- Skills: normalise PascalCase, max 20, depuis liste référence
- TJM: patterns €/jour, fourchette ou valeur unique
- Localisation: ville→dépt→région, remote policy fine
- Contrat: freelance/portage prioritaire sur salarie
- Formation/Jury: détecte formateur, jury, vacataire, organisme connu
- Date: ISO 8601, timezone Europe/Paris
- Seniority: junior/confirmé/senior/expert depuis "X ans", "senior", "lead", "expert"
- Si info absente: null ou "" selon type
- Confiance globale: high/medium/low

RÉPONSE: JSON UNIQUEMENT, PAS DE MARKDOWN, PAS DE COMMENTAIRE"""

# Schémas JSON pour validation
SKILLS_SCHEMA = {
    "type": "object",
    "properties": {
        "skills": {"type": "array", "items": {"type": "string"}}
    },
    "required": ["skills"]
}

TJM_SCHEMA = {
    "type": "object",
    "properties": {
        "tjm_min": {"type": ["integer", "null"]},
        "tjm_max": {"type": ["integer", "null"]},
        "tjm_raw": {"type": "string"},
        "currency": {"type": "string", "enum": ["EUR"]}
    },
    "required": ["tjm_min", "tjm_max", "tjm_raw", "currency"]
}

LOCATION_SCHEMA = {
    "type": "object",
    "properties": {
        "city": {"type": "string"},
        "department": {"type": "string"},
        "region": {"type": "string"},
        "remote_policy": {"type": "string", "enum": ["full_remote", "hybrid", "onsite", "unknown"]},
        "max_commute_min": {"type": ["integer", "null"]}
    },
    "required": ["city", "department", "region", "remote_policy", "max_commute_min"]
}

CONTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "contract_type": {"type": "string", "enum": ["freelance", "portage", "cdi", "cdd", "stage", "alternance", "unknown"]},
        "is_formation_jury": {"type": "integer", "enum": [0, 1]},
        "formation_type": {"type": "string"},
        "formation_organisme": {"type": "string"}
    },
    "required": ["contract_type", "is_formation_jury", "formation_type", "formation_organisme"]
}

FULL_SCHEMA = {
    "type": "object",
    "properties": {
        "skills": {"type": "array", "items": {"type": "string"}},
        "tjm_min": {"type": ["integer", "null"]},
        "tjm_max": {"type": ["integer", "null"]},
        "tjm_raw": {"type": "string"},
        "city": {"type": "string"},
        "department": {"type": "string"},
        "region": {"type": "string"},
        "remote_policy": {"type": "string", "enum": ["full_remote", "hybrid", "onsite", "unknown"]},
        "max_commute_min": {"type": ["integer", "null"]},
        "contract_type": {"type": "string", "enum": ["freelance", "portage", "cdi", "cdd", "stage", "alternance", "unknown"]},
        "is_formation_jury": {"type": "integer", "enum": [0, 1]},
        "formation_type": {"type": "string"},
        "formation_organisme": {"type": "string"},
        "publication_date": {"type": "string"},
        "duration": {"type": "string"},
        "start_date": {"type": "string"},
        "seniority": {"type": "string"}
    },
    "required": ["skills", "tjm_min", "tjm_max", "tjm_raw", "city", "department", "region", "remote_policy", "max_commute_min", "contract_type", "is_formation_jury", "formation_type", "formation_organisme", "publication_date", "duration", "start_date", "seniority"]
}