"""Construit AfriMarket_Analyse.ipynb (auto-genere, puis execute via nbconvert)."""
import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []


def md(text):
    cells.append(nbf.v4.new_markdown_cell(text))


def code(text):
    cells.append(nbf.v4.new_code_cell(text))


# =============================================================================
# TITRE
# =============================================================================
md("""\
# Projet Python — Analyse des données AfriMarket

**Entreprise :** AfriMarket — e-commerce panafricain (Électronique, Mode, Beauté, Maison)
**Rôle :** Data Analyst
**Période analysée :** 6 mois d'activité commerciale (juillet 2025 → décembre 2025)
**Objectif :** Produire une analyse stratégique complète permettant à la direction de prendre des décisions business, en réponse aux 4 constats initiaux :
- variations importantes du chiffre d'affaires
- taux de retour préoccupant sur certains produits
- dépenses marketing élevées
- différences de performance selon les villes

---
""")

# =============================================================================
# IMPORTS
# =============================================================================
md("## 0. Imports & configuration")

code("""\
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 160)
pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 110
plt.rcParams["font.size"] = 10
plt.rcParams["axes.titleweight"] = "bold"

PALETTE = {"Électronique": "#4C72B0", "Maison": "#DD8452", "Mode": "#55A868", "Beauté": "#C44E52"}

def euro_fmt(x, pos):
    return f"{x/1000:,.0f}k"
""")

# =============================================================================
# 1. AUDIT
# =============================================================================
md("""\
## 1. Audit & compréhension des données

On charge le fichier brut `afrimarket_dataset_senior.csv` (6 mois d'activité) et on l'examine
**sans rien corriger**, afin de documenter précisément tous les problèmes de qualité avant de
décider comment les traiter.
""")

code("""\
df_raw = pd.read_csv("../data/afrimarket_dataset_senior.csv")
print("Dimensions :", df_raw.shape)
df_raw.head()
""")

code("""\
df_raw.info()
""")

md("### 1.1 Structure, types de données et valeurs manquantes")

code("""\
print("Valeurs manquantes par colonne :")
print(df_raw.isnull().sum())
""")

md("Aucune valeur manquante explicite (`NaN`) n'est présente : les erreurs de ce jeu de données "
   "sont des **incohérences silencieuses** (mauvaises catégories, doublons, valeurs aberrantes) "
   "plutôt que des cellules vides — il faut donc les débusquer colonne par colonne.")

md("### 1.2 Doublons")

code("""\
n_dup_full = df_raw.duplicated().sum()
n_dup_id = df_raw.duplicated(subset=["id_commande"]).sum()
print(f"Lignes strictement dupliquées : {n_dup_full}")
print(f"id_commande dupliqués : {n_dup_id}")
df_raw[df_raw.duplicated(subset=['id_commande'], keep=False)].sort_values("id_commande").head(4)
""")

md("### 1.3 Incohérences catégorielles (villes, catégories, statuts)")

code("""\
print("Villes brutes :", sorted(df_raw["ville"].unique()))
print()
print("Catégories brutes :", sorted(df_raw["categorie"].unique()))
print()
print("Statuts bruts :", sorted(df_raw["statut_commande"].unique()))
""")

md("""\
**Constats :**
- `ville` : `"Kinshassa"` est une faute de frappe de `"Kinshasa"` → 2 libellés pour la même ville.
- `categorie` : `"electronique"` (sans accent, minuscule) et `"Électronique"` désignent la même catégorie.
- `statut_commande` : la casse est incohérente (`"retournée"` en minuscule vs `"Livrée"` / `"Annulée"` capitalisés).
""")

md("### 1.4 Valeurs numériques aberrantes")

code("""\
print("=== prix_unitaire ===")
print(df_raw["prix_unitaire"].describe())
print("Nombre de prix négatifs :", (df_raw["prix_unitaire"] < 0).sum())
print()
print("=== remise ===")
print(df_raw["remise"].describe())
print("Nombre de remises négatives :", (df_raw["remise"] < 0).sum())
print()
print("=== quantite ===")
print(df_raw["quantite"].describe())
print("Nombre de commandes à quantité nulle :", (df_raw["quantite"] == 0).sum())
""")

