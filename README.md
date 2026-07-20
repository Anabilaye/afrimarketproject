# 🛒 AfriMarket — Analyse Stratégique des Données Commerciales

Projet Data Analyst : audit, nettoyage, feature engineering et analyse business complète de 6 mois
d'activité e-commerce d'AfriMarket, avec dashboard interactif et livrables prêts pour la direction
(résumé exécutif, rapport détaillé, présentation PowerPoint).

## Contexte

AfriMarket est un e-commerce panafricain opérant dans 8 villes d'Afrique francophone (Abidjan,
Brazzaville, Cotonou, Dakar, Douala, Kinshasa, Libreville, Lomé) sur 4 catégories de produits
(Électronique, Mode, Beauté, Maison). La direction a identifié quatre signaux à investiguer avant
toute décision d'allocation budgétaire :

- des variations importantes du chiffre d'affaires ;
- un taux de retour préoccupant sur certains produits ;
- des dépenses marketing élevées ;
- des différences de performance selon les villes.

Ce projet répond point par point à ces quatre constats à partir de 6 mois de données commerciales
brutes (`2025-07-01` → `2025-12-31`), volontairement salies (doublons, incohérences, valeurs
aberrantes) pour refléter des conditions réelles.

L'énoncé complet de la mission est disponible dans [`Python - Analyse AfriMarket.docx`](Python%20-%20Analyse%20AfriMarket.docx).

## Structure du projet

```
Projet AfriMarket/
├── README.md                          Ce fichier
├── requirements.txt                   Dépendances pour déployer dashboard/app.py (Streamlit Cloud)
├── Python - Analyse AfriMarket.docx    Énoncé de la mission
│
├── assets/
│   └── logo_afrimarket.png            Logo AfriMarket (charte graphique)
│
├── data/
│   ├── afrimarket_dataset_senior.csv  Jeu de données brut (10 100 lignes, source)
│   ├── afrimarket_clean.csv           Jeu de données nettoyé + enrichi (df_clean, 9 400 lignes)
│   └── segmentation_clients.csv       Segmentation clients (VIP / Récurrent / Occasionnel)
│
├── notebooks/
│   ├── AfriMarket_Analyse.ipynb       ⭐ Notebook principal (audit, nettoyage, feature engineering, 5 analyses, visualisations)
│   ├── pipeline.py                    Module réutilisable : audit(), clean(), add_features(), build_kpis()
│   ├── make_figures.py                Génère les 15 graphiques PNG (matplotlib/seaborn) à partir de pipeline.py
│   ├── build_notebook.py              Génère AfriMarket_Analyse.ipynb par assemblage de cellules (nbformat)
│   └── figures/                       15 graphiques exportés en PNG (réutilisés dans les rapports)
│
├── dashboard/
│   └── app.py                         ⭐ Dashboard interactif Streamlit (filtres + Plotly)
│
└── reports/
    ├── kpis.json                      Tous les KPIs calculés (source unique pour les rapports)
    ├── Resume_Executif_AfriMarket.docx   ⭐ Résumé exécutif (5 pages max)
    ├── Rapport_Complet_AfriMarket.docx   ⭐ Rapport détaillé complet (15 pages, version Word éditable)
    ├── Rapport_Complet_AfriMarket.pdf    ⭐ Rapport détaillé complet (PDF, pour diffusion)
    ├── AfriMarket_Presentation.pptx      ⭐ Présentation PowerPoint pour la direction (11 slides)
    ├── AfriMarket_Analyse_apercu.html    Export HTML du notebook exécuté (lecture sans Jupyter)
    ├── build_executive_summary.py     Génère Resume_Executif_AfriMarket.docx à partir de kpis.json
    ├── build_full_report.py           Génère Rapport_Complet_AfriMarket.docx à partir de kpis.json
    ├── build_presentation.py          Génère AfriMarket_Presentation.pptx à partir de kpis.json
    └── screenshots/                   Captures d'écran de vérification (dashboard, PDF, PPT)
```

⭐ = livrables principaux attendus par la mission.

## Données

Le fichier source (`data/afrimarket_dataset_senior.csv`) contient 10 100 lignes / 14 colonnes
couvrant 6 mois d'activité (`2025-07-01` → `2025-12-31`), 1 772 clients uniques, 8 villes et
4 catégories de produits. Il ne contient aucune valeur manquante (`NaN`) mais de nombreuses
incohérences silencieuses, volontairement injectées pour l'exercice :

