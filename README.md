# MissionRadar Free 🎯

**Veille missions freelance temps-réel + matching CV intelligent — 100% gratuit**

> Architecture serverless sur GitHub Actions + Ollama local + Groq Cloud (LLM Judge) + SQLite + sqlite-vec

---

## 🎯 Objectif

Recevoir **par email** (temps-réel + digest quotidien) les missions freelance qui matchent **ton profil** :
- ✅ Compétences techniques (Oracle, PL/SQL, Informatica, BA/Data, etc.)
- ✅ TJM dans ta fourchette
- ✅ Lieu (Paris/IDF ≤90min, full remote France)
- ✅ Contrat freelance/portage uniquement
- ✅ Fraîcheur ≤ 72h
- 🎯 **Score d'adéquation %** + **analyse LLM** + **points forts/manquants** + **lien candidature direct**

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         MISSION RADAR FREE — FLUX                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  SOURCES (20+)                    GITHUB ACTIONS (Free Tier)               │
│  ┌─────────────┐                   ┌────────────────────────────────────┐  │
│  │ Collective  │                   │  INGEST (cron 15min)               │  │
│  │ Kicklox     │──┐                │  • Fetch toutes sources            │  │
│  │ Indeed API  │  │                │  • Normalize → JobOffer schema     │  │
│  │ Malt RSS    │  │                │  • Dedup (hash source+URL)         │  │
│  │ APEC RSS    │  ├──▶  SQLite    │  • Store missions.db               │  │
│  │ WTTJ RSS    │  │  + vec         └──────────────┬────────────────────┘  │
│  │ LesJeudis   │  │                       │                              │
│  │ + 15 RSS    │  │                       ▼                              │
│  │ Google      │  │  ┌────────────────────────────────────┐              │
│  │ Alerts/Gmail│──┤  │  ENRICH (Ollama local)             │              │
│  │ RSSHub      │  │  │  • Skills extraction (qwen2.5:7b)  │              │
│  └─────────────┘  │  │  • TJM, Lieu, Contrat, Date        │              │
│                   │  │  • Embeddings (nomic-embed-text)   │              │
│                   │  └──────────────┬────────────────────┘              │
│                                   │                                    │
│                                   ▼                                    │
│                    ┌────────────────────────────────────┐              │
│                    │  MATCH (Groq Llama-3.1-70B)        │              │
│                    │  • Hard filters (freelance, lieu,  │              │
│                    │    fraîcheur, vigilances)          │              │
│                    │  • Skills Jaccard (30%)            │              │
│                    │  • Cosine similarity CV/Offre (30%)│              │
│                    │  • LLM Judge reasoning (40%)       │              │
│                    │  • Score final 0-100 + verdict     │              │
│                    └──────────────┬────────────────────┘              │
│                                   │                                    │
│                    ┌──────────────┴──────────────┐                     │
│                    ▼                             ▼                     │
│           EMAIL ALERTE (Resend)          DAILY DIGEST (08:00)         │
│           Score ≥ 70 (immédiat)          Score ≥ 55 (tableau)         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 💰 Coût = 0€ / mois

| Composant | Free Tier | Limite |
|-----------|-----------|--------|
| **GitHub Actions** | Public repo | 2000 min/mois |
| **Groq Cloud** | Llama-3.1-70B | 14 400 req/jour |
| **Ollama** | Local sur runner | CPU/RAM inclus |
| **Resend** | Email API | 3000 emails/mois |
| **Collective/Kicklox/Indeed/APEC/Malt/WTTJ/...** | APIs/RSS | Gratuites |
| **Google Alerts + Gmail** | Alertes + API | Gratuit |
| **SQLite + sqlite-vec** | Local file | Illimité |
| **Healthchecks.io** | Monitoring | 20 checks gratuits |

---

## 🚀 Démarrage Rapide

### 1. Fork ce repo (public pour Actions gratuits)
```bash
# Sur GitHub : Fork → ton compte → repo public
```

### 2. Ajouter les Secrets GitHub
`Settings > Secrets and variables > Actions > New repository secret`

| Secret | Requis | Comment obtenir |
|--------|--------|-----------------|
| `GROQ_API_KEY` | ✅ | https://console.groq.com (gratuit) |
| `RESEND_API_KEY` | ✅ | https://resend.com (3000/mois gratuit) |
| `GMAIL_CLIENT_ID` | ✅ | Google Cloud Console → OAuth 2.0 Client ID |
| `GMAIL_CLIENT_SECRET` | ✅ | Google Cloud Console → OAuth 2.0 Client Secret |
| `GMAIL_REFRESH_TOKEN` | ✅ | Générer via `scripts/get_gmail_refresh_token.py` (local) |
| `INDEED_PUBLISHER_ID` | ⚠️ | https://ads.indeed.com/publisher (gratuit) |
| `TECHMEUP_API_KEY` | ⚠️ | Demander sur techmeup.io |
| `SLACK_WEBHOOK_URL` | ❌ | Slack Incoming Webhook (optionnel) |
| `HEALTHCHECKS_IO_KEY` | ❌ | https://healthchecks.io (optionnel) |
| `RSSHUB_URL` | ❌ | Si tu déploies RSSHub (optionnel) |

### 3. Configurer Google Alerts (couvre TOUT)
Créer 4 alertes sur https://google.com/alerts avec ces requêtes, livrées vers ton Gmail, label **"Veille Missions"** :