md("""\
**Constats :**
- `prix_unitaire` : 632 valeurs négatives (dont 610 exactement égales à **-50**, un motif qui
  ressemble à une valeur d'erreur systématique plutôt qu'à un vrai prix). Une fois la valeur absolue
  prise, ces prix retombent dans la plage normale des prix positifs (0.33 → 915.86) : il s'agit donc
  bien d'une **erreur de signe**, pas d'une valeur à supprimer.
- `remise` : 614 valeurs négatives, **toutes égales à exactement -0.10** (écart-type ≈ 0) — signature
  claire d'une erreur de saisie/système plutôt que d'une dispersion naturelle.
- `quantite` : 608 commandes à quantité nulle (~6% du volume). Une commande de 0 article n'a pas de
  sens business et ne peut pas être « corrigée » de façon fiable (on ne sait pas quelle était la
  vraie quantité) → ces lignes seront supprimées.
""")

md("""\
### 1.5 Résumé d'audit

| Problème | Ampleur | Traitement retenu |
|---|---|---|
| Doublons stricts (`id_commande`) | 100 lignes | Suppression (conservation de la 1ère occurrence) |
| Ville mal orthographiée (`Kinshassa`) | inclus dans 1 264 lignes Kinshasa/Kinshassa | Fusion → `Kinshasa` |
| Catégorie dupliquée (`electronique` / `Électronique`) | 2 libellés | Fusion → `Électronique` |
| Casse incohérente des statuts | 3 statuts mal capitalisés | Uniformisation (`Livrée`, `Retournée`, `Annulée`) |
| Prix unitaire négatif | 632 lignes | Valeur absolue |
| Remise négative | 614 lignes | Valeur absolue (bornée à [0, 0.30]) |
| Quantité nulle | 608 lignes | Suppression (commande non exploitable) |

Ce jeu de données correspond bien à des données "de la vraie vie" : aucune case vide, mais des
incohérences de saisie et des doublons qu'il faut activement chercher.
""")

# =============================================================================
# 2. DATA CLEANING
# =============================================================================
md("""\
## 2. Data Cleaning

On applique les corrections décidées ci-dessus pour produire un dataset propre : **`df_clean`**.
""")

code("""\
df = df_raw.copy()

# --- a) Doublons stricts : on garde la 1ere occurrence ---
n_before = len(df)
df = df.drop_duplicates(subset=["id_commande"], keep="first")
print(f"Doublons supprimés : {n_before - len(df)}")

# --- b) Standardisation des dates ---
df["date_commande"] = pd.to_datetime(df["date_commande"], errors="coerce")

# --- c) Correction des villes mal orthographiées ---
df["ville"] = df["ville"].str.strip().replace({"Kinshassa": "Kinshasa"})

# --- d) Uniformisation des catégories ---
df["categorie"] = df["categorie"].str.strip().replace({
    "electronique": "Électronique",
    "électronique": "Électronique",
})

# --- e) Uniformisation de la casse des statuts ---
df["statut_commande"] = df["statut_commande"].str.strip().str.lower().replace({
    "livrée": "Livrée",
    "retournée": "Retournée",
    "annulée": "Annulée",
})

# --- f) Remises négatives : erreur de signe -> valeur absolue, bornée à [0, 0.30] ---
df["remise"] = df["remise"].abs().clip(lower=0, upper=0.30)

# --- g) Prix aberrants (négatifs) : erreur de signe -> valeur absolue ---
df["prix_unitaire"] = df["prix_unitaire"].abs()

# --- h) Quantités nulles : commande non exploitable -> suppression ---
n_before_qty = len(df)
df = df[df["quantite"] > 0].copy()
print(f"Commandes à quantité nulle supprimées : {n_before_qty - len(df)}")

# --- i) Coûts toujours positifs par sécurité ---
df["cout_marketing"] = df["cout_marketing"].abs()
df["cout_livraison"] = df["cout_livraison"].abs()

df_clean = df.reset_index(drop=True)
print()
print("Dimensions finales de df_clean :", df_clean.shape)
df_clean.head()
""")

code("""\
# Vérification post-nettoyage
print("Villes :", sorted(df_clean["ville"].unique()))
print("Catégories :", sorted(df_clean["categorie"].unique()))
print("Statuts :", sorted(df_clean["statut_commande"].unique()))
print("Prix négatifs restants :", (df_clean["prix_unitaire"] < 0).sum())
print("Remises négatives restantes :", (df_clean["remise"] < 0).sum())
print("Quantités nulles restantes :", (df_clean["quantite"] == 0).sum())
print("Doublons id_commande restants :", df_clean.duplicated(subset=['id_commande']).sum())
""")

