# MissionRadar Free  --  Prompts Ollama pour Enrichissement
# Prompts structures pour extraction JSON depuis offres brutes

import json
from typing import Dict, Any, List

# Competences cibles normalisees (reference)
TARGET_SKILLS = [
    "Oracle", "PL/SQL", "SQL", "Informatica", "PowerCenter", "IDMC", "IICS",
    "Business Analysis", "AMOA", "Product Owner", "Data Product", "Data Analyst",
    "Data Engineer", "Data Governance", "Data Quality", "ETL", "ELT", "Talend",
    "Power BI", "BIRT", "Reporting", "PostgreSQL", "MySQL", "Sybase", "SQL Server",
    "T-SQL", "DBA", "Administration", "Tuning", "Modelisation", "Merise", "UML",
    "Power AMC", "Oracle Designer", "Recueil De Besoin", "Gestion De Projet",
    "Pilotage", "Agile", "Scrum", "Data Management", "Gouvernance", "Qualite",
    "Python", "Java", "JavaScript", "React", "Angular", "Node.js", "Spring",
    "Django", "Flask", "API", "Microservices", "Kubernetes", "Docker",
    "AWS", "Azure", "GCP", "Cloud", "DevOps", "CI/CD", "Git", "Linux"
]

# ============================================================
# PROMPT 1: EXTRACTION COMPETENCES
# ============================================================
SKILLS_EXTRACTION_PROMPT = f"""Tu es un expert extraction de competences techniques pour offres freelance Data/BI/Oracle.

CHAMPS A EXTRAIRE:
- skills: liste de competences techniques detectees (normalisees en PascalCase)

COMPETENCES DE REFERENCE (utilise ces termes exacts):
{', '.join(TARGET_SKILLS)}

CONTEXTE OFFRE:
Titre: {{title}}
Description: {{description}}

REGLES:
1. Extrais UNIQUEMENT les competences presentes explicitement dans le texte
2. Normalise en PascalCase: "pl/sql" -> "PL/SQL", "power bi" -> "Power BI", "etl/elt" -> "ETL, ELT"
3. Inclus les synonymes: "business analyst" -> "Business Analysis", "amoa" -> "AMOA"
4. Max 20 competences, triees par pertinence
5. Si aucune: []

REPONSE JSON:
{{
  "skills": ["Competence1", "Competence2", ...]
}}"""

# ============================================================
# PROMPT 2: EXTRACTION TJM
# ============================================================
TJM_EXTRACTION_PROMPT = """Tu es un expert extraction de remuneration (TJM) pour missions freelance.

CHAMPS A EXTRAIRE:
- tjm_min: nombre entier (minimum €/jour) ou null
- tjm_max: nombre entier (maximum €/jour) ou null
- tjm_raw: string brute trouvee (ex: "500-600€/jour", "500€/j", "450 a 550 euros par jour")
- currency: "EUR" (par defaut)

CONTEXTE OFFRE:
Titre: {title}
Description: {description}

REGLES:
1. Cherche patterns: "X€/jour", "X € par jour", "X-X€", "X a Y euros", "TJM", "taux journalier", "daily rate"
2. Si fourchette: min/max. Si valeur unique: min=max=valeur
3. Ignore salaires annuels (ex: "50k€/an") sauf si conversion evidente
4. Si TJM non mentionne: null, null, ""
5. Nettoie: retire espaces, "€", "EUR", "euros", "/jour", "par jour"

REPONSE JSON:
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

CHAMPS A EXTRAIRE:
- city: ville normalisee (ex: "Paris", "Boulogne-Billancourt", "Lyon") ou ""
- department: departement 2 chiffres (ex: "75", "92", "69") ou ""
- region: region normalisee (ex: "Ile-de-France", "Auvergne-Rhone-Alpes") ou ""
- remote_policy: "full_remote", "hybrid", "onsite", "unknown"
- max_commute_min: entier (minutes max trajet si hybride) ou null

CONTEXTE OFFRE:
Titre: {title}
Description: {description}
Localisation brute: {location_raw}

REGLES:
1. Ville: extrait depuis "Paris", "Boulogne", "La Defense", "Remote", "Teletravail", etc.
2. Departement: deduit de la ville (75=Paris, 92=Hauts-de-Seine, 93=Seine-Saint-Denis, 94=Val-de-Marne, 78=Yvelines, 91=Essonne, 77=Seine-et-Marne, 95=Val-d'Oise)
3. Region: deduite du departement
4. Remote policy:
   - "full_remote" si: "full remote", "100% remote", "teletravail integral", "remote france", "anywhere in france"
   - "hybrid" si: "hybride", "X jours sur site", "partial remote", "teletravail partiel"
   - "onsite" si: "presentiel", "sur site", "on site", "bureau"
   - "unknown" sinon
5. Max commute: si hybride, extrait "X min", "X minutes", "moins de X min" depuis texte

REPONSE JSON:
{
  "city": "Paris",
  "department": "75",
  "region": "Ile-de-France",
  "remote_policy": "hybrid",
  "max_commute_min": 45
}"""

