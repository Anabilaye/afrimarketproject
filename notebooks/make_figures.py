"""Genere les figures PNG utilisees dans le notebook et le resume executif."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import pandas as pd
import numpy as np

from pipeline import run_pipeline

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 130
plt.rcParams["font.size"] = 10
plt.rcParams["axes.titleweight"] = "bold"

FIG_DIR = "notebooks/figures"

PALETTE = {
    "Électronique": "#4C72B0",
    "Maison": "#DD8452",
    "Mode": "#55A868",
    "Beauté": "#C44E52",
}


def euro(x, pos):
    return f"{x/1000:,.0f}k".replace(",", " ")


def savefig(fig, name):
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/{name}.png", bbox_inches="tight")
    plt.close(fig)


def main():
    df, audit_findings, cleaning_log, kpis = run_pipeline(save=True)
    df_realise = df[df["statut_commande"] != "Annulée"]

    # ------------------------------------------------------------------
    # 4.2 CA par categorie (barplot)
    # ------------------------------------------------------------------
    cat_df = pd.DataFrame(kpis["par_categorie"]).sort_values("ca", ascending=False)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    colors = [PALETTE.get(c, "#888") for c in cat_df["categorie"]]
    ax.bar(cat_df["categorie"], cat_df["ca"], color=colors)
    ax.set_title("Chiffre d'affaires par catégorie")
    ax.set_ylabel("CA (FCFA/€ équivalent)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro))
    for i, v in enumerate(cat_df["ca"]):
        ax.text(i, v, f"{v/1000:,.0f}k".replace(",", " "), ha="center", va="bottom", fontsize=9)
    savefig(fig, "01_ca_par_categorie")

    # ------------------------------------------------------------------
    # 4.2 Marge et profit par categorie
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    x = np.arange(len(cat_df))
    w = 0.35
    ax.bar(x - w/2, cat_df["marge"], width=w, label="Marge brute", color="#4C72B0")
    ax.bar(x + w/2, cat_df["profit"], width=w, label="Profit net", color="#55A868")
    ax.set_xticks(x)
    ax.set_xticklabels(cat_df["categorie"])
    ax.set_title("Marge brute vs profit net par catégorie")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro))
    ax.legend()
    savefig(fig, "02_marge_profit_categorie")

    # ------------------------------------------------------------------
    # 4.2 Taux de retour par categorie
    # ------------------------------------------------------------------
    cat_ret = cat_df.sort_values("taux_retour", ascending=False)
    fig, ax = plt.subplots(figsize=(7, 4))
    colors = [PALETTE.get(c, "#888") for c in cat_ret["categorie"]]
    ax.barh(cat_ret["categorie"], cat_ret["taux_retour"] * 100, color=colors)
    ax.set_title("Taux de retour par catégorie (%)")
    ax.set_xlabel("Taux de retour (%)")
    for i, v in enumerate(cat_ret["taux_retour"] * 100):
        ax.text(v, i, f" {v:.1f}%", va="center", fontsize=9)
    savefig(fig, "03_taux_retour_categorie")

    # ------------------------------------------------------------------
    # 4.2 Evolution mensuelle du CA par categorie (line plot)
    # ------------------------------------------------------------------
    evo = pd.DataFrame(kpis["evolution_mensuelle_categorie"])
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for cat_name, sub in evo.groupby("categorie"):
        sub = sub.sort_values("mois")
        ax.plot(sub["mois"], sub["chiffre_affaires"], marker="o", label=cat_name,
                color=PALETTE.get(cat_name, "#888"))
    ax.set_title("Évolution mensuelle du chiffre d'affaires par catégorie")
    ax.set_ylabel("CA")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro))
    ax.legend()
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    savefig(fig, "04_evolution_mensuelle_categorie")

    # ------------------------------------------------------------------
    # 4.3 CA par ville
    # ------------------------------------------------------------------
    ville_df = pd.DataFrame(kpis["par_ville"]).sort_values("ca", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(ville_df["ville"], ville_df["ca"], color="#4C72B0")
    ax.set_title("Chiffre d'affaires par ville")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro))
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    savefig(fig, "05_ca_par_ville")

    # ------------------------------------------------------------------
    # 4.3 Taux d'annulation par ville
    # ------------------------------------------------------------------
    ville_ann = ville_df.sort_values("taux_annulation", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    colors = ["#C44E52" if t > 0.05 else "#4C72B0" for t in ville_ann["taux_annulation"]]
    ax.bar(ville_ann["ville"], ville_ann["taux_annulation"] * 100, color=colors)
    ax.set_title("Taux d'annulation par ville (%)")
    ax.set_ylabel("Taux d'annulation (%)")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    savefig(fig, "06_taux_annulation_ville")

    # ------------------------------------------------------------------
    # 4.4 ROI par canal marketing
    # ------------------------------------------------------------------
    canal_df = pd.DataFrame(kpis["par_canal"]).sort_values("roi", ascending=False)
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.bar(canal_df["canal_marketing"], canal_df["roi"], color="#55A868")
    ax.set_title("ROI marketing par canal  =  (CA - Coût) / Coût")
    ax.set_ylabel("ROI (x)")
    for i, v in enumerate(canal_df["roi"]):
        ax.text(i, v, f"{v:.0f}x", ha="center", va="bottom", fontsize=9)
    savefig(fig, "07_roi_par_canal")

    # ------------------------------------------------------------------
    # 4.4 CA vs cout marketing par canal
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    x = np.arange(len(canal_df))
    w = 0.35
    ax2 = ax.twinx()
    ax.bar(x - w/2, canal_df["ca"], width=w, label="CA généré", color="#4C72B0")
    ax2.bar(x + w/2, canal_df["cout_marketing"], width=w, label="Coût marketing", color="#DD8452")
    ax.set_xticks(x)
    ax.set_xticklabels(canal_df["canal_marketing"])
    ax.set_title("CA généré vs coût marketing par canal")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(euro))
    ax.legend(loc="upper left")
    ax2.legend(loc="upper right")
    savefig(fig, "08_ca_vs_cout_canal")

    # ------------------------------------------------------------------
    # 4.5 Pareto clients
    # ------------------------------------------------------------------
    clients = df_realise.groupby("id_client")["chiffre_affaires"].sum().sort_values(ascending=False).reset_index()
    clients["rang_pct"] = (np.arange(1, len(clients) + 1) / len(clients)) * 100
    clients["ca_cum_pct"] = clients["chiffre_affaires"].cumsum() / clients["chiffre_affaires"].sum() * 100

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(clients["rang_pct"], clients["ca_cum_pct"], color="#4C72B0", lw=2)
    ax.axvline(20, color="#C44E52", ls="--", lw=1)
    ax.axhline(kpis["clients"]["pareto_part_ca_top20pct_clients"] * 100, color="#C44E52", ls="--", lw=1)
    ax.set_title("Courbe de Pareto — concentration du CA par client")
    ax.set_xlabel("% des clients (triés par CA décroissant)")
    ax.set_ylabel("% du CA cumulé")
    ax.text(22, kpis["clients"]["pareto_part_ca_top20pct_clients"] * 100 - 5,
            f"{kpis['clients']['pareto_part_ca_top20pct_clients']*100:.1f}% du CA\nvient des 20% de clients", color="#C44E52")
    savefig(fig, "09_pareto_clients")

    # ------------------------------------------------------------------
    # 4.5 Top 10 clients
    # ------------------------------------------------------------------
    top10 = pd.DataFrame(kpis["clients"]["top10"])
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh(top10["id_client"][::-1], top10["ca_total"][::-1], color="#4C72B0")
    ax.set_title("Top 10 clients par chiffre d'affaires")
    ax.set_xlabel("CA total")
    savefig(fig, "10_top10_clients")

    # ------------------------------------------------------------------
    # Distribution du panier (distribution plot)
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    sns.histplot(df_realise["chiffre_affaires"], bins=50, kde=True, ax=ax, color="#4C72B0")
    ax.set_title("Distribution du montant des commandes (panier)")
    ax.set_xlabel("Chiffre d'affaires par commande")
    savefig(fig, "11_distribution_panier")

    # ------------------------------------------------------------------
    # Heatmap CA mois x ville
    # ------------------------------------------------------------------
    ca_mois_ville = df_realise.groupby(["mois", "ville"])["chiffre_affaires"].sum().reset_index()
    pivot = ca_mois_ville.pivot(index="ville", columns="mois", values="chiffre_affaires").fillna(0)
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.heatmap(pivot, annot=False, fmt=".0f", cmap="YlGnBu", ax=ax, cbar_kws={"label": "CA"})
    ax.set_title("Heatmap du CA par ville et par mois")
    savefig(fig, "12_heatmap_ca_ville_mois")

    # ------------------------------------------------------------------
    # Segmentation clients (nb commandes vs CLV) - scatter
    # ------------------------------------------------------------------
    seg = df.groupby("id_client").agg(
        nb_commandes=("id_commande", "nunique"),
        clv=("chiffre_affaires", "sum"),
    ).reset_index()

    def segment(row):
        if row["clv"] >= seg["clv"].quantile(0.8):
            return "VIP (top 20% CLV)"
        elif row["nb_commandes"] > 1:
            return "Récurrent"
        else:
            return "Occasionnel"
    seg["segment"] = seg.apply(segment, axis=1)

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    seg_colors = {"VIP (top 20% CLV)": "#C44E52", "Récurrent": "#4C72B0", "Occasionnel": "#B0B0B0"}
    for seg_name, sub in seg.groupby("segment"):
        ax.scatter(sub["nb_commandes"], sub["clv"], label=seg_name, alpha=0.6, s=25, color=seg_colors[seg_name])
    ax.set_title("Segmentation clients : nombre de commandes vs valeur vie client (CLV)")
    ax.set_xlabel("Nombre de commandes")
    ax.set_ylabel("CLV (CA total généré)")
    ax.legend()
    savefig(fig, "13_segmentation_clients")
    seg.to_csv("data/segmentation_clients.csv", index=False)

    print("Toutes les figures ont été générées dans", FIG_DIR)
    return kpis, seg


if __name__ == "__main__":
    main()