# =============================================================================
# 3. FEATURE ENGINEERING
# =============================================================================
md("""\
## 3. Feature Engineering

On enrichit `df_clean` avec les indicateurs business nécessaires aux analyses suivantes.

**Hypothèse de marge :** en l'absence de coût de revient réel dans les données, on estime le coût
produit à **55% du prix de vente** (soit une marge brute produit théorique de 45%, cohérente avec le
e-commerce de produits de grande consommation). Cette hypothèse est clairement documentée ici car
elle conditionne tous les calculs de marge et de profit en aval.
""")

code("""\
COGS_RATIO = 0.55  # coût de revient estimé = 55% du prix de vente

# Chiffre d'affaires de la ligne de commande (remise appliquée)
df_clean["chiffre_affaires"] = df_clean["prix_unitaire"] * df_clean["quantite"] * (1 - df_clean["remise"])

# Marge brute estimée = CA - coût de revient estimé
df_clean["cout_produit_estime"] = df_clean["prix_unitaire"] * df_clean["quantite"] * COGS_RATIO
df_clean["marge_brute"] = df_clean["chiffre_affaires"] - df_clean["cout_produit_estime"]

# Profit net estimé = marge brute - coûts logistiques et marketing
df_clean["profit_net"] = df_clean["marge_brute"] - df_clean["cout_livraison"] - df_clean["cout_marketing"]

# Mois calendaire (pour les analyses d'évolution)
df_clean["mois"] = df_clean["date_commande"].dt.to_period("M").astype(str)

# Indicateurs de statut
df_clean["indicateur_retour"] = (df_clean["statut_commande"] == "Retournée").astype(int)
df_clean["indicateur_annulation"] = (df_clean["statut_commande"] == "Annulée").astype(int)

# Nombre de commandes par client (fréquence d'achat)
df_clean["nombre_commandes_par_client"] = df_clean.groupby("id_client")["id_commande"].transform("count")

# Valeur vie client (CLV simplifiée) = somme du CA généré par le client sur la période
df_clean["valeur_vie_client"] = df_clean.groupby("id_client")["chiffre_affaires"].transform("sum")

df_clean[["id_commande", "chiffre_affaires", "marge_brute", "profit_net", "mois",
          "indicateur_retour", "nombre_commandes_par_client", "valeur_vie_client"]].head()
""")

code("""\
# On exclut les commandes annulées du CA "réalisé" : une commande annulée ne génère aucun revenu.
df_realise = df_clean[df_clean["statut_commande"] != "Annulée"].copy()
print(f"Commandes totales : {df_clean['id_commande'].nunique()}")
print(f"Commandes réalisées (hors annulations) : {df_realise['id_commande'].nunique()}")

df_clean.to_csv("../data/afrimarket_clean.csv", index=False)
print("df_clean sauvegardé -> data/afrimarket_clean.csv")
""")

# =============================================================================
# 4. ANALYSES
# =============================================================================
md("## 4. Analyses demandées")

# ---- 4.1 Performance globale ----
md("### 4.1 Performance globale")

code("""\
ca_total = df_realise["chiffre_affaires"].sum()
profit_net_total = df_realise["profit_net"].sum()
panier_moyen = df_realise["chiffre_affaires"].mean()
taux_annulation = df_clean["indicateur_annulation"].mean()
taux_retour = df_clean["indicateur_retour"].mean()

print(f"CA total (6 mois)          : {ca_total:,.0f}")
print(f"Profit net estimé          : {profit_net_total:,.0f}")
print(f"Panier moyen               : {panier_moyen:,.2f}")
print(f"Taux d'annulation          : {taux_annulation:.2%}")
print(f"Taux de retour             : {taux_retour:.2%}")
""")

md("""\
**Lecture :** sur 6 mois, AfriMarket réalise un CA cumulé de l'ordre de **2,39 M** avec un profit
net estimé d'environ **0,79 M** (marge nette ≈ 33%). Le taux d'annulation global (≈2%) reste
maîtrisé, mais le taux de retour global (≈8%) est le signal d'alerte mentionné par la direction —
son origine se précise dans l'analyse par catégorie ci-dessous.
""")

