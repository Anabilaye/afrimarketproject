"""Genere le Rapport Complet AfriMarket (Word -> PDF), detaille et illustre,
avec la charte graphique navy/corail. Le logo est insere automatiquement s'il
est present dans assets/logo_afrimarket.png (sinon la page de garde est generee
sans logo, a completer plus tard)."""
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

# ---- Charte graphique (reprise du resume executif) ----
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
NAVY_HEX = "1F3A5F"
CORAL = RGBColor(0xC4, 0x4E, 0x52)
CORAL_HEX = "C44E52"
GRAY = RGBColor(0x55, 0x55, 0x55)
LIGHT_BG = "EAF0F7"


def fmt_num(x, dec=0):
    return f"{x:,.{dec}f}".replace(",", " ")


def shade_cell(cell, color_hex):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    tc_pr.append(shd)


def set_cell_borders(cell, color="D9D9D9", sz="4"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:color"), color)
        borders.append(el)
    tc_pr.append(borders)


doc = Document()

style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(10.5)

for s in doc.sections:
    s.top_margin = Inches(0.7)
    s.bottom_margin = Inches(0.7)
    s.left_margin = Inches(0.85)
    s.right_margin = Inches(0.85)


def add_title(text, size=26, color=NAVY, align=None, space_after=6, bold=True):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_h1(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(17)
    r.font.bold = True
    r.font.color.rgb = NAVY
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = True
    # filet corail sous le titre
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:color"), CORAL_HEX)
    bottom.set(qn("w:space"), "4")
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p


def add_h2(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = CORAL
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    return p


def add_body(text, size=10.5, color=None, italic=False, bold=False, space_after=6, align=None):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.italic = italic
    r.bold = bold
    if color:
        r.font.color.rgb = color
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_bullet(text, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run(text)
    r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(2)
    return p


def add_image_row(paths, width_each=3.15, caption=None):
    table = doc.add_table(rows=1, cols=len(paths))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, path in zip(table.rows[0].cells, paths):
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(path, width=Inches(width_each))
    if caption:
        add_body(caption, size=8.5, color=GRAY, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    return table


def add_single_image(path, width=5.6, caption=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(path, width=Inches(width))
    if caption:
        add_body(caption, size=8.5, color=GRAY, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)


def add_data_table(headers, rows, col_widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        r = p.add_run(h)
        r.font.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade_cell(hdr_cells[i], NAVY_HEX)
        set_cell_borders(hdr_cells[i])
    for row_i, row in enumerate(rows):
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(9.5)
            set_cell_borders(cells[i])
            if row_i % 2 == 1:
                shade_cell(cells[i], "F5F7FA")
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


def add_toc():
    paragraph = doc.add_paragraph()
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = 'TOC \\o "1-2" \\h \\z \\u'
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "separate")
    fld_char3 = OxmlElement("w:t")
    fld_char3.text = "Ouvrez ce document dans Word et faites clic droit > Mettre à jour les champs pour générer le sommaire."
    fld_char4 = OxmlElement("w:fldChar")
    fld_char4.set(qn("w:fldCharType"), "end")
    r_element = run._r
    r_element.append(fld_char1)
    r_element.append(instr_text)
    r_element.append(fld_char2)
    r_element.append(fld_char3)
    r_element.append(fld_char4)


# =============================================================================
# PAGE DE COUVERTURE
# =============================================================================
if HAS_LOGO:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(LOGO_PATH, width=Inches(1.8))
    doc.add_paragraph().paragraph_format.space_after = Pt(10)

for _ in range(3):
    doc.add_paragraph()

add_title("AfriMarket", size=34, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
add_title("Rapport d'Analyse Stratégique des Données Commerciales", size=17, color=GRAY,
          align=WD_ALIGN_PARAGRAPH.CENTER, space_after=30, bold=False)

meta_table = doc.add_table(rows=3, cols=2)
meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
meta_rows = [
    ("Période analysée", f"{audit['date_min']} → {audit['date_max']}"),
    ("Préparé par", "Data Analyst — Direction Analytics"),
    ("Diffusion", "Direction générale AfriMarket — Confidentiel usage interne"),
]
for i, (lab, val) in enumerate(meta_rows):
    c0, c1 = meta_table.rows[i].cells
    c0.text = ""; r0 = c0.paragraphs[0].add_run(lab); r0.font.bold = True; r0.font.size = Pt(10); r0.font.color.rgb = NAVY
    c1.text = ""; r1 = c1.paragraphs[0].add_run(val); r1.font.size = Pt(10); r1.font.color.rgb = GRAY

doc.add_page_break()

# =============================================================================
# SOMMAIRE
# =============================================================================
add_h1("Sommaire")
add_toc()
doc.add_page_break()

# =============================================================================
# 1. CONTEXTE & OBJECTIFS
# =============================================================================
add_h1("1. Contexte & objectifs de la mission")
add_body(
    "AfriMarket est un e-commerce panafricain opérant dans 8 villes d'Afrique francophone "
    "(Abidjan, Brazzaville, Cotonou, Dakar, Douala, Kinshasa, Libreville, Lomé), sur 4 catégories "
    "de produits : Électronique, Mode, Beauté et Maison. Sur la base de six mois d'activité "
    "commerciale, la direction a identifié quatre signaux nécessitant une investigation "
    "approfondie avant toute décision d'allocation budgétaire :"
)
add_bullet("Des variations importantes du chiffre d'affaires d'un mois sur l'autre ;")
add_bullet("Un taux de retour préoccupant sur certains produits ;")
add_bullet("Des dépenses marketing élevées, sans visibilité claire sur leur rentabilité ;")
add_bullet("Des différences de performance commerciale selon les villes.")
add_body(
    "Ce rapport présente l'ensemble de la démarche d'analyse — de l'audit des données brutes "
    "jusqu'aux recommandations actionnables — afin de répondre point par point à ces quatre "
    "constats et d'outiller la prise de décision de la direction pour les prochains mois.",
    space_after=10,
)

add_h2("Livrables associés à ce rapport")
add_bullet("Notebook Jupyter d'analyse (audit, nettoyage, feature engineering, 5 analyses, visualisations).")
add_bullet("Dashboard interactif Streamlit (filtres par ville, catégorie, canal, période).")
add_bullet("Résumé exécutif (5 pages) synthétisant ce rapport pour une lecture rapide.")
add_bullet("Présentation PowerPoint pour la restitution orale à la direction.")

doc.add_page_break()

# =============================================================================
# 2. METHODOLOGIE
# =============================================================================
add_h1("2. Méthodologie")

add_h2("2.1 Audit des données brutes")
add_body(
    f"Le fichier source ({audit['n_rows']:,} lignes, {audit['n_cols']} colonnes, "
    f"{audit['date_min']} → {audit['date_max']}) a été examiné sans aucune correction préalable, "
    "afin de documenter précisément la nature et l'ampleur des problèmes de qualité avant de "
    "décider d'un traitement.".replace(",", " ")
)

add_data_table(
    ["Problème identifié", "Ampleur", "Détail"],
    [
        ["Doublons stricts (id_commande)", f"{cleaning['doublons_supprimes']} lignes", "Lignes strictement identiques"],
        ["Ville mal orthographiée", "typo", '"Kinshassa" au lieu de "Kinshasa"'],
        ["Catégorie dupliquée (casse/accent)", "2 libellés", '"electronique" vs "Électronique"'],
        ["Casse incohérente des statuts", "3 statuts", '"retournée" en minuscule vs "Livrée"/"Annulée"'],
        ["Prix unitaire négatif", f"{audit['prix_negatifs']} lignes", "Dont 610 exactement à -50 (signature d'erreur système)"],
        ["Remise négative", f"{audit['remise_negative']} lignes", "Toutes exactement à -0.10 (écart-type ≈ 0)"],
        ["Quantité nulle", f"{audit['quantite_zero']} lignes", "Commande sans article, non exploitable"],
        ["Valeurs manquantes (NaN)", "0", "Aucune — les erreurs sont des incohérences silencieuses"],
    ],
)

add_h2("2.2 Décisions de nettoyage (df_clean)")
add_data_table(
    ["Problème", "Traitement retenu", "Justification"],
    [
        ["Doublons id_commande", "Suppression (1ère occurrence conservée)", "Éviter le double comptage du CA"],
        ["Ville / catégorie mal orthographiées", "Fusion des libellés", "Une seule entité par ville/catégorie réelle"],
        ["Casse des statuts", "Uniformisation (Livrée/Retournée/Annulée)", "Comparaisons et groupby fiables"],
        ["Prix négatif", "Valeur absolue", "Motif cohérent avec la distribution positive (erreur de signe)"],
        ["Remise négative", "Valeur absolue, bornée à [0, 0.30]", "Valeur constante -10% : erreur de saisie, pas une vraie remise négative"],
        ["Quantité nulle", "Suppression de la ligne", "Aucune quantité plausible ne peut être déduite"],
    ],
)
add_body(
    f"Après nettoyage, le dataset final ({cleaning['lignes_finales']:,} lignes exploitables sur "
    f"{audit['n_clients_uniques']:,} clients uniques) sert de base à l'ensemble des analyses "
    "présentées dans ce rapport.".replace(",", " "),
    space_after=10,
)

add_h2("2.3 Feature engineering")
add_body(
    "En l'absence de coût de revient réel dans les données, le coût produit est estimé à 55% du "
    "prix de vente (marge brute produit théorique de 45%, hypothèse cohérente avec le e-commerce "
    "de grande consommation). Cette hypothèse conditionne tous les calculs de marge et de profit "
    "présentés ci-après."
)
add_data_table(
    ["Variable créée", "Formule"],
    [
        ["chiffre_affaires", "prix_unitaire × quantité × (1 − remise)"],
        ["cout_produit_estime", "prix_unitaire × quantité × 55%"],
        ["marge_brute", "chiffre_affaires − cout_produit_estime"],
        ["profit_net", "marge_brute − cout_livraison − cout_marketing"],
        ["mois", "Période calendaire de la commande (AAAA-MM)"],
        ["indicateur_retour / indicateur_annulation", "1 si statut_commande = Retournée / Annulée, sinon 0"],
        ["nombre_commandes_par_client", "Nombre de commandes du client sur la période"],
        ["valeur_vie_client (CLV simplifiée)", "Somme du chiffre_affaires généré par le client"],
    ],
)

doc.add_page_break()

# =============================================================================
# 3. PERFORMANCE GLOBALE
# =============================================================================
add_h1("3. Performance globale")
g = kpis["global"]
add_data_table(
    ["Indicateur", "Valeur"],
    [
        ["Chiffre d'affaires total (hors annulations)", fmt_num(g["ca_total"])],
        ["Profit net estimé", fmt_num(g["profit_net_total"])],
        ["Panier moyen", fmt_num(g["panier_moyen"], 2)],
        ["Nombre de commandes", fmt_num(g["nb_commandes"])],
        ["Taux d'annulation", f"{g['taux_annulation']*100:.1f}%"],
        ["Taux de retour", f"{g['taux_retour']*100:.1f}%"],
    ],
)
add_image_row(
    [f"{FIG}/15_repartition_statuts.png", f"{FIG}/11_distribution_panier.png"],
    caption="Répartition des commandes par statut (gauche) et distribution du montant des commandes (droite).",
)
add_body(
    f"Sur les six mois analysés, AfriMarket réalise un chiffre d'affaires cumulé d'environ "
    f"{fmt_num(g['ca_total']/1000)} k pour un profit net estimé d'environ "
    f"{fmt_num(g['profit_net_total']/1000)} k, soit une marge nette de l'ordre de "
    f"{g['profit_net_total']/g['ca_total']*100:.0f}%. Le taux d'annulation global "
    f"({g['taux_annulation']*100:.1f}%) reste maîtrisé ; le taux de retour global "
    f"({g['taux_retour']*100:.1f}%) constitue en revanche le signal d'alerte remonté par la "
    "direction — son origine est précisée dans l'analyse par catégorie ci-après.",
    space_after=10,
)

doc.add_page_break()

# =============================================================================
# 4. ANALYSE PAR CATEGORIE
# =============================================================================
add_h1("4. Analyse par catégorie")
add_body("Question stratégique : quelle catégorie doit être priorisée ou optimisée ?", italic=True, color=GRAY)

cat = sorted(kpis["par_categorie"], key=lambda r: -r["ca"])
add_data_table(
    ["Catégorie", "CA", "Marge brute", "Profit net", "Nb commandes", "Taux de retour"],
    [[r["categorie"], fmt_num(r["ca"]), fmt_num(r["marge"]), fmt_num(r["profit"]),
      fmt_num(r["nb_commandes"]), f"{r['taux_retour']*100:.1f}%"] for r in cat],
)
add_image_row([f"{FIG}/01_ca_par_categorie.png", f"{FIG}/02_marge_profit_categorie.png"])
add_image_row([f"{FIG}/03_taux_retour_categorie.png", f"{FIG}/04_evolution_mensuelle_categorie.png"])

elec = next(r for r in cat if r["categorie"] == "Électronique")
beaute = next(r for r in cat if r["categorie"] == "Beauté")
add_h2("Réponse à la question stratégique")
add_body(
    f"L'Électronique génère {elec['ca']/g['ca_total']*100:.0f}% du CA total et "
    f"{elec['profit']/g['profit_net_total']*100:.0f}% du profit net : c'est le moteur économique "
    f"d'AfriMarket. C'est aussi la catégorie au taux de retour le plus élevé "
    f"({elec['taux_retour']*100:.1f}% contre {beaute['taux_retour']*100:.1f}% pour la Beauté), ce "
    "qui explique l'essentiel du taux de retour préoccupant remonté par la direction. "
    "L'Électronique doit donc être à la fois priorisée en investissement (elle finance "
    "l'entreprise) et optimisée en qualité/fiabilité produit pour faire baisser son taux de "
    "retour. La Beauté, à l'inverse, pèse peu dans le CA (~3%) avec une marge en profit net "
    "disproportionnellement faible : elle mérite un diagnostic de positionnement avant tout "
    "investissement additionnel.",
    space_after=10,
)

doc.add_page_break()

# =============================================================================
# 5. ANALYSE GEOGRAPHIQUE
# =============================================================================
add_h1("5. Analyse géographique")
add_body("Question stratégique : où devons-nous investir davantage ?", italic=True, color=GRAY)

ville = sorted(kpis["par_ville"], key=lambda r: -r["ca"])
add_data_table(
    ["Ville", "CA", "Profit net", "Taux d'annulation"],
    [[r["ville"], fmt_num(r["ca"]), fmt_num(r["profit"]), f"{r['taux_annulation']*100:.1f}%"] for r in ville],
)
add_image_row([f"{FIG}/05_ca_par_ville.png", f"{FIG}/06_taux_annulation_ville.png"])
add_single_image(f"{FIG}/12_heatmap_ca_ville_mois.png", width=5.8, caption="Heatmap du chiffre d'affaires par ville et par mois.")

croissance = sorted(kpis["croissance_mensuelle_ville"], key=lambda r: -r["croissance_pct"])
add_data_table(
    ["Ville", "Croissance CA (premier mois → dernier mois)"],
    [[r["ville"], f"{r['croissance_pct']:.0f}%"] for r in croissance],
)

top_ville = ville[0]
douala = next(r for r in kpis["par_ville"] if r["ville"] == "Douala")
top_croissance = croissance[0]
add_h2("Réponse à la question stratégique")
add_body(
    f"{top_ville['ville']} et Abidjan sont les deux places fortes d'AfriMarket (CA et profit les "
    f"plus élevés) et méritent un investissement de consolidation. Douala cumule un CA correct et "
    f"un taux d'annulation de {douala['taux_annulation']*100:.1f}% (quasi nul partout ailleurs) : "
    "un problème opérationnel local (logistique, moyen de paiement, rupture de stock), pas une "
    f"faiblesse structurelle. {top_croissance['ville']} affiche la plus forte croissance mensuelle "
    f"({top_croissance['croissance_pct']:.0f}%) mais part d'un CA encore modeste : un marché à "
    "potentiel, candidat à un investissement marketing ciblé.",
    space_after=10,
)

doc.add_page_break()

# =============================================================================
# 6. ANALYSE MARKETING
# =============================================================================
add_h1("6. Analyse marketing")
add_body("Question stratégique : quel canal mérite plus de budget ? Lequel doit être optimisé ou réduit ?",
          italic=True, color=GRAY)
add_body("Formule ROI = (Revenus − Coût marketing) / Coût marketing", bold=True, space_after=8)

canal = sorted(kpis["par_canal"], key=lambda r: -r["roi"])
add_data_table(
    ["Canal", "CA généré", "Coût marketing", "ROI", "Taux de rétention"],
    [[r["canal_marketing"], fmt_num(r["ca"]), fmt_num(r["cout_marketing"]), f"{r['roi']:.1f}x",
      f"{r['taux_retention']*100:.1f}%"] for r in canal],
)
add_image_row([f"{FIG}/07_roi_par_canal.png", f"{FIG}/08_ca_vs_cout_canal.png"])
add_single_image(f"{FIG}/14_retention_par_canal.png", width=5.0)

best = canal[0]
worst_budget = sorted(kpis["par_canal"], key=lambda r: -r["cout_marketing"])[0]
add_h2("Réponse à la question stratégique")
add_body(
    f"Le canal Email a de loin le meilleur ROI (~{best['roi']:.0f}x) pour le plus petit budget "
    f"({fmt_num(best['cout_marketing'])}) : signal clair de sous-investissement. À l'inverse, "
    f"{worst_budget['canal_marketing']} capte le budget le plus important "
    f"({fmt_num(worst_budget['cout_marketing'])}) pour un ROI parmi les plus faibles "
    f"({worst_budget['roi']:.0f}x). Les taux de rétention sont homogènes (~95%) quel que soit le "
    "canal : l'arbitrage budgétaire doit donc se piloter sur le ROI d'acquisition, pas sur la "
    "fidélisation.",
    space_after=10,
)

doc.add_page_break()

# =============================================================================
# 7. ANALYSE CLIENTS
# =============================================================================
add_h1("7. Analyse clients")
add_body("Question stratégique : comment améliorer la rétention ?", italic=True, color=GRAY)

c = kpis["clients"]
add_data_table(
    ["Indicateur", "Valeur"],
    [
        ["Nombre total de clients", fmt_num(c["nb_clients_total"])],
        ["% clients récurrents", f"{c['pct_clients_recurrents']*100:.1f}%"],
        ["Part du CA générée par les 20% de clients les plus rentables (Pareto)", f"{c['pareto_part_ca_top20pct_clients']*100:.1f}%"],
    ],
)
add_image_row([f"{FIG}/09_pareto_clients.png", f"{FIG}/10_top10_clients.png"])
add_single_image(f"{FIG}/13_segmentation_clients.png", width=5.6,
                  caption="Segmentation clients : nombre de commandes vs valeur vie client (CLV).")

add_h2("Top 10 clients par chiffre d'affaires")
add_data_table(
    ["Rang", "ID Client", "CA total généré"],
    [[i + 1, r["id_client"], fmt_num(r["ca_total"], 2)] for i, r in enumerate(c["top10"])],
)

add_h2("Réponse à la question stratégique")
add_body(
    f"Avec {c['pct_clients_recurrents']*100:.0f}% de clients récurrents et "
    f"{c['pareto_part_ca_top20pct_clients']*100:.1f}% du CA porté par les 20% de clients les plus "
    "rentables, AfriMarket a déjà une base fidèle solide. L'enjeu n'est pas d'acquérir massivement "
    "mais de retenir et faire grandir les segments Récurrent et Occasionnel vers le statut VIP : "
    "programme de fidélité ciblé, réactivation des Occasionnels via Email (meilleur ROI), et "
    "traitement prioritaire des top clients pour sécuriser la part de CA qu'ils représentent.",
    space_after=10,
)

doc.add_page_break()

# =============================================================================
# 8. RECOMMANDATIONS
# =============================================================================
add_h1("8. Recommandations stratégiques")

recos = [
    ("1. Réduire le taux de retour Électronique", "Impact : Fort · Effort : Moyen",
     "Renforcer le contrôle qualité fournisseur et enrichir les fiches produits (spécifications, "
     "compatibilité) pour faire baisser le taux de retour (14%) de la catégorie qui pèse 73% du "
     "CA et 81% du profit, sans freiner son développement."),
    ("2. Réallouer le budget marketing vers Email et Google Ads", "Impact : Fort · Effort : Faible",
     "Diminuer progressivement le budget Instagram Ads/Influenceur (ROI faible, gros budget) au "
     "profit d'Email (ROI ~222x) et Google Ads, pour augmenter le profit marketing net à budget "
     "constant ou réduit."),
    ("3. Auditer les annulations à Douala avant d'y investir", "Impact : Moyen · Effort : Faible",
     "Diagnostiquer la cause opérationnelle (logistique, paiement, stock) du taux d'annulation "
     "anormal de Douala (~13%) avant tout investissement additionnel dans cette ville."),
    ("4. Investir sur les marchés à forte croissance", "Impact : Moyen · Effort : Moyen",
     "Financer des campagnes ciblées sur les villes à forte croissance mensuelle mais encore "
     "modestes en CA (Brazzaville notamment), en complément de la consolidation de Kinshasa et "
     "Abidjan."),
    ("5. Convertir les clients récurrents en clients VIP", "Impact : Moyen · Effort : Faible",
     "Lancer un programme de fidélité pour faire progresser les clients Récurrents vers le "
     "segment VIP (déjà 64% du CA) et réactiver les clients Occasionnels via des campagnes Email "
     "personnalisées."),
]
for titre, impact, texte in recos:
    p = doc.add_paragraph()
    r = p.add_run(titre)
    r.font.bold = True; r.font.size = Pt(12); r.font.color.rgb = CORAL
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(1)
    add_body(impact, size=9, color=GRAY, italic=True, space_after=2)
    add_body(texte, space_after=4)

doc.add_page_break()

# =============================================================================
# 9. CONCLUSION
# =============================================================================
add_h1("9. Conclusion business orientée action")
add_body(
    "AfriMarket dispose d'un modèle rentable — marge nette estimée à environ "
    f"{g['profit_net_total']/g['ca_total']*100:.0f}% sur les six mois analysés — porté par la "
    "catégorie Électronique et par une base clients majoritairement fidèle. Les quatre signaux "
    "remontés par la direction trouvent chacun une explication précise dans les données :"
)
add_bullet("Le taux de retour préoccupant vient essentiellement de l'Électronique.")
add_bullet("Les dépenses marketing élevées sont mal réparties entre canaux (Instagram Ads / Influenceur sur-financés par rapport à leur ROI).")
add_bullet("Les écarts de performance par ville sont concentrés sur un problème opérationnel isolé à Douala.")
add_bullet("Les variations de chiffre d'affaires suivent la saisonnalité de l'Électronique et de la Maison en fin d'année.")
add_body(
    "Les cinq recommandations de ce rapport sont classées par impact et actionnables sous trois "
    "mois : elles ne nécessitent ni refonte du modèle économique, ni investissement massif, mais "
    "une réallocation plus fine des ressources déjà engagées. Le dashboard Streamlit associé "
    "permet à la direction de suivre ces indicateurs en continu pour piloter la mise en œuvre de "
    "ces décisions dans la durée.",
    space_after=10,
)

doc.add_page_break()

# =============================================================================
# ANNEXE
# =============================================================================
add_h1("Annexe — Dictionnaire des données & limites de l'analyse")
add_h2("Limites méthodologiques")
add_bullet("La marge brute repose sur une hypothèse de coût de revient à 55% du prix de vente (non fournie dans les données sources) : les montants de marge/profit sont donc des estimations, pas des valeurs comptables auditées.")
add_bullet("Les 610 prix négatifs à exactement -50 et les 614 remises négatives à exactement -0.10 partagent une signature statistique (variance quasi nulle) suggérant une erreur système plutôt qu'une saisie manuelle dispersée ; la correction par valeur absolue reste une hypothèse de nettoyage, pas une certitude sur la cause racine.")
add_bullet("Les 608 commandes à quantité nulle ont été supprimées faute de pouvoir reconstituer une valeur plausible ; leur suppression réduit le volume analysé de 6% mais évite d'introduire un biais par imputation arbitraire.")
add_bullet("La période couverte (6 mois) ne permet pas de conclure sur une saisonnalité annuelle complète.")

add_h2("Dictionnaire des variables clés")
add_data_table(
    ["Variable", "Description"],
    [
        ["id_commande / id_client", "Identifiants uniques de la commande et du client"],
        ["ville / categorie", "Ville de livraison et catégorie produit (nettoyées)"],
        ["prix_unitaire / quantite / remise", "Prix unitaire, quantité commandée, taux de remise appliqué"],
        ["cout_livraison / cout_marketing", "Coûts logistique et marketing associés à la commande"],
        ["canal_marketing / methode_paiement", "Canal d'acquisition et moyen de paiement utilisés"],
        ["statut_commande", "Livrée / Retournée / Annulée (nettoyé)"],
        ["chiffre_affaires / marge_brute / profit_net", "Indicateurs financiers calculés (feature engineering)"],
        ["valeur_vie_client (CLV)", "Somme du chiffre d'affaires généré par un client sur la période"],
    ],
)

doc.save("reports/Rapport_Complet_AfriMarket.docx")
print("Rapport complet généré -> reports/Rapport_Complet_AfriMarket.docx")
print("Logo trouvé :", HAS_LOGO)
