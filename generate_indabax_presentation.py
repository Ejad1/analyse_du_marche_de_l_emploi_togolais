"""
Génération d'une présentation PDF (plan refondu) sans NLP avancé.
Options:
  - Markdown export
  - PDF (fpdf)
  - PPTX (si python-pptx installé)

Usage:
  python Agent_ia/generate_indabax_presentation.py
"""
from datetime import datetime
import os

PLAN_SECTIONS = [
    ("Problème", [
        "Offres dispersées sur plusieurs sites",
        "Pas de vue consolidée (secteurs, compétences, tendances)",
        "Données peu exploitables pour candidats / décideurs",
        "Absence d’indicateurs structurés pour l’orientation"
    ]),
    ("Solution (Approche Terre à Terre)", [
        "Scraping multi-sites régulier (4 sources)",
        "Nettoyage + normalisation (titres, entreprises, secteurs)",
        "Extraction compétences: liste mots-clés + fréquences",
        "Analyses descriptives simples (volumes, répartition, timeline)",
        "Rapports + dashboard + orchestrations (n8n)"
    ]),
    ("Aspect Technique (Simplifié)", [
        "Python: requests, BeautifulSoup, pandas",
        "Déduplication: hash(titre+entreprise+date)",
        "Compétences: liste manuelle enrichie + filtrage stopwords",
        "Aucune NLP avancée (pas d'embeddings / ML)",
        "Mistral API uniquement pour résumés optionnels",
        "Sorties: CSV, JSON, HTML, PNG, PDF"
    ]),
    ("Résultats Clés", [
        ">1800 offres consolidées",
        "8 secteurs principaux",
        "Top compétences: communication, gestion projet, Excel, comptabilité",
        "Tendances: pics début semaine, secteurs administratifs dominants"
    ]),
    ("Interprétation", [
        "Compétences transversales dominantes",
        "IT en croissance mais part modeste",
        "Besoin de structuration des descriptions",
        "Indications utiles pour adapter formations"
    ]),
    ("Défis Relevés", [
        "Variabilité structure HTML",
        "Duplications multi-pages",
        "Normalisation dates / encodages",
        "Compétences implicites non détectées (pas de NLP avancé)",
        "Profondeur pagination vs performance"
    ]),
    ("Perspectives Futures", [
        "Embeddings pour regrouper synonymes",
        "Géolocalisation enrichie (cartes)",
        "API publique (FastAPI)",
        "Détection automatique nouvelles sources",
        "Analyse prédictive des volumes",
        "Module de matching (recommandation simple)"
    ]),
    ("Conclusion", [
        "Pipeline sobre, fiable, extensible",
        "Première consolidation structurée marché emploi Togo",
        "Base pour ajout NLP / prédiction ultérieurs"
    ]),
    ("Contacts", [
        "Auteur: [Ton Nom]",
        "Email: [Email]",
        "Repo: [Lien si public]"
    ]),
]

def export_markdown(path="presentation_plan_indabax_auto.md"):
    lines = ["# Présentation – Analyse Emploi Togo", ""]
    for title, bullets in PLAN_SECTIONS:
        lines.append(f"## {title}")
        for b in bullets:
            lines.append(f"- {b}")
        lines.append("")
    lines.append(f"_Généré le {datetime.utcnow().isoformat(timespec='seconds')}Z_")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path

def export_pdf(path="presentation_plan_indabax.pdf"):
    try:
        from fpdf import FPDF
    except ImportError:
        return None, "fpdf non installé (pip install fpdf)"
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    for title, bullets in PLAN_SECTIONS:
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 20)
        pdf.multi_cell(0, 10, title)
        pdf.ln(4)
        pdf.set_font("Helvetica", "", 12)
        for b in bullets:
            pdf.multi_cell(0, 7, f"• {b}")
            pdf.ln(1)
    pdf.add_page()
    pdf.set_font("Helvetica", "I", 10)
    pdf.multi_cell(0, 6, f"Généré le {datetime.utcnow().isoformat(timespec='seconds')}Z")
    pdf.output(path)
    return path, None

def export_pptx(path="presentation_plan_indabax.pptx"):
    try:
        from pptx import Presentation
        from pptx.util import Pt
    except ImportError:
        return None, "python-pptx non installé (pip install python-pptx)"
    prs = Presentation()
    # Title slide
    title_slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_slide_layout)
    slide.shapes.title.text = "Analyse Marché Emploi Togo"
    slide.placeholders[1].text = "Plan de présentation (version simplifiée)"
    # Content slides
    layout = prs.slide_layouts[1]
    for title, bullets in PLAN_SECTIONS:
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = title
        body = slide.shapes.placeholders[1].text_frame
        body.text = bullets[0]
        for b in bullets[1:]:
            p = body.add_paragraph()
            p.text = b
            p.level = 0
    prs.save(path)
    return path, None

def main():
    md = export_markdown()
    pdf, perr = export_pdf()
    pptx, perr_ppt = export_pptx()
    print("Génération terminée:")
    print(" - Markdown:", md)
    if pdf:
        print(" - PDF:", pdf)
    else:
        print(" - PDF non généré:", perr)
    if pptx:
        print(" - PPTX:", pptx)
    else:
        print(" - PPTX non généré:", perr_ppt)

if __name__ == "__main__":
    main()