# ---- 4.2 Par catégorie ----
md("""\
### 4.2 Analyse par catégorie

**Question stratégique : quelle catégorie doit être priorisée ou optimisée ?**
""")

code("""\
cat_stats = (
    df_realise.groupby("categorie")
    .agg(ca=("chiffre_affaires", "sum"),
         marge=("marge_brute", "sum"),
         profit=("profit_net", "sum"),
         nb_commandes=("id_commande", "nunique"))
    .reset_index()
)
taux_retour_cat = df_clean.groupby("categorie")["indicateur_retour"].mean().reset_index(name="taux_retour")
cat_stats = cat_stats.merge(taux_retour_cat, on="categorie").sort_values("ca", ascending=False)
cat_stats
""")

code("""\
fig, ax = plt.subplots(figsize=(7, 4.2))
colors = [PALETTE.get(c, "#888") for c in cat_stats["categorie"]]
ax.bar(cat_stats["categorie"], cat_stats["ca"], color=colors)
ax.set_title("Chiffre d'affaires par catégorie")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro_fmt))
for i, v in enumerate(cat_stats["ca"]):
    ax.text(i, v, f"{v/1000:,.0f}k", ha="center", va="bottom", fontsize=9)
plt.tight_layout()
plt.show()
""")

code("""\
x = np.arange(len(cat_stats)); w = 0.35
fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax.bar(x - w/2, cat_stats["marge"], width=w, label="Marge brute", color="#4C72B0")
ax.bar(x + w/2, cat_stats["profit"], width=w, label="Profit net", color="#55A868")
ax.set_xticks(x); ax.set_xticklabels(cat_stats["categorie"])
ax.set_title("Marge brute vs profit net par catégorie")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro_fmt))
ax.legend()
plt.tight_layout(); plt.show()
""")

code("""\
cat_ret = cat_stats.sort_values("taux_retour", ascending=False)
fig, ax = plt.subplots(figsize=(7, 4))
colors = [PALETTE.get(c, "#888") for c in cat_ret["categorie"]]
ax.barh(cat_ret["categorie"], cat_ret["taux_retour"] * 100, color=colors)
ax.set_title("Taux de retour par catégorie (%)")
for i, v in enumerate(cat_ret["taux_retour"] * 100):
    ax.text(v, i, f" {v:.1f}%", va="center", fontsize=9)
plt.tight_layout(); plt.show()
""")

code("""\
evo_cat = df_realise.groupby(["mois", "categorie"])["chiffre_affaires"].sum().reset_index()
fig, ax = plt.subplots(figsize=(8, 4.5))
for cat_name, sub in evo_cat.groupby("categorie"):
    sub = sub.sort_values("mois")
    ax.plot(sub["mois"], sub["chiffre_affaires"], marker="o", label=cat_name, color=PALETTE.get(cat_name, "#888"))
ax.set_title("Évolution mensuelle du CA par catégorie")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro_fmt))
ax.legend()
plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
plt.tight_layout(); plt.show()
""")

md("""\
**Réponse à la question stratégique :** l'**Électronique** génère à elle seule ~73% du CA total et
~81% du profit net — c'est le moteur économique d'AfriMarket. Mais c'est aussi la catégorie au taux
de retour le plus élevé (≈14%, contre ≈3% pour la Beauté), ce qui explique une bonne partie du
problème de retours signalé par la direction : **l'Électronique doit être à la fois priorisée en
investissement (c'est elle qui finance l'entreprise) et optimisée en qualité/fiabilité produit**
pour faire baisser son taux de retour. La **Beauté**, à l'inverse, pèse peu dans le CA (~3%) et sa
marge en profit net y est disproportionnellement faible : elle mérite un diagnostic (pricing,
positionnement) avant d'y investir davantage.
""")

# ---- 4.3 Géographique ----
md("""\
### 4.3 Analyse géographique

**Question stratégique : où devons-nous investir davantage ?**
""")

code("""\
ville_stats = (
    df_realise.groupby("ville")
    .agg(ca=("chiffre_affaires", "sum"), profit=("profit_net", "sum"))
    .reset_index()
)
taux_ann_ville = df_clean.groupby("ville")["indicateur_annulation"].mean().reset_index(name="taux_annulation")
ville_stats = ville_stats.merge(taux_ann_ville, on="ville").sort_values("ca", ascending=False)
ville_stats
""")

