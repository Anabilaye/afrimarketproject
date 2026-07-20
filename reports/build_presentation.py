"""Genere la presentation PowerPoint AfriMarket pour la direction (charte navy/corail).
Le logo est insere automatiquement s'il est present dans assets/logo_afrimarket.png."""
import json
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

with open("reports/kpis.json", encoding="utf-8") as f:
    data = json.load(f)

audit = data["audit"]
cleaning = data["cleaning_log"]
kpis = data["kpis"]
g = kpis["global"]

FIG = "notebooks/figures"
LOGO_PATH = "assets/logo_afrimarket.png"
HAS_LOGO = os.path.exists(LOGO_PATH)

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
CORAL = RGBColor(0xC4, 0x4E, 0x52)
GRAY = RGBColor(0x55, 0x55, 0x55)
LIGHT_GRAY = RGBColor(0xF5, 0xF7, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H
BLANK = prs.slide_layouts[6]


def fmt_num(x, dec=0):
    return f"{x:,.{dec}f}".replace(",", " ")


def add_slide():
    return prs.slides.add_slide(BLANK)


def set_background(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, color, line=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if line:
        shape.line.color.rgb = color
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def add_text(slide, x, y, w, h, text, size=18, color=NAVY, bold=False, italic=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Calibri", line_spacing=1.0):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
        r.font.name = font
    return box


def add_bullets(slide, x, y, w, h, items, size=14, color=NAVY, bullet_color=CORAL, space_after=10):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = f"●  {item}"
        r.font.size = Pt(size)
        r.font.color.rgb = color
        r.font.name = "Calibri"
    return box


def add_logo_on_dark(slide, cx, cy, h):
    """Place le logo (fond blanc) sur une carte blanche arrondie, pour un rendu propre sur fond navy."""
    from PIL import Image
    with Image.open(LOGO_PATH) as im:
        iw, ih = im.size
    w = h * (iw / ih)
    pad = Emu(int(h * 0.16))
    card_w, card_h = w + pad * 2, h + pad * 2
    card_x, card_y = cx - card_w // 2, cy - card_h // 2
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, card_x, card_y, card_w, card_h)
    try:
        card.adjustments[0] = 0.18
    except Exception:
        pass
    card.fill.solid()
    card.fill.fore_color.rgb = WHITE
    card.line.fill.background()
    card.shadow.inherit = False
    slide.shapes.add_picture(LOGO_PATH, cx - w // 2, cy - h // 2, width=w, height=h)


def add_header(slide, title_text, kicker=None):
    add_rect(slide, 0, 0, SLIDE_W, Inches(1.15), NAVY)
    add_rect(slide, 0, Inches(1.15), SLIDE_W, Pt(3), CORAL)
    if kicker:
        add_text(slide, Inches(0.55), Inches(0.12), Inches(9), Inches(0.35), kicker.upper(),
                  size=11, color=RGBColor(0xB8, 0xC7, 0xDA), bold=True)
        add_text(slide, Inches(0.55), Inches(0.42), Inches(11.5), Inches(0.65), title_text,
                  size=26, color=WHITE, bold=True)
    else:
        add_text(slide, Inches(0.55), Inches(0.28), Inches(11.5), Inches(0.7), title_text,
                  size=28, color=WHITE, bold=True)
    if HAS_LOGO:
        add_logo_on_dark(slide, Inches(12.75), Inches(0.575), Inches(0.62))
    add_text(slide, Inches(0.55), Inches(7.13), Inches(10), Inches(0.3),
              "AfriMarket — Confidentiel, usage interne", size=9, color=GRAY)


def add_page_number(slide, n):
    add_text(slide, Inches(12.6), Inches(7.13), Inches(0.6), Inches(0.3), str(n),
              size=9, color=GRAY, align=PP_ALIGN.RIGHT)


def add_picture_fit(slide, path, x, y, max_w, max_h):
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = Emu(int(iw * ratio)), Emu(int(ih * ratio))
    px = x + (max_w - w) // 2
    py = y + (max_h - h) // 2
    slide.shapes.add_picture(path, px, py, width=w, height=h)


page_num = 0


def next_page():
    global page_num
    page_num += 1
    return page_num


# =============================================================================
# SLIDE 1 — TITRE
# =============================================================================
s = add_slide()
set_background(s, NAVY)
add_rect(s, 0, Inches(6.6), SLIDE_W, Pt(4), CORAL)
if HAS_LOGO:
    add_logo_on_dark(s, SLIDE_W // 2, Inches(2.1), Inches(1.5))
    title_y = Inches(3.35)
else:
    add_text(s, Inches(1), Inches(2.3), Inches(11.33), Inches(1.2), "AfriMarket",
              size=48, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    title_y = Inches(3.5)
add_text(s, Inches(1), title_y, Inches(11.33), Inches(0.7),
          "Analyse Stratégique des Données Commerciales",
          size=24, color=RGBColor(0xB8, 0xC7, 0xDA), align=PP_ALIGN.CENTER, bold=True)
add_text(s, Inches(1), Inches(6.75), Inches(11.33), Inches(0.5),
          f"Période analysée : {audit['date_min']} → {audit['date_max']}   ·   Direction générale — Confidentiel",
          size=13, color=RGBColor(0x9A, 0xAE, 0xC6), align=PP_ALIGN.CENTER)

# =============================================================================
# SLIDE 2 — AGENDA
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "Agenda", kicker="Sommaire")
agenda = [
    "Contexte & objectifs de la mission",
    "Performance globale",
    "Analyse par catégorie — quelle catégorie prioriser ?",
    "Analyse géographique — où investir ?",
    "Analyse marketing — quel canal financer ?",
    "Analyse clients — comment améliorer la rétention ?",
    "5 recommandations stratégiques",
    "Conclusion & prochaines étapes",
]
add_bullets(s, Inches(0.9), Inches(1.7), Inches(11), Inches(5), agenda, size=18, space_after=16)
add_page_number(s, next_page())

# =============================================================================
# SLIDE 3 — CONTEXTE
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "Contexte & objectifs", kicker="Introduction")
add_text(s, Inches(0.55), Inches(1.45), Inches(12.2), Inches(0.9),
          "AfriMarket opère dans 8 villes d'Afrique francophone sur 4 catégories "
          "(Électronique, Mode, Beauté, Maison). La direction a identifié 4 signaux à investiguer :",
          size=15, color=GRAY)

signals = [
    ("Variations de CA", "des écarts importants de chiffre d'affaires d'un mois sur l'autre"),
    ("Taux de retour", "un taux de retour préoccupant sur certains produits"),
    ("Dépenses marketing", "des dépenses marketing élevées, sans visibilité sur leur rentabilité"),
    ("Écarts géographiques", "des différences de performance selon les villes"),
]
card_w = Inches(2.9)
gap = Inches(0.2)
start_x = Inches(0.55)
for i, (titre, desc) in enumerate(signals):
    x = start_x + i * (card_w + gap)
    card = add_rect(s, x, Inches(2.6), card_w, Inches(3.6), LIGHT_GRAY)
    add_rect(s, x, Inches(2.6), card_w, Inches(0.12), CORAL)
    add_text(s, x + Inches(0.2), Inches(2.95), card_w - Inches(0.4), Inches(0.9), titre,
              size=17, color=NAVY, bold=True)
    add_text(s, x + Inches(0.2), Inches(3.7), card_w - Inches(0.4), Inches(2.3), desc,
              size=13, color=GRAY)
add_page_number(s, next_page())

# =============================================================================
# SLIDE 4 — PERFORMANCE GLOBALE (KPIs)
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "Performance globale", kicker="Vue d'ensemble — 6 mois d'activité")

kpi_items = [
    (fmt_num(g["ca_total"]), "CA total"),
    (fmt_num(g["profit_net_total"]), "Profit net estimé"),
    (fmt_num(g["panier_moyen"], 2), "Panier moyen"),
    (f"{g['taux_annulation']*100:.1f}%", "Taux d'annulation"),
    (f"{g['taux_retour']*100:.1f}%", "Taux de retour"),
]
card_w = Inches(2.32)
gap = Inches(0.18)
start_x = Inches(0.55)
for i, (val, lab) in enumerate(kpi_items):
    x = start_x + i * (card_w + gap)
    add_rect(s, x, Inches(1.6), card_w, Inches(1.7), NAVY)
    add_text(s, x, Inches(1.85), card_w, Inches(0.8), val, size=26, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_text(s, x, Inches(2.65), card_w, Inches(0.5), lab, size=12, color=RGBColor(0xB8, 0xC7, 0xDA), align=PP_ALIGN.CENTER)

add_picture_fit(s, f"{FIG}/15_repartition_statuts.png", Inches(0.8), Inches(3.6), Inches(5.2), Inches(3.4))
add_picture_fit(s, f"{FIG}/11_distribution_panier.png", Inches(6.8), Inches(3.6), Inches(5.9), Inches(3.4))
add_page_number(s, next_page())

# =============================================================================
# SLIDE 5 — CATEGORIE (chiffres)
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "Quelle catégorie prioriser ?", kicker="Analyse par catégorie")
add_picture_fit(s, f"{FIG}/01_ca_par_categorie.png", Inches(0.5), Inches(1.4), Inches(6.1), Inches(4.1))
add_picture_fit(s, f"{FIG}/03_taux_retour_categorie.png", Inches(6.8), Inches(1.4), Inches(6.0), Inches(4.1))
add_rect(s, Inches(0.5), Inches(5.7), Inches(12.33), Inches(1.15), LIGHT_GRAY)
add_text(s, Inches(0.75), Inches(5.85), Inches(11.8), Inches(0.9),
          "L'Électronique génère 74% du CA et 81% du profit net, mais aussi le taux de retour le "
          "plus élevé (13.8%) : à prioriser en investissement ET à optimiser en qualité produit.",
          size=14, color=NAVY, bold=True)
add_page_number(s, next_page())

# =============================================================================
# SLIDE 6 — CATEGORIE (evolution)
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "Évolution du CA par catégorie", kicker="Analyse par catégorie")
add_picture_fit(s, f"{FIG}/04_evolution_mensuelle_categorie.png", Inches(1.2), Inches(1.4), Inches(10.9), Inches(4.4))
add_rect(s, Inches(0.5), Inches(5.9), Inches(12.33), Inches(1.0), LIGHT_GRAY)
add_text(s, Inches(0.75), Inches(6.05), Inches(11.8), Inches(0.8),
          "L'Électronique et la Maison portent la hausse de fin d'année (nov.-déc.) : la saisonnalité "
          "explique une bonne partie des variations de CA mensuelles remontées par la direction.",
          size=14, color=NAVY, bold=True)
add_page_number(s, next_page())

# =============================================================================
# SLIDE 7 — GEOGRAPHIE
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "Où investir davantage ?", kicker="Analyse géographique")
add_picture_fit(s, f"{FIG}/05_ca_par_ville.png", Inches(0.5), Inches(1.4), Inches(6.1), Inches(4.1))
add_picture_fit(s, f"{FIG}/06_taux_annulation_ville.png", Inches(6.8), Inches(1.4), Inches(6.0), Inches(4.1))
add_rect(s, Inches(0.5), Inches(5.7), Inches(12.33), Inches(1.15), LIGHT_GRAY)
add_text(s, Inches(0.75), Inches(5.85), Inches(11.8), Inches(0.9),
          "Kinshasa et Abidjan sont les places fortes à consolider. Douala cumule un bon CA et un "
          "taux d'annulation anormal (12.9%) : un audit opérationnel local s'impose avant d'investir.",
          size=14, color=NAVY, bold=True)
