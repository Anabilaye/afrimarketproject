"""
AfriMarket - Pipeline de nettoyage, feature engineering et calcul des KPIs.
Ce module est la source unique de verite : il est importe par le notebook
Jupyter, le dashboard Streamlit et le script de generation du resume executif,
afin que les trois livrables affichent exactement les memes chiffres.
"""
import json
import numpy as np
import pandas as pd

RAW_PATH = "data/afrimarket_dataset_senior.csv"
CLEAN_PATH = "data/afrimarket_clean.csv"
KPI_PATH = "reports/kpis.json"

# ---------------------------------------------------------------------------
# 1. CHARGEMENT
# ---------------------------------------------------------------------------

def load_raw(path=RAW_PATH):
    return pd.read_csv(path)


# ---------------------------------------------------------------------------
# 2. AUDIT (retourne un dict de constats, sans modifier les donnees)
# ---------------------------------------------------------------------------

def audit(df):
    findings = {}
    findings["n_rows"] = len(df)
    findings["n_cols"] = df.shape[1]
    findings["dtypes"] = df.dtypes.astype(str).to_dict()
    findings["missing_values"] = df.isnull().sum().to_dict()
    findings["duplicate_rows_full"] = int(df.duplicated().sum())
    findings["duplicate_id_commande"] = int(df.duplicated(subset=["id_commande"]).sum())
    findings["villes_brutes"] = sorted(df["ville"].unique().tolist())
    findings["categories_brutes"] = sorted(df["categorie"].unique().tolist())
    findings["statuts_bruts"] = sorted(df["statut_commande"].unique().tolist())
    findings["prix_negatifs"] = int((df["prix_unitaire"] < 0).sum())
    findings["remise_negative"] = int((df["remise"] < 0).sum())
    findings["quantite_zero"] = int((df["quantite"] == 0).sum())
    findings["n_clients_uniques"] = int(df["id_client"].nunique())
    findings["n_commandes_uniques"] = int(df["id_commande"].nunique())
    findings["date_min"] = str(df["date_commande"].min())
    findings["date_max"] = str(df["date_commande"].max())
    return findings


# ---------------------------------------------------------------------------
# 3. NETTOYAGE -> df_clean
# ---------------------------------------------------------------------------

VILLE_MAP = {
    "Kinshassa": "Kinshasa",
}

CATEGORIE_MAP = {
    "electronique": "Électronique",
    "électronique": "Électronique",
}

STATUT_MAP = {
    "livrée": "Livrée",
    "retournée": "Retournée",
    "annulée": "Annulée",
}


def clean(df_raw):
    df = df_raw.copy()

    # a) Doublons stricts (meme id_commande) -> on garde la 1ere occurrence
    n_before = len(df)
    df = df.drop_duplicates(subset=["id_commande"], keep="first")
    n_dupes_removed = n_before - len(df)

    # b) Dates -> format datetime standard
    df["date_commande"] = pd.to_datetime(df["date_commande"], errors="coerce")

    # c) Villes : correction des fautes de frappe
    df["ville"] = df["ville"].str.strip().replace(VILLE_MAP)

    # d) Categories : uniformisation casse/accents (electronique -> Électronique)
    df["categorie"] = df["categorie"].str.strip().replace(CATEGORIE_MAP)

    # e) Statuts : uniformisation de la casse
    df["statut_commande"] = (
        df["statut_commande"].str.strip().str.lower().replace(STATUT_MAP)
    )

    # f) Remises negatives : erreur de saisie (signe) -> valeur absolue, cap [0, 0.30]
    df["remise"] = df["remise"].abs().clip(lower=0, upper=0.30)

    # g) Prix aberrants (negatifs) : erreur de signe -> valeur absolue
    df["prix_unitaire"] = df["prix_unitaire"].abs()

    # h) Quantites nulles : une commande a 0 article n'est pas exploitable -> suppression
    n_before_qty = len(df)
    df = df[df["quantite"] > 0].copy()
    n_qty_removed = n_before_qty - len(df)

    # i) Cout marketing / livraison : deja numeriques et positifs apres lecture pandas
    df["cout_marketing"] = df["cout_marketing"].abs()
    df["cout_livraison"] = df["cout_livraison"].abs()

    df = df.reset_index(drop=True)

    cleaning_log = {
        "doublons_supprimes": int(n_dupes_removed),
        "commandes_quantite_nulle_supprimees": int(n_qty_removed),
        "lignes_finales": int(len(df)),
    }
    return df, cleaning_log