code("""\
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.bar(ville_stats["ville"], ville_stats["ca"], color="#4C72B0")
ax.set_title("Chiffre d'affaires par ville")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro_fmt))
plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
plt.tight_layout(); plt.show()
""")

code("""\
ville_ann = ville_stats.sort_values("taux_annulation", ascending=False)
fig, ax = plt.subplots(figsize=(8, 4.5))
colors = ["#C44E52" if t > 0.05 else "#4C72B0" for t in ville_ann["taux_annulation"]]
ax.bar(ville_ann["ville"], ville_ann["taux_annulation"] * 100, color=colors)
ax.set_title("Taux d'annulation par ville (%)")
plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
plt.tight_layout(); plt.show()
""")

code("""\
ca_mois_ville = df_realise.groupby(["mois", "ville"])["chiffre_affaires"].sum().reset_index()
croissance = []
for v in ca_mois_ville["ville"].unique():
    sub = ca_mois_ville[ca_mois_ville["ville"] == v].sort_values("mois")
    g = (sub["chiffre_affaires"].iloc[-1] / sub["chiffre_affaires"].iloc[0] - 1) * 100
    croissance.append({"ville": v, "croissance_pct": g})
croissance_df = pd.DataFrame(croissance).sort_values("croissance_pct", ascending=False)
croissance_df
""")

code("""\
pivot = ca_mois_ville.pivot(index="ville", columns="mois", values="chiffre_affaires").fillna(0)
fig, ax = plt.subplots(figsize=(9, 5))
sns.heatmap(pivot, cmap="YlGnBu", ax=ax, cbar_kws={"label": "CA"})
ax.set_title("Heatmap du CA par ville et par mois")
plt.tight_layout(); plt.show()
""")

md("""\
**Réponse à la question stratégique :** **Kinshasa** et **Abidjan** sont les deux places fortes
d'AfriMarket (CA et profit les plus élevés) et méritent un investissement de consolidation.
**Douala**, en revanche, cumule un CA correct **et** un taux d'annulation nettement supérieur à
toutes les autres villes (≈13% contre quasi 0% ailleurs) : avant d'investir davantage à Douala, il
faut diagnostiquer la cause opérationnelle de ces annulations (délais logistiques, moyen de
paiement local, rupture de stock...). **Brazzaville** affiche la plus forte croissance mensuelle
mais part d'un CA encore faible : c'est un marché à potentiel à surveiller de près, candidat à un
investissement marketing ciblé pour accélérer son décollage.
""")

# ---- 4.4 Marketing ----
md("""\
### 4.4 Analyse marketing

**Formule ROI :** `ROI = (Revenus - Coût marketing) / Coût marketing`

**Question stratégique : quel canal mérite plus de budget ? Lequel doit être optimisé ou réduit ?**
""")

code("""\
canal_stats = (
    df_realise.groupby("canal_marketing")
    .agg(ca=("chiffre_affaires", "sum"), cout_marketing=("cout_marketing", "sum"))
    .reset_index()
)
canal_stats["roi"] = (canal_stats["ca"] - canal_stats["cout_marketing"]) / canal_stats["cout_marketing"]

retention_canal = (
    df_clean.groupby("canal_marketing")["nombre_commandes_par_client"]
    .apply(lambda s: (s > 1).mean())
    .reset_index(name="taux_retention")
)
canal_stats = canal_stats.merge(retention_canal, on="canal_marketing").sort_values("roi", ascending=False)
canal_stats
""")

code("""\
fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax.bar(canal_stats["canal_marketing"], canal_stats["roi"], color="#55A868")
ax.set_title("ROI marketing par canal")
for i, v in enumerate(canal_stats["roi"]):
    ax.text(i, v, f"{v:.0f}x", ha="center", va="bottom", fontsize=9)
plt.tight_layout(); plt.show()
""")

code("""\
x = np.arange(len(canal_stats)); w = 0.35
fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax2 = ax.twinx()
ax.bar(x - w/2, canal_stats["ca"], width=w, label="CA généré", color="#4C72B0")
ax2.bar(x + w/2, canal_stats["cout_marketing"], width=w, label="Coût marketing", color="#DD8452")
ax.set_xticks(x); ax.set_xticklabels(canal_stats["canal_marketing"])
ax.set_title("CA généré vs coût marketing par canal")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro_fmt))
ax.legend(loc="upper left"); ax2.legend(loc="upper right")
plt.tight_layout(); plt.show()
""")

