# MissionRadar Free  --  Templates Email HTML Responsive
# Alertes immediates + Digest quotidien

from typing import Dict, Any, List
from datetime import datetime


# Couleurs par verdict
VERDICT_COLORS = {
    "TRES_FORT": {"bg": "#064e3b", "border": "#10b981", "badge_bg": "#d1fae5", "badge_text": "#065f46"},
    "FORT": {"bg": "#14532d", "border": "#22c55e", "badge_bg": "#dcfce7", "badge_text": "#166534"},
    "MOYEN": {"bg": "#78350f", "border": "#f59e0b", "badge_bg": "#fef3c7", "badge_text": "#92400e"},
    "FAIBLE": {"bg": "#7f1d1d", "border": "#ef4444", "badge_bg": "#fee2e2", "badge_text": "#991b1b"},
    "EXCLU": {"bg": "#374151", "border": "#6b7280", "badge_bg": "#f3f4f6", "badge_text": "#374151"},
}

TJM_FIT_COLORS = {
    "OK": {"bg": "#d1fae5", "text": "#065f46", "label": "[OK] Dans ta fourchette"},
    "LOW": {"bg": "#fee2e2", "text": "#991b1b", "label": "[WARN] En dessous de ton minimum"},
    "HIGH": {"bg": "#dbeafe", "text": "#1e40af", "label": "[MONEY] Au-dessus de ton cible"},
    "UNKNOWN": {"bg": "#f3f4f6", "text": "#374151", "label": "[UNKNOWN] Non communique"},
}

LOCATION_FIT_COLORS = {
    "OK": {"bg": "#d1fae5", "text": "#065f46", "label": "[OK] Compatible"},
    "LONG_COMMUTE": {"bg": "#fef3c7", "text": "#92400e", "label": "[WARN] Trajet long"},
    "REMOTE_ONLY": {"bg": "#dbeafe", "text": "#1e40af", "label": "🏠 Remote seulement"},
    "UNKNOWN": {"bg": "#f3f4f6", "text": "#374151", "label": "[UNKNOWN] Non precise"},
}

RECOMMENDATION_LABELS = {
    "CANDIDATER_MAINTENANT": "[START] CANDIDATER MAINTENANT",
    "CANDIDATER_RAPIDEMENT": "⚡ CANDIDATER RAPIDEMENT",
    "SURVEILLER": "👀 SURVEILLER",
    "IGNORER": "[ERROR] IGNORER",
}


def render_single_alert(offer: Dict[str, Any], match: Dict[str, Any]) -> str:
    """Template email pour alerte immediate (score ≥ 70)"""

    verdict = match.get("match_verdict", "EXCLU")
    score = match.get("match_score", 0)
    colors = VERDICT_COLORS.get(verdict, VERDICT_COLORS["EXCLU"])
    tjm_fit = match.get("match_tjm_fit", "UNKNOWN")
    tjm_colors = TJM_FIT_COLORS.get(tjm_fit, TJM_FIT_COLORS["UNKNOWN"])
    loc_fit = match.get("match_location_fit", "UNKNOWN")
    loc_colors = LOCATION_FIT_COLORS.get(loc_fit, LOCATION_FIT_COLORS["UNKNOWN"])
    recommendation = RECOMMENDATION_LABELS.get(match.get("match_recommendation", "IGNORER"), "IGNORER")

    # Competences
    strengths = match.get("match_strengths", [])[:8]
    gaps = match.get("match_gaps", [])[:5]

    skills_html = ""
    if strengths:
        skills_html += '<div style="margin-bottom:12px;"><strong style="color:#374151;font-size:12px;text-transform:uppercase;">[OK] Competences matchees</strong><div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;">'
        skills_html += ''.join([
            f'<span style="background:{colors["badge_bg"]};color:{colors["badge_text"]};padding:4px 10px;border-radius:20px;font-size:12px;">{s}</span>'
            for s in strengths
        ])
        skills_html += '</div></div>'

    if gaps:
        skills_html += '<div><strong style="color:#374151;font-size:12px;text-transform:uppercase;">[WARN] Competences manquantes</strong><div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;">'
        skills_html += ''.join([
            f'<span style="background:#fef3c7;color:#92400e;padding:4px 10px;border-radius:20px;font-size:12px;">{g}</span>'
            for g in gaps
        ])
        skills_html += '</div></div>'

    # TJM display
    tjm_min = offer.get("tjm_min")
    tjm_max = offer.get("tjm_max")
    tjm_display = "Non communique"
    if tjm_min and tjm_max:
        tjm_display = f"{tjm_min} - {tjm_max} €/jour"
    elif tjm_min:
        tjm_display = f"≥ {tjm_min} €/jour"
    elif tjm_max:
        tjm_display = f"≤ {tjm_max} €/jour"

    html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>MissionRadar: {offer.get('title', 'Nouvelle mission')}</title>