# ---------------------------------------------------------------------------
# 4. FEATURE ENGINEERING
# ---------------------------------------------------------------------------

def add_features(df):
    df = df.copy()

    df["chiffre_affaires"] = (
        df["prix_unitaire"] * df["quantite"] * (1 - df["remise"])
    )

    # Hypothese de marge brute : cout de revient estime a 55% du prix (marge produit ~45%)
    COGS_RATIO = 0.55
    df["cout_produit_estime"] = df["prix_unitaire"] * df["quantite"] * COGS_RATIO
    df["marge_brute"] = df["chiffre_affaires"] - df["cout_produit_estime"]

    df["profit_net"] = (
        df["marge_brute"] - df["cout_livraison"] - df["cout_marketing"]
    )

    df["mois"] = df["date_commande"].dt.to_period("M").astype(str)
    df["mois_num"] = df["date_commande"].dt.month
    df["annee"] = df["date_commande"].dt.year

    df["indicateur_retour"] = (df["statut_commande"] == "Retournée").astype(int)
    df["indicateur_annulation"] = (df["statut_commande"] == "Annulée").astype(int)
    df["indicateur_livree"] = (df["statut_commande"] == "Livrée").astype(int)

    commandes_par_client = df.groupby("id_client")["id_commande"].transform("count")
    df["nombre_commandes_par_client"] = commandes_par_client

    ca_par_client = df.groupby("id_client")["chiffre_affaires"].transform("sum")
    df["valeur_vie_client"] = ca_par_client

    return df


# ---------------------------------------------------------------------------
# 5. KPIs / ANALYSES
# ---------------------------------------------------------------------------