md("""\
**Réponse à la question stratégique :** le canal **Email** a de très loin le meilleur ROI (~222x)
pour un coût marketing minime (≈2 300, soit le plus petit budget des 4 canaux) — c'est un signal
fort de **sous-investissement** : ce canal mérite clairement plus de budget. À l'inverse,
**Instagram Ads** capte le budget le plus important (~37 000, 3x le budget Google Ads) pour un ROI
parmi les plus faibles (~23x), et **Influenceur** a le ROI le plus bas (~20x) : ces deux canaux
doivent être **optimisés ou réduits** au profit d'Email et, dans une moindre mesure, de Google Ads
(meilleur ROI que Instagram/Influenceur pour un budget pourtant inférieur à Instagram). Les taux de
rétention par canal sont, eux, très proches (~95%) : le choix de canal doit donc se piloter sur le
ROI d'acquisition, pas sur la fidélisation.
""")

# ---- 4.5 Clients ----
md("""\
### 4.5 Analyse clients

**Question stratégique : comment améliorer la rétention ?**
""")

code("""\
nb_clients_total = df_clean["id_client"].nunique()
n_recurrents = (df_clean.groupby("id_client")["id_commande"].nunique() > 1).sum()
pct_recurrents = n_recurrents / nb_clients_total

print(f"Nombre total de clients   : {nb_clients_total}")
print(f"Clients récurrents        : {n_recurrents} ({pct_recurrents:.1%})")
""")

code("""\
clients_ca = df_realise.groupby("id_client")["chiffre_affaires"].sum().sort_values(ascending=False).reset_index()
clients_ca["rang_pct"] = np.arange(1, len(clients_ca) + 1) / len(clients_ca) * 100
clients_ca["ca_cum_pct"] = clients_ca["chiffre_affaires"].cumsum() / clients_ca["chiffre_affaires"].sum() * 100

n_20pct = int(np.ceil(0.2 * len(clients_ca)))
part_top20 = clients_ca["ca_cum_pct"].iloc[n_20pct - 1]
print(f"Part du CA générée par les 20% de clients les plus rentables : {part_top20:.1f}%")

fig, ax = plt.subplots(figsize=(7.5, 4.5))
ax.plot(clients_ca["rang_pct"], clients_ca["ca_cum_pct"], color="#4C72B0", lw=2)
ax.axvline(20, color="#C44E52", ls="--", lw=1)
ax.axhline(part_top20, color="#C44E52", ls="--", lw=1)
ax.set_title("Courbe de Pareto — concentration du CA par client")
ax.set_xlabel("% des clients (triés par CA décroissant)"); ax.set_ylabel("% du CA cumulé")
ax.text(22, part_top20 - 6, f"{part_top20:.1f}% du CA vient des 20% de clients", color="#C44E52")
plt.tight_layout(); plt.show()
""")

code("""\
top10 = clients_ca.head(10)[["id_client", "chiffre_affaires"]]
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.barh(top10["id_client"][::-1], top10["chiffre_affaires"][::-1], color="#4C72B0")
ax.set_title("Top 10 clients par chiffre d'affaires")
plt.tight_layout(); plt.show()
top10
""")

code("""\
# Segmentation simple : VIP (top 20% CLV) / Récurrent / Occasionnel
seg = df_clean.groupby("id_client").agg(
    nb_commandes=("id_commande", "nunique"),
    clv=("chiffre_affaires", "sum"),
).reset_index()

seuil_vip = seg["clv"].quantile(0.8)
def segment(row):
    if row["clv"] >= seuil_vip:
        return "VIP (top 20% CLV)"
    elif row["nb_commandes"] > 1:
        return "Récurrent"
    return "Occasionnel"
seg["segment"] = seg.apply(segment, axis=1)

print(seg["segment"].value_counts())

fig, ax = plt.subplots(figsize=(7.5, 4.5))
seg_colors = {"VIP (top 20% CLV)": "#C44E52", "Récurrent": "#4C72B0", "Occasionnel": "#B0B0B0"}
for seg_name, sub in seg.groupby("segment"):
    ax.scatter(sub["nb_commandes"], sub["clv"], label=seg_name, alpha=0.6, s=25, color=seg_colors[seg_name])
ax.set_title("Segmentation clients : nombre de commandes vs CLV")
ax.set_xlabel("Nombre de commandes"); ax.set_ylabel("CLV (CA total généré)")
ax.legend()
plt.tight_layout(); plt.show()
""")

