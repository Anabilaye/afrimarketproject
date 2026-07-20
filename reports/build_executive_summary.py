"""Genere le Resume Executif (Word, 5 pages max) a partir des KPIs reels (reports/kpis.json)
et des figures deja generees (notebooks/figures/)."""
import json
import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

with open("reports/kpis.json", encoding="utf-8") as f:
    data = json.load(f)

audit = data["audit"]
cleaning = data["cleaning_log"]
kpis = data["kpis"]

FIG = "notebooks/figures"
LOGO_PATH = "assets/logo_afrimarket.png"
HAS_LOGO = os.path.exists(LOGO_PATH)

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GRAY = RGBColor(0x55, 0x55, 0x55)
ACCENT = RGBColor(0xC4, 0x4E, 0x52)


def fmt_num(x, dec=0):
    return f"{x:,.{dec}f}".replace(",", " ")


def shade_cell(cell, color_hex):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    tc_pr.append(shd)


doc = Document()

# ---- styles globaux ----
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(9.5)

sections = doc.sections
for s in sections:
    s.top_margin = Inches(0.55)
    s.bottom_margin = Inches(0.55)
    s.left_margin = Inches(0.7)
    s.right_margin = Inches(0.7)


def add_title(text, size=20, color=NAVY, space_after=6):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = color
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_h2(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = NAVY
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    return p


def add_body(text, size=9.5, color=None, italic=False, space_after=4):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.italic = italic
    if color:
        r.font.color.rgb = color
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_bullet(text, size=9.5):
    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run(text)
    r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(1)
    return p


def add_image_row(paths, width_each=3.15):
    """Insere plusieurs images cote a cote dans un tableau sans bordure, pour economiser l'espace vertical."""
    table = doc.add_table(rows=1, cols=len(paths))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for cell, path in zip(table.rows[0].cells, paths):
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(path, width=Inches(width_each))
    return table


# =============================================================================
# PAGE 1 — En-tete + contexte + KPIs cles
# =============================================================================
if HAS_LOGO:
    p = doc.add_paragraph()
    p.add_run().add_picture(LOGO_PATH, width=Inches(1.0))
    p.paragraph_format.space_after = Pt(4)

add_title("AfriMarket — Résumé Exécutif")
add_body(
    "Analyse stratégique des données commerciales — 6 mois d'activité "
    f"({audit['date_min']} → {audit['date_max']}) · Préparé par : Data Analyst",
    size=10, color=GRAY, italic=True, space_after=12,
)

add_h2("Contexte")
add_body(
    "AfriMarket est un e-commerce panafricain opérant dans 8 villes d'Afrique francophone, sur "
    "4 catégories (Électronique, Mode, Beauté, Maison). La direction a identifié quatre signaux "
    "à investiguer : des variations importantes de chiffre d'affaires, un taux de retour "
    "préoccupant, des dépenses marketing élevées, et des écarts de performance selon les villes. "
    "Cette analyse répond point par point à ces quatre constats à partir de 6 mois de données "
    "commerciales, après un audit et un nettoyage rigoureux du jeu de données brut."
)

add_h2("Indicateurs clés de performance")
kpi_table = doc.add_table(rows=2, cols=5)
kpi_table.alignment = WD_TABLE_ALIGNMENT.CENTER
labels = ["CA total", "Profit net estimé", "Panier moyen", "Taux d'annulation", "Taux de retour"]
values = [
    fmt_num(kpis["global"]["ca_total"]),
    fmt_num(kpis["global"]["profit_net_total"]),
    fmt_num(kpis["global"]["panier_moyen"], 2),
    f"{kpis['global']['taux_annulation']*100:.1f}%",
    f"{kpis['global']['taux_retour']*100:.1f}%",
]
for i, (lab, val) in enumerate(zip(labels, values)):
    c0 = kpi_table.rows[0].cells[i]
    c0.text = ""
    p = c0.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(val); r.font.bold = True; r.font.size = Pt(14); r.font.color.rgb = NAVY
    shade_cell(c0, "EAF0F7")

    c1 = kpi_table.rows[1].cells[i]
    c1.text = ""
    p = c1.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(lab); r.font.size = Pt(9); r.font.color.rgb = GRAY
doc.add_paragraph().paragraph_format.space_after = Pt(2)

add_h2("Audit & nettoyage des données (synthèse)")
add_body(
    f"Le fichier brut contenait {audit['n_rows']:,} lignes. L'audit a révélé : "
    f"{cleaning['doublons_supprimes']} doublons stricts, une ville mal orthographiée "
    "(Kinshassa/Kinshasa), une catégorie dupliquée par la casse/accent (electronique/Électronique), "
    "des statuts de commande à la casse incohérente, "
    f"{audit['prix_negatifs']} prix unitaires négatifs (erreur de signe, corrigés en valeur absolue), "
    f"{audit['remise_negative']} remises négatives (toutes à exactement -10%, même logique de "
    f"correction), et {audit['quantite_zero']} commandes à quantité nulle, supprimées car non "
    f"exploitables. Après nettoyage, le dataset final compte {cleaning['lignes_finales']:,} lignes "
    f"exploitables sur {audit['n_clients_uniques']:,} clients uniques.".replace(",", " "),
    space_after=4,
)

doc.add_page_break()

# =============================================================================
# PAGE 2 — Categorie + Geographie
# =============================================================================
add_h2("Analyse par catégorie — quelle catégorie prioriser ?")
add_image_row([f"{FIG}/01_ca_par_categorie.png", f"{FIG}/03_taux_retour_categorie.png"])

cat = sorted(kpis["par_categorie"], key=lambda r: -r["ca"])
elec = next(r for r in cat if r["categorie"] == "Électronique")
beaute = next(r for r in cat if r["categorie"] == "Beauté")
ca_total = kpis["global"]["ca_total"]
add_body(
    f"L'Électronique génère {elec['ca']/ca_total*100:.0f}% du CA total et "
    f"{elec['profit']/kpis['global']['profit_net_total']*100:.0f}% du profit net, mais affiche "
    f"aussi le taux de retour le plus élevé ({elec['taux_retour']*100:.1f}% contre "
    f"{beaute['taux_retour']*100:.1f}% pour la Beauté). C'est la catégorie qui explique "
    "l'essentiel du taux de retour préoccupant remonté par la direction.",
    space_after=4,
)
add_bullet("Prioriser l'investissement sur l'Électronique (moteur du CA et du profit).")
add_bullet("Optimiser sa qualité produit / fiabilité pour faire baisser son taux de retour (14%).")
add_bullet("Diagnostiquer le positionnement de la Beauté avant d'y investir (marge faible).")

add_h2("Analyse géographique — où investir davantage ?")
add_image_row([f"{FIG}/05_ca_par_ville.png", f"{FIG}/06_taux_annulation_ville.png"])

ville = sorted(kpis["par_ville"], key=lambda r: -r["ca"])
top_ville = ville[0]
douala = next(r for r in kpis["par_ville"] if r["ville"] == "Douala")
croissance = sorted(kpis["croissance_mensuelle_ville"], key=lambda r: -r["croissance_pct"])
top_croissance = croissance[0]
add_body(
    f"{top_ville['ville']} et Abidjan sont les deux places fortes (CA et profit les plus élevés). "
    f"Douala cumule un CA correct et un taux d'annulation de {douala['taux_annulation']*100:.1f}% "
    "(quasi nul partout ailleurs) : un problème opérationnel local, pas une faiblesse structurelle. "
    f"{top_croissance['ville']} affiche la plus forte croissance mensuelle "
    f"({top_croissance['croissance_pct']:.0f}%) mais part d'un CA encore modeste.",
    space_after=4,
)
add_bullet(f"Consolider l'investissement à {top_ville['ville']} et Abidjan.")
add_bullet("Auditer la logistique/paiement à Douala avant tout investissement additionnel.")
add_bullet(f"Financer un test marketing ciblé à {top_croissance['ville']} pour capter sa dynamique.")

doc.add_page_break()

# =============================================================================
# PAGE 3 — Marketing + Clients
# =============================================================================
add_h2("Analyse marketing — quel canal financer, lequel réduire ?")
add_image_row([f"{FIG}/07_roi_par_canal.png", f"{FIG}/08_ca_vs_cout_canal.png"])

canal = sorted(kpis["par_canal"], key=lambda r: -r["roi"])
best = canal[0]
worst_budget = sorted(kpis["par_canal"], key=lambda r: -r["cout_marketing"])[0]
add_body(
    f"Le canal Email a de loin le meilleur ROI (~{best['roi']:.0f}x) pour le plus petit budget "
    f"({fmt_num(best['cout_marketing'])}) : c'est un signal clair de sous-investissement. À "
    f"l'inverse, {worst_budget['canal_marketing']} capte le budget le plus important "
    f"({fmt_num(worst_budget['cout_marketing'])}) pour un ROI parmi les plus faibles "
    f"({worst_budget['roi']:.0f}x). Les taux de rétention sont, eux, homogènes (~95%) quel que "
    "soit le canal : l'arbitrage budgétaire doit se faire sur le ROI d'acquisition.",
    space_after=4,
)
add_bullet(f"Augmenter le budget {best['canal_marketing']} (ROI ~{best['roi']:.0f}x).")
add_bullet(f"Réduire/optimiser {worst_budget['canal_marketing']} (plus gros budget, ROI faible).")

add_h2("Analyse clients — comment améliorer la rétention ?")
add_image_row([f"{FIG}/09_pareto_clients.png", f"{FIG}/13_segmentation_clients.png"])

c = kpis["clients"]
add_body(
    f"AfriMarket compte {c['nb_clients_total']:,} clients uniques, dont "
    f"{c['pct_clients_recurrents']*100:.0f}% de clients récurrents. Les 20% de clients les plus "
    f"rentables portent déjà {c['pareto_part_ca_top20pct_clients']*100:.1f}% du chiffre d'affaires : "
    "la base est fidèle, l'enjeu est de faire progresser les segments Récurrent et Occasionnel "
    "vers le statut VIP plutôt que de chercher une acquisition massive.".replace(",", " "),
    space_after=4,
)
add_bullet("Programme de fidélité ciblant les clients Récurrents proches du seuil VIP.")
add_bullet("Réactivation des clients Occasionnels via Email (canal au meilleur ROI).")
add_bullet("Traitement prioritaire (SAV) des top 10 clients, forte concentration de valeur.")

doc.add_page_break()

# =============================================================================
# PAGE 4 — Recommandations
# =============================================================================
add_h2("5 recommandations stratégiques")

recos = [
    ("1. Réduire le taux de retour Électronique",
     "Renforcer le contrôle qualité fournisseur et enrichir les fiches produits pour faire "
     "baisser le taux de retour (14%) de la catégorie qui pèse 73% du CA et 81% du profit, "
     "sans freiner son développement."),
    ("2. Réallouer le budget marketing vers Email et Google Ads",
     "Diminuer progressivement le budget Instagram Ads/Influenceur (ROI faible, gros budget) au "
     "profit d'Email (ROI ~222x) et Google Ads, pour augmenter le profit marketing net à budget "
     "constant ou réduit."),
    ("3. Auditer les annulations à Douala avant d'y investir",
     "Diagnostiquer la cause opérationnelle (logistique, paiement, stock) du taux d'annulation "
     "anormal de Douala (~13%) avant tout investissement additionnel dans cette ville."),
    ("4. Investir sur les marchés à forte croissance",
     "Financer des campagnes ciblées sur les villes à forte croissance mensuelle mais encore "
     "modestes en CA (Brazzaville notamment), en complément de la consolidation de Kinshasa et "
     "Abidjan."),
    ("5. Convertir les clients récurrents en clients VIP",
     "Lancer un programme de fidélité pour faire progresser les clients Récurrents vers le "
     "segment VIP (déjà 64% du CA) et réactiver les clients Occasionnels via des campagnes Email "
     "personnalisées."),
]
for titre, texte in recos:
    p = doc.add_paragraph()
    r = p.add_run(titre)
    r.font.bold = True; r.font.size = Pt(11); r.font.color.rgb = ACCENT
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(1)
    add_body(texte, space_after=2)

doc.add_page_break()

# =============================================================================
# PAGE 5 — Conclusion
# =============================================================================
add_h2("Conclusion business orientée action")
add_body(
    "AfriMarket dispose d'un modèle rentable — marge nette estimée à environ 33% sur les 6 mois "
    "analysés — porté par la catégorie Électronique et par une base clients majoritairement "
    "fidèle (74% de clients récurrents). Les quatre signaux remontés par la direction trouvent "
    "chacun une explication précise dans les données :",
    space_after=4,
)
add_bullet("Le taux de retour préoccupant vient essentiellement de l'Électronique (14%).")
add_bullet(
    "Les dépenses marketing élevées sont mal réparties : les canaux les moins performants "
    "(Instagram Ads, Influenceur) reçoivent les plus gros budgets."
)
add_bullet(
    "Les écarts de performance par ville sont concentrés sur un problème opérationnel isolé "
    "à Douala, et non sur une faiblesse structurelle généralisée."
)
add_bullet(
    "Les variations de chiffre d'affaires suivent la saisonnalité de l'Électronique et de la "
    "Maison en fin d'année (novembre-décembre)."
)
add_body(
    "Les 5 recommandations ci-dessus sont classées par impact et actionnables sous 3 mois : "
    "elles ne nécessitent ni refonte du modèle économique, ni investissement massif, mais une "
    "réallocation plus fine des ressources déjà engagées (budget marketing, contrôle qualité, "
    "audit opérationnel ciblé). Le dashboard Streamlit associé à cette analyse permet à la "
    "direction de suivre ces indicateurs en continu, avec des filtres par ville, catégorie, canal "
    "et période, pour piloter la mise en œuvre de ces décisions dans la durée.",
    space_after=4,
)

doc.save("reports/Resume_Executif_AfriMarket.docx")
print("Résumé exécutif généré -> reports/Resume_Executif_AfriMarket.docx")
