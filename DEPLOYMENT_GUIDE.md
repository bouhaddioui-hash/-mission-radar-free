# MissionRadar Free — Guide de Déploiement Complet

## 🚀 Déploiement Étape par Étape

### 1. Préparation Repository GitHub

```bash
# 1. Créer un NOUVEAU repo PUBLIC sur GitHub (nom: mission-radar-free)
# 2. Cloner localement
git clone https://github.com/VOTRE_USER/mission-radar-free.git
cd mission-radar-free

# 3. Copier TOUS les fichiers créés ici dans le repo
# (structure complète: .github/, config/, src/, scripts/, etc.)

# 4. Premier commit
git add .
git commit -m "feat: MissionRadar Free initial setup"
git push origin main
```

### 2. Configuration GitHub Secrets

Allez dans **Settings > Secrets and variables > Actions > New repository secret** :

| Secret | Requis | Comment obtenir |
|--------|--------|-----------------|
| `GROQ_API_KEY` | ✅ | https://console.groq.com → Create API Key (gratuit) |
| `RESEND_API_KEY` | ✅ | https://resend.com → API Keys (3000/mois gratuit) |
| `GMAIL_CLIENT_ID` | ✅ | Voir étape 3 |
| `GMAIL_CLIENT_SECRET` | ✅ | Voir étape 3 |
| `GMAIL_REFRESH_TOKEN` | ✅ | Voir étape 3 |
| `INDEED_PUBLISHER_ID` | ⚠️ | https://ads.indeed.com/publisher (gratuit 25k/mois) |
| `TECHMEUP_API_KEY` | ⚠️ | Demander sur techmeup.io/contact |
| `SLACK_WEBHOOK_URL` | ❌ | Slack App > Incoming Webhooks (optionnel) |
| `HEALTHCHECKS_IO_KEY` | ❌ | https://healthchecks.io > Add Check (optionnel) |
| `RSSHUB_URL` | ❌ | Si vous déployez RSSHub (optionnel) |

### 3. Générer Credentials Gmail (UNE SEULE FOIS, EN LOCAL)

```bash
# 1. Google Cloud Console > APIs & Services > Credentials
#    - Créer "OAuth 2.0 Client ID" > Type: "Application de bureau"
#    - Télécharger JSON → sauver comme `credentials.json` à la racine du repo LOCAL

# 2. Activer Gmail API dans le projet

# 3. Exécuter le script
python scripts/get_gmail_refresh_token.py
# → Navigateur s'ouvre > Autoriser > Copier les 3 valeurs affichées

# 4. AJOUTER les 3 valeurs dans GitHub Secrets (étape 2)
# 5. SUPPRIMER credentials.json local (NE JAMAIS COMMITER)
rm credentials.json
```

### 4. Configurer Google Alerts (COUVERTURE TOTALE)

Allez sur https://google.com/alerts et créez **4 alertes** avec ces requêtes :

**Alerte 1 - Missions Core :**
```
(site:linkedin.com/jobs OR site:welcometothejungle.com OR site:malt.com OR site:comet.co OR site:collective.work OR site:kicklox.com OR site:freelance.com OR site:free-work.com OR site:apec.fr OR site:404works.com OR site:lesjeudis.com OR site:techmeup.io OR site:welovedevs.com OR site:codeur.com OR site:hopwork.com OR site:octopus.com) ("freelance" OR "indépendant" OR "portage" OR "mission") ("Oracle" OR "PL/SQL" OR "Informatica" OR "Business Analyst" OR "Data" OR "Architecte" OR "Chef de projet")
```

**Alerte 2 - Formation/Jury :**
```
(site:dawan.fr OR site:ouicoding.fr OR site:afpa.fr OR site:cci.fr OR site:greta.fr OR site:certifopac.fr OR site:francecompetences.fr OR site:linkedin.com OR site:welcometothejungle.com OR site:apec.fr) ("formateur" OR "vacataire" OR "jury" OR "titre professionnel" OR "RNCP" OR "soutenance") ("Oracle" OR "Data" OR "Business Analyst" OR "Gestion de projet")
```

**Alerte 3 - Entreprises Directes :**
```
(site:careers.*.fr OR site:jobs.*.fr OR site:recrutement.*.fr OR site:linkedin.com/company/*/jobs) ("freelance" OR "mission") ("Oracle" OR "Informatica" OR "Data" OR "Architecte")
```

**Alerte 4 - Sites Niche Tech :**
```
(site:lesjeudis.com OR site:techmeup.io OR site:welovedevs.com OR site:codeur.com OR site:hopwork.com OR site:octopus.com OR site:freelance-info.fr OR site:404works.com) ("freelance" OR "mission") ("Oracle" OR "Informatica" OR "Data")
```

**Paramètres :**
- Fréquence : **"Dès que possible"** (temps-réel)
- Sources : **Automatique**
- Langue : **Français**
- Région : **France**
- Nombre de résultats : **Tous les résultats**
- Livraison : **Votre Gmail**

**Filtre Gmail :**
- Recherche : `from:googlealerts-noreply@google.com`
- Créer filtre > **Appliquer le label : "Veille Missions"** (créer le label)
- Optionnel : "Ne pas mettre dans la boîte de réception"

### 5. Votre Profil + CV