</head>
<body style="margin:0;padding:20px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;background:#f3f4f6;line-height:1.5;">
  <div style="max-width:600px;margin:0 auto;background:white;border-radius:12px;overflow:hidden;box-shadow:0 4px 6px -1px rgba(0,0,0,0.1),0 2px 4px -1px rgba(0,0,0,0.06);">

    <!-- Header avec verdict -->
    <div style="background:linear-gradient(135deg,{colors['bg']}15,{colors['bg']}05);border-left:4px solid {colors['border']};padding:24px 20px;">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:16px;">
        <div>
          <span style="background:{colors['border']};color:white;padding:6px 14px;border-radius:20px;font-size:11px;font-weight:600;letter-spacing:0.5px;">
            {verdict}  --  {score}%
          </span>
        </div>
        <span style="color:#9ca3af;font-size:11px;">MissionRadar Free</span>
      </div>
      <h1 style="margin:0 0 8px;font-size:22px;color:#111827;line-height:1.3;font-weight:600;">{offer.get('title', 'Sans titre')}</h1>
      <p style="margin:0;color:#6b7280;font-size:14px;">{offer.get('company', 'Entreprise non communiquee')}</p>
    </div>

    <!-- Meta Grid -->
    <div style="padding:20px;border-bottom:1px solid #e5e7eb;">
      <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:12px;">
        <div style="padding:12px;background:#f9fafb;border-radius:8px;">
          <div style="color:#6b7280;font-size:10px;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px;">📍 Localisation</div>
          <div style="color:#111827;font-size:13px;font-weight:500;">{offer.get('location_raw', 'Non precisee')}</div>
        </div>
        <div style="padding:12px;background:#f9fafb;border-radius:8px;">
          <div style="color:#6b7280;font-size:10px;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px;">🏠 Teletravail</div>
          <div style="color:#111827;font-size:13px;font-weight:500;">{offer.get('remote_policy', 'Inconnu').replace('_', ' ').title()}</div>
        </div>
        <div style="padding:12px;background:#f9fafb;border-radius:8px;">
          <div style="color:#6b7280;font-size:10px;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px;">[MONEY] TJM</div>
          <div style="color:#111827;font-size:13px;font-weight:500;">{tjm_display}</div>
        </div>
        <div style="padding:12px;background:#f9fafb;border-radius:8px;">
          <div style="color:#6b7280;font-size:10px;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px;">[LIST] Contrat</div>
          <div style="color:#111827;font-size:13px;font-weight:500;">{offer.get('contract_type', 'Inconnu').title()}</div>
        </div>
        <div style="padding:12px;background:#f9fafb;border-radius:8px;grid-column:span 2;">
          <div style="color:#6b7280;font-size:10px;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px;">📅 Publiee / Duree / Demarrage</div>
          <div style="color:#111827;font-size:13px;font-weight:500;">
            {format_date(offer.get('publication_date', ''))} • {offer.get('duration', 'Non precisee')} • {offer.get('start_date', 'Non precisee')}
          </div>
        </div>
      </div>
    </div>

    <!-- TJM Fit Badge -->
    <div style="padding:16px 20px;background:#f9fafb;border-bottom:1px solid #e5e7eb;display:flex;align-items:center;gap:12px;">
      <strong style="color:#374151;font-size:11px;text-transform:uppercase;letter-spacing:0.5px;">TJM Fit</strong>
      <span style="background:{tjm_colors['bg']};color:{tjm_colors['text']};padding:4px 12px;border-radius:20px;font-size:11px;font-weight:500;">{tjm_colors['label']}</span>
    </div>

    <!-- Location Fit Badge -->
    <div style="padding:16px 20px;background:#fafafa;border-bottom:1px solid #e5e7eb;display:flex;align-items:center;gap:12px;">
      <strong style="color:#374151;font-size:11px;text-transform:uppercase;letter-spacing:0.5px;">Localisation Fit</strong>
      <span style="background:{loc_colors['bg']};color:{loc_colors['text']};padding:4px 12px;border-radius:20px;font-size:11px;font-weight:500;">{loc_colors['label']}</span>
    </div>

    <!-- Competences -->
    <div style="padding:20px;border-bottom:1px solid #e5e7eb;">
      {skills_html}
    </div>

    <!-- Analyse LLM -->
    <div style="padding:20px;background:#fafafa;">
      <strong style="color:#374151;font-size:11px;text-transform:uppercase;letter-spacing:0.5px;">💡 Analyse</strong>
      <p style="margin:10px 0 0;color:#374151;line-height:1.6;font-size:14px;">{match.get('match_reasoning', 'Analyse non disponible')}</p>

      <div style="margin-top:20px;padding:16px;background:white;border-radius:8px;border:1px solid #e5e7eb;text-align:center;">
        <span style="background:{colors['border']};color:white;padding:10px 24px;border-radius:8px;font-weight:600;font-size:13px;display:inline-block;">
          {recommendation}
        </span>
      </div>
    </div>

    <!-- CTA Buttons -->
    <div style="padding:24px 20px;display:flex;gap:12px;flex-wrap:wrap;justify-content:center;">
      <a href="{offer.get('url', '#')}" style="flex:1;min-width:160px;max-width:280px;background:{colors['border']};color:white;text-decoration:none;padding:16px 24px;border-radius:8px;font-weight:600;text-align:center;display:block;transition:opacity 0.2s;" onmouseover="this.style.opacity='0.9'" onmouseout="this.style.opacity='1'">
        🔗 POSTULER SUR LE SITE
      </a>
      <a href="https://github.com/your-repo/mission-radar-free" style="flex:1;min-width:160px;max-width:280px;background:#374151;color:white;text-decoration:none;padding:16px 24px;border-radius:8px;font-weight:600;text-align:center;display:block;">
        [FILE] VOIR DETAILS TECHNIQUES
      </a>
    </div>

    <!-- Footer -->
    <div style="padding:20px;background:#f9fafb;text-align:center;border-top:1px solid #e5e7eb;">
      <p style="margin:0 0 8px;color:#9ca3af;font-size:12px;">
        MissionRadar Free • GitHub Actions + Ollama + Groq
      </p>
      <p style="margin:0;color:#9ca3af;font-size:11px;">
        Recu le {datetime.now().strftime('%d/%m/%Y a %H:%M')} •
        <a href="https://github.com/your-repo/mission-radar-free" style="color:#6b7280;">Open Source</a> •
        <a href="#" style="color:#6b7280;">Se desabonner</a>
      </p>
    </div>

  </div>