```
# Alerte 1 - Missions Core
(site:linkedin.com/jobs OR site:welcometothejungle.com OR site:malt.com OR site:comet.co OR site:collective.work OR site:kicklox.com OR site:freelance.com OR site:free-work.com OR site:apec.fr OR site:404works.com OR site:lesjeudis.com OR site:techmeup.io OR site:welovedevs.com OR site:codeur.com OR site:hopwork.com OR site:octopus.com) ("freelance" OR "indépendant" OR "portage" OR "mission") ("Oracle" OR "PL/SQL" OR "Informatica" OR "Business Analyst" OR "Data" OR "Architecte" OR "Chef de projet")

# Alerte 2 - Formation/Jury
(site:dawan.fr OR site:ouicoding.fr OR site:afpa.fr OR site:cci.fr OR site:greta.fr OR site:certifopac.fr OR site:francecompetences.fr OR site:linkedin.com OR site:welcometothejungle.com OR site:apec.fr) ("formateur" OR "vacataire" OR "jury" OR "titre professionnel" OR "RNCP" OR "soutenance") ("Oracle" OR "Data" OR "Business Analyst" OR "Gestion de projet")

# Alerte 3 - Entreprises directes
(site:careers.*.fr OR site:jobs.*.fr OR site:recrutement.*.fr OR site:linkedin.com/company/*/jobs) ("freelance" OR "mission") ("Oracle" OR "Informatica" OR "Data" OR "Architecte")

# Alerte 4 - Sites niche tech
(site:lesjeudis.com OR site:techmeup.io OR site:welovedevs.com OR site:codeur.com OR site:hopwork.com OR site:octopus.com OR site:freelance-info.fr OR site:404works.com) ("freelance" OR "mission") ("Oracle" OR "Informatica" OR "Data")
```

**Fréquence** : "Dès que possible" → Temps réel  
**Filtre Gmail** : `from:googlealerts-noreply@google.com` → `Appliquer le label: Veille Missions`

### 4. Ton Profil + CV
```bash
# Copier le template
cp config/profile.json.example config/profile.json

# Remplir config/profile.json avec tes infos
# Créer data/cv.txt avec ton CV complet en texte brut
```

### 5. Déployer
```bash
git add .
git commit -m "feat: initial MissionRadar Free setup"
git push origin main
```

### 6. Lancer le premier run
- GitHub > Actions > **Ingest Sources** > `Run workflow`
- Puis **Enrich Offers** > `Run workflow`
- Puis **Match & Alert** > `Run workflow`
- Vérifier emails reçus ✅

---

## 📁 Structure du Projet

```
mission-radar-free/
├── .github/workflows/       # 5 workflows GitHub Actions
├── config/
│   ├── sources.yaml         # 25+ sources configurables
│   ├── profile.json.example # Template profil utilisateur
│   └── ollama_models.yaml   # Modèles à puller
├── data/                    # Gitignored (DB, embeddings, CV)
├── scripts/
│   ├── init_db.py           # Init SQLite + sqlite-vec
│   ├── compute_cv_embedding.py
│   └── get_gmail_refresh_token.py
├── src/
│   ├── config.py            # Config loader
│   ├── ingest/              # Ingestion multi-sources
│   ├── enrich/              # Enrichissement Ollama
│   ├── match/               # Matching Engine (Groq)
│   ├── notify/              # Notifications (Resend/Slack)
│   └── monitoring/          # Healthchecks
├── requirements.txt
├── pyproject.toml
└── README.md
```

---

## ⚙️ Workflows GitHub Actions

| Workflow | Trigger | Description |
|----------|---------|-------------|
| `ingest.yml` | Cron `*/15 * * * *` | Fetch toutes sources → normalize → dedup → store |
| `enrich.yml` | After ingest success | Ollama extraction + embeddings |
| `match.yml` | After enrich success | Hard filters + Jaccard + Cosine + Groq Judge → alerts |
| `daily-digest.yml` | Cron `0 8 * * *` | Email résumé score ≥ 55 |
| `healthcheck.yml` | Cron `0 * * * *` | Ping sources + Healthchecks.io |

---

## 🔧 Personnalisation

### Ajouter une source
1. Créer module dans `src/ingest/sources/ma_source.py`
2. Ajouter entrée dans `config/sources.yaml`
3. Respecter interface : `fetch(params) -> List[JobOffer]`

### Modifier seuils matching
Éditer `config/profile.json` → section `matching.thresholds` et `matching.weights`

### Changer modèle Ollama
Éditer `config/ollama_models.yaml` → `pull_order` et `models`

---

## 📊 Monitoring

- **GitHub Actions logs** : Détails chaque run
- **Healthchecks.io** : Alerte si source down (email/Telegram)
- **Resend dashboard** : Délivrabilité emails

---

## 🤝 Contribution

1. Fork → branche feature → PR
2. Tests : `pytest` (à venir)
3. Lint : `ruff check . && ruff format .`

---

## 📄 Licence

MIT — Libre d'utilisation, modification, distribution.

---

## 🙏 Remerciements

- **Groq** pour l'API LLM gratuite ultra-rapide
- **Ollama** pour l'inférence locale simple
- **sqlite-vec** pour la vectorisation SQLite native
- **Resend** pour l'email API développeur-friendly
- **Collective.work, Kicklox, Indeed, APEC, Malt, WTTJ...** pour les APIs/RSS ouverts

---

**Prêt à recevoir tes premières missions matchées ?** 🚀

1. Fork → Secrets → Google Alerts → Profil → Push → **Premier email dans 15 min !**