def to_native(obj):
    """Convertit recursivement les types numpy/pandas en types Python natifs pour JSON."""
    if isinstance(obj, dict):
        return {str(k): to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_native(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (pd.Timestamp,)):
        return str(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def build_kpis(df):
    kpis = {}

    # 4.1 Performance globale
    livree = df  # CA calcule sur toutes commandes non annulees (annulees = CA perdu, exclu du CA realise)
    df_realise = df[df["statut_commande"] != "Annulée"]

    kpis["global"] = {
        "ca_total": df_realise["chiffre_affaires"].sum(),
        "profit_net_total": df_realise["profit_net"].sum(),
        "panier_moyen": df_realise["chiffre_affaires"].mean(),
        "nb_commandes": int(df["id_commande"].nunique()),
        "taux_annulation": df["indicateur_annulation"].mean(),
        "taux_retour": df["indicateur_retour"].mean(),
    }

    # 4.2 Par categorie
    cat = (
        df_realise.groupby("categorie")
        .agg(
            ca=("chiffre_affaires", "sum"),
            marge=("marge_brute", "sum"),
            profit=("profit_net", "sum"),
            nb_commandes=("id_commande", "nunique"),
        )
        .reset_index()
    )
    taux_retour_cat = df.groupby("categorie")["indicateur_retour"].mean().reset_index()
    taux_retour_cat.columns = ["categorie", "taux_retour"]
    cat = cat.merge(taux_retour_cat, on="categorie")
    kpis["par_categorie"] = cat.to_dict(orient="records")

    evo_cat = (
        df_realise.groupby(["mois", "categorie"])["chiffre_affaires"].sum().reset_index()
    )
    kpis["evolution_mensuelle_categorie"] = evo_cat.to_dict(orient="records")

    # 4.3 Geographique
    ville = (
        df_realise.groupby("ville")
        .agg(ca=("chiffre_affaires", "sum"), profit=("profit_net", "sum"))
        .reset_index()
    )
    taux_annulation_ville = df.groupby("ville")["indicateur_annulation"].mean().reset_index()
    taux_annulation_ville.columns = ["ville", "taux_annulation"]
    ville = ville.merge(taux_annulation_ville, on="ville")
    kpis["par_ville"] = ville.to_dict(orient="records")

    ca_mois_ville = df_realise.groupby(["mois", "ville"])["chiffre_affaires"].sum().reset_index()
    croissance = []
    for v in ca_mois_ville["ville"].unique():
        sub = ca_mois_ville[ca_mois_ville["ville"] == v].sort_values("mois")
        if len(sub) >= 2 and sub["chiffre_affaires"].iloc[0] > 0:
            g = (sub["chiffre_affaires"].iloc[-1] / sub["chiffre_affaires"].iloc[0] - 1) * 100
        else:
            g = np.nan
        croissance.append({"ville": v, "croissance_pct": g})
    kpis["croissance_mensuelle_ville"] = to_native(croissance)

    # 4.4 Marketing
    canal = (
        df_realise.groupby("canal_marketing")
        .agg(ca=("chiffre_affaires", "sum"), cout_marketing=("cout_marketing", "sum"))
        .reset_index()
    )
    canal["roi"] = (canal["ca"] - canal["cout_marketing"]) / canal["cout_marketing"]
    retention_canal = (
        df.groupby("canal_marketing")["nombre_commandes_par_client"]
        .apply(lambda s: (s > 1).mean())
        .reset_index()
    )
    retention_canal.columns = ["canal_marketing", "taux_retention"]
    canal = canal.merge(retention_canal, on="canal_marketing")
    kpis["par_canal"] = canal.to_dict(orient="records")

    # 4.5 Clients
    clients = df_realise.groupby("id_client")["chiffre_affaires"].sum().sort_values(ascending=False)
    n_clients = len(clients)
    n_recurrents = (df.groupby("id_client")["id_commande"].nunique() > 1).sum()
    kpis["clients"] = {
        "nb_clients_total": int(df["id_client"].nunique()),
        "pct_clients_recurrents": float(n_recurrents / df["id_client"].nunique()),
    }

    cum = clients.cumsum() / clients.sum()
    n_20pct = max(1, int(np.ceil(0.2 * n_clients)))
    part_ca_top20 = float(cum.iloc[n_20pct - 1])
    kpis["clients"]["pareto_part_ca_top20pct_clients"] = part_ca_top20

    top10 = clients.head(10).reset_index()
    top10.columns = ["id_client", "ca_total"]
    kpis["clients"]["top10"] = top10.to_dict(orient="records")

    return to_native(kpis)


# ---------------------------------------------------------------------------
# 6. PIPELINE COMPLET
# ---------------------------------------------------------------------------

def run_pipeline(raw_path=RAW_PATH, save=True):
    df_raw = load_raw(raw_path)
    audit_findings = audit(df_raw)
    df_clean, cleaning_log = clean(df_raw)
    df_clean = add_features(df_clean)
    kpis = build_kpis(df_clean)

    if save:
        df_clean.to_csv(CLEAN_PATH, index=False)
        with open(KPI_PATH, "w", encoding="utf-8") as f:
            json.dump(
                {"audit": to_native(audit_findings), "cleaning_log": cleaning_log, "kpis": kpis},
                f,
                ensure_ascii=False,
                indent=2,
            )

    return df_clean, audit_findings, cleaning_log, kpis


if __name__ == "__main__":
    df_clean, audit_findings, cleaning_log, kpis = run_pipeline()
    print("Audit:", json.dumps(to_native(audit_findings), ensure_ascii=False, indent=2))
    print("Cleaning log:", cleaning_log)
    print("KPIs global:", kpis["global"])