| Problème identifié | Ampleur | Traitement appliqué |
|---|---|---|
| Doublons stricts (`id_commande`) | 100 lignes | Suppression (1ère occurrence conservée) |
| Ville mal orthographiée | `"Kinshassa"` vs `"Kinshasa"` | Fusion des libellés |
| Catégorie dupliquée (casse/accent) | `"electronique"` vs `"Électronique"` | Fusion des libellés |
| Casse incohérente des statuts | `"retournée"` vs `"Livrée"`/`"Annulée"` | Uniformisation |
| Prix unitaire négatif | 632 lignes (dont 610 exactement à -50) | Valeur absolue |
| Remise négative | 614 lignes (toutes exactement à -0.10) | Valeur absolue, bornée à [0, 0.30] |
| Quantité nulle | 608 lignes | Suppression (commande non exploitable) |

➡️ Après nettoyage : **9 400 lignes exploitables** sur **1 747 clients uniques** (`data/afrimarket_clean.csv`).

### Feature engineering

En l'absence de coût de revient réel dans les données, le coût produit est estimé à **55% du prix
de vente** (hypothèse de marge brute théorique de 45%, cohérente avec le e-commerce de grande
consommation — documentée et assumée dans tous les livrables).

| Variable créée | Formule |
|---|---|
| `chiffre_affaires` | `prix_unitaire × quantité × (1 − remise)` |
| `marge_brute` | `chiffre_affaires − (prix_unitaire × quantité × 55%)` |
| `profit_net` | `marge_brute − cout_livraison − cout_marketing` |
| `mois` | Période calendaire de la commande |
| `indicateur_retour` / `indicateur_annulation` | 1 si statut = Retournée / Annulée |
| `nombre_commandes_par_client` | Fréquence d'achat du client |
| `valeur_vie_client` (CLV simplifiée) | Somme du CA généré par le client sur la période |

## Résultats clés

| Indicateur | Valeur |
|---|---|
| Chiffre d'affaires total (hors annulations) | **2 385 987** |
| Profit net estimé | **794 518** (marge nette ≈ 33%) |
| Panier moyen | 258.87 |
| Taux d'annulation | 1.9% |
| Taux de retour | 8.1% |

**Réponses aux 4 questions stratégiques de la direction :**

1. **Quelle catégorie prioriser ?** L'Électronique génère 74% du CA et 81% du profit net, mais
   aussi le taux de retour le plus élevé (13.8% contre 2.8% pour la Beauté) — à prioriser en
   investissement ET à optimiser en qualité produit.
2. **Où investir davantage ?** Kinshasa et Abidjan sont les places fortes à consolider. Douala
   cumule un bon CA et un taux d'annulation anormal (12.9% contre ~0% ailleurs) — un problème
   opérationnel local à auditer avant d'investir.
3. **Quel canal marketing financer ?** Email a le meilleur ROI (~222x) pour le plus petit budget —
   sous-investi. Instagram Ads capte le plus gros budget pour un ROI parmi les plus faibles (~23x)
   — à réduire/optimiser.
4. **Comment améliorer la rétention ?** 74% de clients récurrents, 64% du CA porté par les 20% de
   clients les plus rentables (Pareto) — fidéliser plutôt qu'acquérir en masse.

Le détail complet (audit, méthodologie, 5 analyses illustrées, hypothèses et limites) est dans le
[notebook](notebooks/AfriMarket_Analyse.ipynb) et le [rapport complet](reports/Rapport_Complet_AfriMarket.pdf).

## 5 recommandations stratégiques

1. **Réduire le taux de retour Électronique** — contrôle qualité fournisseur + fiches produits enrichies.
2. **Réallouer le budget marketing vers Email et Google Ads** — au détriment d'Instagram Ads / Influenceur.
3. **Auditer les annulations à Douala** — diagnostic logistique/paiement avant tout investissement.
4. **Investir sur les marchés à forte croissance** — Brazzaville notamment, en complément de Kinshasa/Abidjan.
5. **Convertir les clients récurrents en VIP** — programme de fidélité + réactivation Email des occasionnels.

## Installation

Prérequis : Python 3.11+.