```bash
# 1. Copier template
cp config/profile.json.example config/profile.json

# 2. Éditer config/profile.json avec VOS valeurs :
#    - identity: prénom, nom, email, téléphone, LinkedIn, ville
#    - cv.skills: VOS compétences (copier depuis votre CV)
#    - cv.expertise_level: VOS niveaux (expert/senior/confirmé/junior)
#    - preferences.tjm: min, target, max
#    - preferences.location: ville de base, villes acceptées, max_commute
#    - preferences.formation_jury: vos sujets/titres
#    - vigilances: vos exclusions métier
#    - notifications.email.recipient: VOTRE email destinataire

# 3. Créer data/cv.txt avec votre CV COMPLET en texte brut
#    (copier-coller depuis PDF/Word → texte brut)

# 4. Générer embedding CV (en local AVANT push)
#    Prérequis: Ollama installé localement + nomic-embed-text pullé
ollama pull nomic-embed-text
python scripts/compute_cv_embedding.py
# → Crée data/cv_embedding.npy

# 5. Commit + Push
git add config/profile.json data/cv.txt data/cv_embedding.npy
git commit -m "feat: add profile + cv embedding"
git push
```

### 6. (Optionnel) Déployer RSSHub pour LinkedIn

Si vous voulez LinkedIn temps-réel sans Google Alerts :

**Option A : Render Free Tier (750h/mois)**
1. Fork https://github.com/DIYgod/RSSHub
2. Render.com > New Web Service > Connect repo
3. Build: `npm install` / Start: `npm start`
4. Free tier : sleep après 15min inactivité (OK pour cron)
5. Notez l'URL (ex: `https://rsshub-votre-nom.onrender.com`)
6. Ajoutez `RSSHUB_URL` dans GitHub Secrets

**Option B : Railway (500h/mois)**
Similaire à Render.

**Option C : GitHub Actions (gratuit, cron)**
- Workflow dédié qui lance RSSHub en container, génère XML, stocke en artefact
- Plus complexe mais 0€ garanti

### 7. Lancer & Vérifier

```bash
# 1. GitHub > Actions > "Ingest Sources" > Run workflow
#    Attendre ~2-3 min → Vérifier logs : "X nouvelles offres"

# 2. GitHub > Actions > "Enrich Offers" > Run workflow
#    Attendre ~5-10 min (Ollama pull + extraction)
#    Logs : "Avec compétences: X/Y", "Avec TJM: X/Y"

# 3. GitHub > Actions > "Match & Alert" > Run workflow
#    Attendre ~1-2 min (Groq judging)
#    Logs : "Alertes immédiates: X", "Emails envoyés: X"

# 4. VÉRIFIER VOS EMAILS (inbox + spam)
#    Vous devriez recevoir :
#    - Alertes immédiates (score ≥ 70) : une par mission
#    - Digest quotidien (08:00) : tableau récapitulatif
```

### 8. Monitoring & Maintenance

| Action | Fréquence | Comment |
|--------|-----------|---------|
| Vérifier emails reçus | Quotidien | Inbox + spam |
| GitHub Actions logs | Hebdomadaire | Onglet Actions > Runs |
| Healthchecks.io | Temps-réel | Alertes email/Telegram si source down |
| Mettre à jour profil | Mensuel | `config/profile.json` > push |
| Nettoyage DB | Auto (90j) | `cleanup_old_offers()` dans store.py |

### 9. Personnalisation Courante

**Ajouter une source RSS :**
1. Trouver URL RSS avec filtres (mots-clés, contrat, lieu)
2. Ajouter dans `config/sources.yaml` sous section RSS
3. Push → Auto-détecté au prochain run

**Modifier seuils matching :**
Éditer `config/profile.json` → `matching.thresholds` et `matching.weights`

**Changer modèle Ollama :**
Éditer `config/ollama_models.yaml` → `pull_order` et `models`

### 10. Dépannage Courant

| Problème | Cause | Solution |
|----------|-------|----------|
| "Groq API key invalid" | Secret mal copié | Recréer secret GROQ_API_KEY |
| "Ollama connection refused" | Ollama pas prêt | Augmenter sleep dans enrich.yml |
| "Gmail auth failed" | Refresh token expiré | Régénérer via `scripts/get_gmail_refresh_token.py` |
| "sqlite-vec not found" | Extension manquante | GitHub Actions Ubuntu l'a préinstallé |
| 0 offres ingérées | Filtres trop stricts | Vérifier `target_keywords` dans sources.yaml |
| Emails non reçus | Spam / Resend config | Vérifier Resend dashboard + dossier spam |

### 11. Coûts Réels = 0€/mois

| Service | Free Tier | Votre usage estimé |
|---------|-----------|-------------------|
| GitHub Actions | 2000 min/mois (public) | ~500 min/mois |
| Groq Cloud | 14,400 req/jour | ~300 req/jour |
| Ollama | Local sur runner | Inclus |
| Resend | 3000 emails/mois | ~50-100/mois |
| APIs/RSS | Gratuites | Illimité |
| Healthchecks.io | 20 checks | 25 sources = 25 checks |

---

## 🎯 Résultat Final

**Chaque jour vous recevez :**
- 🔥 **Alertes immédiates** (email) pour missions score ≥ 70% → "Candidater MAINTENANT"
- 📊 **Digest 08:00** (email) tableau toutes missions score ≥ 55%
- 🎯 **Chaque alerte contient** : Score %, Titre, Entreprise, Lieu, TJM, Remote, Compétences ✅/⚠️, Analyse LLM, Lien direct candidature

**Vous êtes parmi les PREMIERS à postuler** grâce à :
- Google Alerts temps-réel (couvre TOUT le web indexé)
- Ingestion toutes les 15 min
- Matching intelligent CV vs Offre
- Notification instantanée

---

## 📞 Support

- **Issues GitHub** : Bugs, demandes de fonctionnalités
- **Logs Actions** : Debugging principal
- **Healthchecks.io** : Alertes sources down

**Bonnes missions ! 🚀**