add_page_number(s, next_page())

# =============================================================================
# SLIDE 8 — MARKETING
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "Quel canal financer, lequel réduire ?", kicker="Analyse marketing")
add_picture_fit(s, f"{FIG}/07_roi_par_canal.png", Inches(0.5), Inches(1.4), Inches(6.1), Inches(4.1))
add_picture_fit(s, f"{FIG}/08_ca_vs_cout_canal.png", Inches(6.8), Inches(1.4), Inches(6.0), Inches(4.1))
add_rect(s, Inches(0.5), Inches(5.7), Inches(12.33), Inches(1.15), LIGHT_GRAY)
add_text(s, Inches(0.75), Inches(5.85), Inches(11.8), Inches(0.9),
          "Email : ROI ~222x pour le plus petit budget → sous-investi. Instagram Ads : plus gros "
          "budget, ROI ~23x → à réduire/optimiser au profit d'Email et Google Ads.",
          size=14, color=NAVY, bold=True)
add_page_number(s, next_page())

# =============================================================================
# SLIDE 9 — CLIENTS
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "Comment améliorer la rétention ?", kicker="Analyse clients")
add_picture_fit(s, f"{FIG}/09_pareto_clients.png", Inches(0.5), Inches(1.4), Inches(6.1), Inches(4.1))
add_picture_fit(s, f"{FIG}/13_segmentation_clients.png", Inches(6.8), Inches(1.4), Inches(6.0), Inches(4.1))
c = kpis["clients"]
add_rect(s, Inches(0.5), Inches(5.7), Inches(12.33), Inches(1.15), LIGHT_GRAY)
add_text(s, Inches(0.75), Inches(5.85), Inches(11.8), Inches(0.9),
          f"{c['pct_clients_recurrents']*100:.0f}% de clients récurrents, {c['pareto_part_ca_top20pct_clients']*100:.1f}% du CA "
          "porté par les 20% de clients les plus rentables : fidéliser plutôt qu'acquérir en masse.",
          size=14, color=NAVY, bold=True)