```bash
pip install pandas numpy matplotlib seaborn plotly streamlit openpyxl python-docx python-pptx nbformat nbconvert ipykernel
```

Le fichier [`requirements.txt`](requirements.txt) à la racine ne liste que les dépendances du
**dashboard** (`pandas`, `numpy`, `plotly`, `streamlit`) — c'est celui à utiliser pour un déploiement
sur Streamlit Community Cloud. Les autres packages (matplotlib/seaborn, python-docx, python-pptx,
nbformat/nbconvert) ne sont nécessaires que pour régénérer les figures, le notebook ou les rapports
en local.

## Utilisation

### Consulter le notebook d'analyse

Ouvrir [`notebooks/AfriMarket_Analyse.ipynb`](notebooks/AfriMarket_Analyse.ipynb) dans Jupyter/VS
Code, ou consulter l'export HTML statique [`reports/AfriMarket_Analyse_apercu.html`](reports/AfriMarket_Analyse_apercu.html)
sans installer Jupyter.

### Lancer le dashboard Streamlit

```bash
streamlit run dashboard/app.py
```

Le dashboard lit `data/afrimarket_clean.csv` et propose 5 onglets (Performance globale, Catégories,
Géographie, Marketing, Clients) avec des filtres par période, ville, catégorie, canal marketing et
statut de commande.

**Déploiement sur Streamlit Community Cloud :** pousser ce dépôt sur GitHub, puis créer une app en
pointant sur `dashboard/app.py` comme fichier principal (le `requirements.txt` racine sera détecté
automatiquement).

### Régénérer les livrables

Chaque script se relance indépendamment depuis la racine du projet et reproduit exactement les
mêmes chiffres (tous alimentés par `reports/kpis.json`, lui-même produit par `notebooks/pipeline.py`) :

```bash
# 1. Recalcule df_clean, les KPIs (reports/kpis.json) et les 15 figures
python notebooks/make_figures.py

# 2. Reconstruit puis exécute le notebook
python notebooks/build_notebook.py
jupyter nbconvert --to notebook --execute --inplace notebooks/AfriMarket_Analyse.ipynb

# 3. Régénère le résumé exécutif (Word, 5 pages)
python reports/build_executive_summary.py

# 4. Régénère le rapport complet (Word, 15 pages)
python reports/build_full_report.py

# 5. Régénère la présentation PowerPoint (11 slides)
python reports/build_presentation.py
```

Le logo (`assets/logo_afrimarket.png`) est intégré automatiquement dans le résumé exécutif, le
rapport complet et la présentation dès lors qu'il est présent à cet emplacement.

Pour exporter le rapport Word en PDF (nécessite Microsoft Word installé, via automatisation COM sur
Windows) :

```python
import win32com.client as wc
word = wc.gencache.EnsureDispatch("Word.Application")
doc = word.Documents.Open(r"reports\Rapport_Complet_AfriMarket.docx")
doc.SaveAs2(r"reports\Rapport_Complet_AfriMarket.pdf", FileFormat=17)
doc.Close(False)
word.Quit()
```

## Charte graphique

Tous les livrables (résumé exécutif, rapport complet, présentation) partagent la même identité
visuelle :

- **Bleu marine** `#1F3A5F` — titres, en-têtes, fonds principaux
- **Corail** `#C44E52` — accents, filets, mise en avant
- **Gris** `#555555` — texte secondaire
- Logo AfriMarket (`assets/logo_afrimarket.png`) en page de garde / en-tête

## Limites méthodologiques

- La marge brute repose sur une hypothèse de coût de revient à 55% du prix de vente (non fournie
  dans les données sources) : les montants de marge/profit sont des estimations, pas des valeurs
  comptables auditées.
- Les prix négatifs à exactement -50 et les remises négatives à exactement -0.10 partagent une
  signature statistique (variance quasi nulle) suggérant une erreur système plutôt qu'une saisie
  manuelle dispersée ; la correction par valeur absolue reste une hypothèse de nettoyage.
- Les 608 commandes à quantité nulle ont été supprimées faute de pouvoir reconstituer une valeur
  plausible (perte de 6% du volume brut).
- La période couverte (6 mois) ne permet pas de conclure sur une saisonnalité annuelle complète.

## Diffusion

Documents à usage interne — **Direction générale AfriMarket, confidentiel**.