code("""\
fig, ax = plt.subplots(figsize=(7.5, 4.2))
sns.histplot(df_realise["chiffre_affaires"], bins=50, kde=True, ax=ax, color="#4C72B0")
ax.set_title("Distribution du montant des commandes (panier)")
ax.set_xlabel("Chiffre d'affaires par commande")
plt.tight_layout(); plt.show()
""")

md("""\
**Réponse à la question stratégique :** avec **74% de clients récurrents** et **~64% du CA porté
par les 20% de clients les plus rentables**, AfriMarket a déjà une base fidèle solide — l'enjeu
n'est pas d'acquérir massivement mais de **retenir et faire grandir les segments Récurrent et
Occasionnel** vers le statut VIP. Leviers concrets : programme de fidélité ciblant les clients
« Récurrent » proches du seuil VIP, réactivation des « Occasionnels » via le canal Email (meilleur
ROI, cf. 4.4), et traitement prioritaire (SAV, garantie) des top clients identifiés en 4.5 pour
sécuriser la part de CA qu'ils représentent.
""")

# =============================================================================
# CONCLUSION
# =============================================================================
md("""\
## 5. Recommandations stratégiques

1. **Consolider l'Électronique tout en réduisant son taux de retour** (≈14%, le plus élevé de
   toutes les catégories) : renforcer le contrôle qualité fournisseur et enrichir les fiches
   produits (spécifications, guide de taille/compatibilité) pour réduire les retours liés à une
   mauvaise attente client, sans freiner l'investissement dans la catégorie qui génère 73% du CA
   et 81% du profit net.
2. **Réallouer le budget marketing d'Instagram Ads/Influenceur vers Email et Google Ads** : Email
   génère un ROI ~10x supérieur à Instagram Ads pour une fraction du budget ; un rééquilibrage
   progressif (ex. +50% budget Email, -20% Instagram Ads) peut augmenter le profit marketing net
   sans réduire le volume d'acquisition.
3. **Diagnostiquer et corriger le taux d'annulation anormal de Douala** (≈13% contre <1% dans les
   autres villes) avant d'y investir davantage : audit logistique et des moyens de paiement locaux
   en priorité, car c'est un problème opérationnel isolé et non une tendance générale.
4. **Investir en priorité sur les marchés à forte croissance mais encore petits** (Brazzaville,
   Douala hors annulations) pour capter la dynamique pendant qu'elle est favorable, en complément
   de la consolidation des places fortes (Kinshasa, Abidjan).
5. **Transformer les clients « Récurrent » en « VIP »** via un programme de fidélité ciblé (les
   20% de clients VIP portent déjà 64% du CA) et réactiver les clients « Occasionnels » via des
   campagnes Email personnalisées, le canal au meilleur rapport coût/efficacité.

## 6. Conclusion business

AfriMarket dispose d'un modèle rentable (marge nette estimée ≈33%) porté par l'Électronique et une
base clients majoritairement fidèle. Les 4 signaux remontés par la direction trouvent chacun une
explication précise dans les données : le taux de retour vient essentiellement de l'Électronique,
les dépenses marketing élevées sont mal réparties entre canaux (Instagram/Influenceur sur-financés
par rapport à leur ROI), les écarts de performance par ville sont concentrés sur un problème
opérationnel local à Douala plutôt qu'une faiblesse structurelle, et les variations de CA suivent
la saisonnalité de l'Électronique et de la Maison en fin d'année. **Les 5 actions ci-dessus sont
priorisées par impact/effort et actionnables dans les 3 prochains mois** ; le dashboard Streamlit
joint permet à la direction de suivre ces indicateurs en continu et de filtrer par ville, catégorie
et canal pour piloter la mise en œuvre.
""")

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.11"},
}

with open("AfriMarket_Analyse.ipynb", "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print("Notebook créé : AfriMarket_Analyse.ipynb")