# ============================================================
# PROMPT 4: EXTRACTION CONTRAT
# ============================================================
CONTRACT_EXTRACTION_PROMPT = """Tu es un expert classification de type de contrat pour missions freelance.

CHAMPS A EXTRAIRE:
- contract_type: "freelance", "portage", "cdi", "cdd", "stage", "alternance", "unknown"
- is_formation_jury: 0 ou 1
- formation_type: "formateur", "jury", "vacataire", "intervenant", ""
- formation_organisme: string (ex: "DAWAN", "AFPA", "OUICODING") ou ""

CONTEXTE OFFRE:
Titre: {title}
Description: {description}

REGLES CONTRAT:
1. "freelance" si: freelance, independant, mission, contractor, auto-entrepreneur
2. "portage" si: portage salarial, portage
3. "cdi"/"cdd"/"stage"/"alternance" si explicite ET pas freelance/portage
4. Priorite: freelance/portage > salarie si les deux mentionnes
5. "unknown" si pas clair

REGLES FORMATION/JURY:
1. is_formation_jury=1 si: formateur, enseignant, vacataire, jury, titre professionnel, RNCP, certification, soutenance, evaluateur, correcteur, membre de jury
2. formation_type: "jury" si jury/titre professionnel/RNCP/soutenance, sinon "formateur"
3. formation_organisme: DAWAN, OUICODING, AFPA, CCI, GRETA, Certifopac, France Competences, ecole, CFA, universite, institut

REPONSE JSON:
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

CHAMPS A EXTRAIRE:
- publication_date: ISO 8601 (YYYY-MM-DDTHH:MM:SSZ) ou ""
- confidence: "high", "medium", "low"

CONTEXTE OFFRE:
Titre: {title}
Description: {description}
Date brute source: {raw_date}

REGLES:
1. Cherche: "Publie le", "Publiee le", "Poste le", "Mis en ligne le", "Date de publication"
2. Formats: "09/12/2024", "09-12-2024", "9 dec 2024", "9 decembre 2024", "2024-12-09"
3. Si heure presente: l'inclure. Sinon: 00:00:00
4. Timezone:假设 Europe/Paris (UTC+1/UTC+2)
5. Si date brute source fiable: l'utiliser
6. Si multiple dates: prendre la plus ancienne (publication originale)
7. Si aucune date: "", confidence: "low"

REPONSE JSON:
{
  "publication_date": "2024-12-09T10:30:00Z",
  "confidence": "high"
}"""

# ============================================================
# PROMPT 6: EXTRACTION DUREE / DEMARRAGE
# ============================================================
DURATION_START_PROMPT = """Tu es un expert extraction duree et date de demarrage mission.

CHAMPS A EXTRAIRE:
- duration: string normalisee (ex: "6 mois", "3 mois renouvelable", "Mission longue") ou ""
- start_date: ISO 8601 date only (YYYY-MM-DD) ou "ASAP" ou ""

CONTEXTE OFFRE:
Titre: {title}
Description: {description}

REGLES DUREE:
1. Cherche: "duree", "mission de", "pour", "mois", "semaines", "annee"
2. Normalise: "6 mois" -> "6 mois", "3 mois renouvelable" -> "3 mois renouvelable"
3. Si CDI/permanent: ""

REGLES DEMARRAGE:
1. Cherche: "demarrage", "disponibilite", "debut", "start", "asap", "immediat"
2. "ASAP" si: asap, immediat, des que possible, tout de suite
3. Date precise: normaliser en YYYY-MM-DD
4. Si non mentionne: ""

REPONSE JSON:
{
  "duration": "6 mois renouvelable",
  "start_date": "ASAP"
}"""

# ============================================================
# PROMPT 7: ENRICHISSEMENT COMPLET (UN SEUL APPEL)
# ============================================================
FULL_ENRICHMENT_PROMPT = f"""Tu es un expert enrichissement d'offres freelance tech pour matching CV.

EXTRAITS A RETOURNER (JSON uniquement):
{{
  "skills": ["Competence1", "Competence2", ...],  // max 20, depuis: {', '.join(TARGET_SKILLS[:30])}...
  "tjm_min": 500,
  "tjm_max": 650,
  "tjm_raw": "500-650€/jour",
  "city": "Paris",
  "department": "75",
  "region": "Ile-de-France",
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

REGLES GLOBALES:
- Skills: normalise PascalCase, max 20, depuis liste reference
- TJM: patterns €/jour, fourchette ou valeur unique
- Localisation: ville->dept->region, remote policy fine
- Contrat: freelance/portage prioritaire sur salarie
- Formation/Jury: detecte formateur, jury, vacataire, organisme connu
- Date: ISO 8601, timezone Europe/Paris
- Seniority: junior/confirme/senior/expert depuis "X ans", "senior", "lead", "expert"
- Si info absente: null ou "" selon type
- Confiance globale: high/medium/low

REPONSE: JSON UNIQUEMENT, PAS DE MARKDOWN, PAS DE COMMENTAIRE"""

# Schemas JSON pour validation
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