</body>
</html>"""
    return html


def render_daily_digest(offers: List[Dict[str, Any]], date_str: str) -> str:
    """Template email digest quotidien (tableau score ≥ 55)"""

    # Filtrer et trier
    matched = [o for o in offers if o.get("match_score", 0) >= 55]
    matched.sort(key=lambda x: x.get("match_score", 0), reverse=True)

    # Grouper par verdict
    groups = {}
    for o in matched:
        verdict = o.get("match_verdict", "EXCLU")
        if verdict not in groups:
            groups[verdict] = []
        groups[verdict].append(o)

    verdict_order = ["TRES_FORT", "FORT", "MOYEN", "FAIBLE"]

    rows_html = ""
    for verdict in verdict_order:
        if verdict not in groups:
            continue
        colors = VERDICT_COLORS[verdict]
        for offer in groups[verdict]:
            match = {k: v for k, v in offer.items() if k.startswith("match_")}
            score = match.get("match_score", 0)
            tjm_min = offer.get("tjm_min")
            tjm_max = offer.get("tjm_max")
            tjm_str = f"{tjm_min}-{tjm_max}€" if tjm_min and tjm_max else (f"{tjm_min}€" if tjm_min else (f"{tjm_max}€" if tjm_max else "?"))

            rows_html += f"""
            <tr style="border-bottom:1px solid #e5e7eb;">
              <td style="padding:12px 8px;"><a href="{offer.get('url', '#')}" style="color:{colors['border']};text-decoration:none;font-weight:500;">{offer.get('title', '')[:60]}</a></td>
              <td style="padding:12px 8px;color:#374151;">{offer.get('company', '')[:30]}</td>
              <td style="padding:12px 8px;text-align:center;"><span style="background:{colors['badge_bg']};color:{colors['badge_text']};padding:2px 8px;border-radius:12px;font-size:11px;font-weight:600;">{score}%</span></td>
              <td style="padding:12px 8px;text-align:center;color:#374151;">{tjm_str}</td>
              <td style="padding:12px 8px;text-align:center;color:#374151;">{offer.get('location_raw', '')[:25]}</td>
              <td style="padding:12px 8px;text-align:center;color:#374151;">{offer.get('remote_policy', '').replace('_',' ').title()}</td>
              <td style="padding:12px 8px;text-align:center;"><a href="{offer.get('url', '#')}" style="background:{colors['border']};color:white;padding:6px 12px;border-radius:4px;font-size:11px;font-weight:500;text-decoration:none;">Postuler</a></td>
            </tr>"""

    if not rows_html:
        rows_html = '<tr><td colspan="7" style="padding:40px;text-align:center;color:#9ca3af;">Aucune mission avec score ≥ 55 aujourd\'hui</td></tr>'

    html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>MissionRadar Daily Digest - {date_str}</title>
</head>
<body style="margin:0;padding:20px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f3f4f6;line-height:1.5;">
  <div style="max-width:800px;margin:0 auto;background:white;border-radius:12px;overflow:hidden;box-shadow:0 4px 6px -1px rgba(0,0,0,0.1);">

    <div style="background:linear-gradient(135deg,#1e3a8a,#3b82f6);padding:32px 24px;text-align:center;">
      <h1 style="margin:0;color:white;font-size:28px;font-weight:700;">[STATS] MissionRadar Daily Digest</h1>
      <p style="margin:12px 0 0;color:#dbeafe;font-size:16px;">{date_str} • {len(matched)} missions pertinentes</p>
    </div>

    <div style="padding:24px;">
      <div style="overflow-x:auto;">
        <table style="width:100%;border-collapse:collapse;font-size:13px;">
          <thead>
            <tr style="background:#f9fafb;border-bottom:2px solid #e5e7eb;">
              <th style="padding:12px 8px;text-align:left;color:#6b7280;font-weight:600;font-size:11px;text-transform:uppercase;">Mission</th>
              <th style="padding:12px 8px;text-align:left;color:#6b7280;font-weight:600;font-size:11px;text-transform:uppercase;">Entreprise</th>
              <th style="padding:12px 8px;text-align:center;color:#6b7280;font-weight:600;font-size:11px;text-transform:uppercase;">Score</th>
              <th style="padding:12px 8px;text-align:center;color:#6b7280;font-weight:600;font-size:11px;text-transform:uppercase;">TJM</th>
              <th style="padding:12px 8px;text-align:center;color:#6b7280;font-weight:600;font-size:11px;text-transform:uppercase;">Lieu</th>
              <th style="padding:12px 8px;text-align:center;color:#6b7280;font-weight:600;font-size:11px;text-transform:uppercase;">Remote</th>
              <th style="padding:12px 8px;text-align:center;color:#6b7280;font-weight:600;font-size:11px;text-transform:uppercase;">Action</th>
            </tr>
          </thead>
          <tbody>
            {rows_html}
          </tbody>
        </table>
      </div>
    </div>

    <div style="padding:24px;background:#f9fafb;border-top:1px solid #e5e7eb;text-align:center;">
      <p style="margin:0 0 12px;color:#6b7280;font-size:14px;">Seuils: <strong style="color:#10b981;">≥85</strong> Excellent • <strong style="color:#22c55e;">≥70</strong> Bon • <strong style="color:#f59e0b;">≥55</strong> Correct • <strong style="color:#ef4444;">≥40</strong> Faible</p>
      <a href="https://github.com/your-repo/mission-radar-free" style="color:#6b7280;font-size:12px;">MissionRadar Free sur GitHub</a>
    </div>

  </div>
</body>
</html>"""
    return html


def format_date(date_str: str) -> str:
    """Formate date ISO en JJ/MM/AAAA"""
    if not date_str:
        return "Date inconnue"
    try:
        from dateutil import parser as date_parser
        dt = date_parser.parse(date_str)
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return date_str[:10] if len(date_str) >= 10 else date_str