add_page_number(s, next_page())

# =============================================================================
# SLIDE 10 — RECOMMANDATIONS
# =============================================================================
s = add_slide()
set_background(s, WHITE)
add_header(s, "5 recommandations stratégiques", kicker="Plan d'action")
recos = [
    ("1", "Réduire le retour Électronique", "Contrôle qualité fournisseur + fiches produits enrichies"),
    ("2", "Réallouer le budget marketing", "Vers Email et Google Ads (ROI), au détriment d'Instagram/Influenceur"),
    ("3", "Auditer Douala", "Diagnostic logistique/paiement avant tout investissement additionnel"),
    ("4", "Investir sur les marchés en forte croissance", "Brazzaville notamment, en complément de Kinshasa/Abidjan"),
    ("5", "Convertir les clients récurrents en VIP", "Programme de fidélité + réactivation Email des occasionnels"),
]
y = Inches(1.5)
row_h = Inches(1.05)
for num, titre, desc in recos:
    add_rect(s, Inches(0.55), y, Inches(0.7), row_h - Inches(0.12), CORAL)
    add_text(s, Inches(0.55), y + Inches(0.08), Inches(0.7), row_h - Inches(0.2), num,
              size=24, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_text(s, Inches(1.45), y, Inches(4.7), row_h - Inches(0.12), titre, size=15, color=NAVY, bold=True,
              anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, Inches(6.3), y, Inches(6.5), row_h - Inches(0.12), desc, size=12.5, color=GRAY,
              anchor=MSO_ANCHOR.MIDDLE)
    y += row_h
add_page_number(s, next_page())

# =============================================================================
# SLIDE 11 — CONCLUSION
# =============================================================================
s = add_slide()
set_background(s, NAVY)
add_rect(s, 0, Inches(1.3), SLIDE_W, Pt(3), CORAL)
add_text(s, Inches(0.8), Inches(0.5), Inches(11), Inches(0.7), "Conclusion", size=30, color=WHITE, bold=True)
concl = (
    f"AfriMarket affiche un modèle rentable (marge nette ≈ {g['profit_net_total']/g['ca_total']*100:.0f}%) "
    "porté par l'Électronique et une base clients fidèle. Les 4 signaux de la direction s'expliquent "
    "précisément par les données : retours concentrés sur l'Électronique, budget marketing mal "
    "réparti, écarts géographiques liés à un problème opérationnel isolé à Douala, et variations de "
    "CA dues à la saisonnalité. Les 5 recommandations sont actionnables sous 3 mois, sans "
    "investissement massif — une réallocation plus fine des ressources déjà engagées."
)
add_text(s, Inches(0.8), Inches(2.0), Inches(11.7), Inches(3.5), concl, size=17,
          color=RGBColor(0xE4, 0xEA, 0xF2), line_spacing=1.3)
add_text(s, Inches(0.8), Inches(6.5), Inches(11.7), Inches(0.6),
          "Merci — questions & discussion", size=16, color=WHITE, italic=True)
add_page_number(s, next_page())

prs.save("reports/AfriMarket_Presentation.pptx")
print("Présentation générée -> reports/AfriMarket_Presentation.pptx")
print("Logo trouvé :", HAS_LOGO)
print("Nombre de slides :", len(prs.slides.__iter__.__self__._sldIdLst))
