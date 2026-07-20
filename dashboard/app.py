"""
AfriMarket - Dashboard interactif Streamlit
Lancement : streamlit run dashboard/app.py
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="AfriMarket — Dashboard", page_icon="🛒", layout="wide")

PALETTE = {"Électronique": "#4C72B0", "Maison": "#DD8452", "Mode": "#55A868", "Beauté": "#C44E52"}
DATA_PATH = "data/afrimarket_clean.csv"


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH, parse_dates=["date_commande"])
    return df


df = load_data()

# ---------------------------------------------------------------------------
# SIDEBAR — FILTRES
# ---------------------------------------------------------------------------
st.sidebar.title("🛒 AfriMarket")
st.sidebar.caption("Filtres du dashboard")

date_min, date_max = df["date_commande"].min(), df["date_commande"].max()
date_range = st.sidebar.date_input(
    "Période", value=(date_min, date_max), min_value=date_min, max_value=date_max
)

villes = st.sidebar.multiselect("Ville", sorted(df["ville"].unique()), default=sorted(df["ville"].unique()))
categories = st.sidebar.multiselect("Catégorie", sorted(df["categorie"].unique()), default=sorted(df["categorie"].unique()))
canaux = st.sidebar.multiselect("Canal marketing", sorted(df["canal_marketing"].unique()), default=sorted(df["canal_marketing"].unique()))
statuts = st.sidebar.multiselect("Statut commande", sorted(df["statut_commande"].unique()), default=sorted(df["statut_commande"].unique()))

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start_date, end_date = date_min, date_max

mask = (
    df["date_commande"].between(start_date, end_date)
    & df["ville"].isin(villes)
    & df["categorie"].isin(categories)
    & df["canal_marketing"].isin(canaux)
    & df["statut_commande"].isin(statuts)
)
dff = df[mask].copy()
dff_realise = dff[dff["statut_commande"] != "Annulée"]

st.sidebar.markdown("---")
st.sidebar.caption(f"{len(dff):,} commandes sélectionnées sur {len(df):,} au total".replace(",", " "))

# ---------------------------------------------------------------------------
# EN-TETE + KPIs
# ---------------------------------------------------------------------------
st.title("AfriMarket — Dashboard d'analyse commerciale")
st.caption("Données nettoyées (df_clean) — 6 mois d'activité — usage interne Data/Direction")

if dff.empty:
    st.warning("Aucune donnée ne correspond aux filtres sélectionnés.")
    st.stop()

ca_total = dff_realise["chiffre_affaires"].sum()
profit_total = dff_realise["profit_net"].sum()
panier_moyen = dff_realise["chiffre_affaires"].mean()
taux_annulation = dff["indicateur_annulation"].mean()
taux_retour = dff["indicateur_retour"].mean()
nb_clients = dff["id_client"].nunique()

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("CA total", f"{ca_total:,.0f}".replace(",", " "))
c2.metric("Profit net estimé", f"{profit_total:,.0f}".replace(",", " "))
c3.metric("Panier moyen", f"{panier_moyen:,.2f}".replace(",", " "))
c4.metric("Taux d'annulation", f"{taux_annulation*100:.1f}%")
c5.metric("Taux de retour", f"{taux_retour*100:.1f}%")
c6.metric("Clients uniques", f"{nb_clients:,}".replace(",", " "))

st.markdown("---")

tab_global, tab_cat, tab_geo, tab_mkt, tab_client = st.tabs(
    ["📊 Performance globale", "🏷️ Catégories", "🌍 Géographie", "📣 Marketing", "👥 Clients"]
)

# ---------------------------------------------------------------------------
# TAB 1 — PERFORMANCE GLOBALE
# ---------------------------------------------------------------------------
with tab_global:
    col1, col2 = st.columns(2)

    evo = dff_realise.groupby(dff_realise["date_commande"].dt.to_period("M").astype(str))["chiffre_affaires"].sum().reset_index()
    evo.columns = ["mois", "chiffre_affaires"]
    fig = px.line(evo, x="mois", y="chiffre_affaires", markers=True, title="Évolution mensuelle du CA")
    fig.update_traces(line_color="#4C72B0")
    col1.plotly_chart(fig, use_container_width=True)

    statut_counts = dff["statut_commande"].value_counts().reset_index()
    statut_counts.columns = ["statut_commande", "nb"]
    fig2 = px.pie(statut_counts, names="statut_commande", values="nb", title="Répartition des commandes par statut",
                  color="statut_commande",
                  color_discrete_map={"Livrée": "#55A868", "Retournée": "#C44E52", "Annulée": "#B0B0B0"})
    col2.plotly_chart(fig2, use_container_width=True)

    fig3 = px.histogram(dff_realise, x="chiffre_affaires", nbins=50, title="Distribution du montant des commandes")
    fig3.update_traces(marker_color="#4C72B0")
    st.plotly_chart(fig3, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 2 — CATEGORIES
# ---------------------------------------------------------------------------
with tab_cat:
    cat_stats = (
        dff_realise.groupby("categorie")
        .agg(ca=("chiffre_affaires", "sum"), marge=("marge_brute", "sum"), profit=("profit_net", "sum"),
             nb_commandes=("id_commande", "nunique"))
        .reset_index()
    )
    taux_retour_cat = dff.groupby("categorie")["indicateur_retour"].mean().reset_index(name="taux_retour")
    cat_stats = cat_stats.merge(taux_retour_cat, on="categorie").sort_values("ca", ascending=False)

    col1, col2 = st.columns(2)
    fig = px.bar(cat_stats, x="categorie", y="ca", color="categorie", color_discrete_map=PALETTE,
                 title="CA par catégorie", text_auto=".2s")
    col1.plotly_chart(fig, use_container_width=True)

    fig2 = px.bar(cat_stats.sort_values("taux_retour"), x="taux_retour", y="categorie", orientation="h",
                  color="categorie", color_discrete_map=PALETTE, title="Taux de retour par catégorie")
    fig2.update_xaxes(tickformat=".0%")
    col2.plotly_chart(fig2, use_container_width=True)

    evo_cat = dff_realise.copy()
    evo_cat["mois"] = evo_cat["date_commande"].dt.to_period("M").astype(str)
    evo_cat = evo_cat.groupby(["mois", "categorie"])["chiffre_affaires"].sum().reset_index()
    fig3 = px.line(evo_cat, x="mois", y="chiffre_affaires", color="categorie", markers=True,
                   color_discrete_map=PALETTE, title="Évolution mensuelle du CA par catégorie")
    st.plotly_chart(fig3, use_container_width=True)

    fig4 = px.bar(cat_stats, x="categorie", y=["marge", "profit"], barmode="group",
                  title="Marge brute vs profit net par catégorie")
    st.plotly_chart(fig4, use_container_width=True)

    st.dataframe(cat_stats.style.format({"ca": "{:,.0f}", "marge": "{:,.0f}", "profit": "{:,.0f}", "taux_retour": "{:.1%}"}),
                 use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 3 — GEOGRAPHIE
# ---------------------------------------------------------------------------
with tab_geo:
    ville_stats = (
        dff_realise.groupby("ville")
        .agg(ca=("chiffre_affaires", "sum"), profit=("profit_net", "sum"))
        .reset_index()
    )
    taux_ann_ville = dff.groupby("ville")["indicateur_annulation"].mean().reset_index(name="taux_annulation")
    ville_stats = ville_stats.merge(taux_ann_ville, on="ville").sort_values("ca", ascending=False)

    col1, col2 = st.columns(2)
    fig = px.bar(ville_stats, x="ville", y="ca", title="CA par ville", text_auto=".2s", color="ca",
                 color_continuous_scale="Blues")
    col1.plotly_chart(fig, use_container_width=True)

    fig2 = px.bar(ville_stats.sort_values("taux_annulation", ascending=False), x="ville", y="taux_annulation",
                  title="Taux d'annulation par ville", color="taux_annulation", color_continuous_scale="Reds")
    fig2.update_yaxes(tickformat=".0%")
    col2.plotly_chart(fig2, use_container_width=True)

    ca_mois_ville = dff_realise.copy()
    ca_mois_ville["mois"] = ca_mois_ville["date_commande"].dt.to_period("M").astype(str)
    ca_mois_ville = ca_mois_ville.groupby(["mois", "ville"])["chiffre_affaires"].sum().reset_index()
    pivot = ca_mois_ville.pivot(index="ville", columns="mois", values="chiffre_affaires").fillna(0)
    fig3 = px.imshow(pivot, aspect="auto", color_continuous_scale="YlGnBu", title="Heatmap CA par ville et par mois")
    st.plotly_chart(fig3, use_container_width=True)

    st.dataframe(ville_stats.style.format({"ca": "{:,.0f}", "profit": "{:,.0f}", "taux_annulation": "{:.1%}"}),
                 use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 4 — MARKETING
# ---------------------------------------------------------------------------
with tab_mkt:
    canal_stats = (
        dff_realise.groupby("canal_marketing")
        .agg(ca=("chiffre_affaires", "sum"), cout_marketing=("cout_marketing", "sum"))
        .reset_index()
    )
    canal_stats["roi"] = (canal_stats["ca"] - canal_stats["cout_marketing"]) / canal_stats["cout_marketing"]
    retention_canal = (
        dff.groupby("canal_marketing")["nombre_commandes_par_client"]
        .apply(lambda s: (s > 1).mean())
        .reset_index(name="taux_retention")
    )
    canal_stats = canal_stats.merge(retention_canal, on="canal_marketing").sort_values("roi", ascending=False)

    st.info("Formule ROI = (CA généré − Coût marketing) / Coût marketing", icon="ℹ️")

    col1, col2 = st.columns(2)
    fig = px.bar(canal_stats, x="canal_marketing", y="roi", title="ROI par canal marketing", text_auto=".1f",
                 color="roi", color_continuous_scale="Greens")
    col1.plotly_chart(fig, use_container_width=True)

    fig2 = go.Figure()
    fig2.add_bar(x=canal_stats["canal_marketing"], y=canal_stats["ca"], name="CA généré", marker_color="#4C72B0")
    fig2.add_bar(x=canal_stats["canal_marketing"], y=canal_stats["cout_marketing"], name="Coût marketing", marker_color="#DD8452")
    fig2.update_layout(barmode="group", title="CA généré vs coût marketing par canal")
    col2.plotly_chart(fig2, use_container_width=True)

    fig3 = px.bar(canal_stats.sort_values("taux_retention"), x="canal_marketing", y="taux_retention",
                  title="Taux de rétention par canal (part de clients avec >1 commande)")
    fig3.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig3, use_container_width=True)

    st.dataframe(
        canal_stats.style.format({"ca": "{:,.0f}", "cout_marketing": "{:,.0f}", "roi": "{:.1f}x", "taux_retention": "{:.1%}"}),
        use_container_width=True,
    )

# ---------------------------------------------------------------------------
# TAB 5 — CLIENTS
# ---------------------------------------------------------------------------
with tab_client:
    nb_clients_total = dff["id_client"].nunique()
    n_recurrents = (dff.groupby("id_client")["id_commande"].nunique() > 1).sum()
    pct_recurrents = n_recurrents / nb_clients_total if nb_clients_total else 0

    m1, m2 = st.columns(2)
    m1.metric("Clients uniques (sélection)", f"{nb_clients_total:,}".replace(",", " "))
    m2.metric("% clients récurrents", f"{pct_recurrents*100:.1f}%")

    clients_ca = dff_realise.groupby("id_client")["chiffre_affaires"].sum().sort_values(ascending=False).reset_index()
    if len(clients_ca) > 0:
        clients_ca["rang_pct"] = np.arange(1, len(clients_ca) + 1) / len(clients_ca) * 100
        clients_ca["ca_cum_pct"] = clients_ca["chiffre_affaires"].cumsum() / clients_ca["chiffre_affaires"].sum() * 100
        n_20 = max(1, int(np.ceil(0.2 * len(clients_ca))))
        part_top20 = clients_ca["ca_cum_pct"].iloc[n_20 - 1]

        col1, col2 = st.columns(2)
        fig = px.line(clients_ca, x="rang_pct", y="ca_cum_pct", title="Courbe de Pareto — concentration du CA par client")
        fig.add_vline(x=20, line_dash="dash", line_color="#C44E52")
        fig.add_hline(y=part_top20, line_dash="dash", line_color="#C44E52")
        fig.update_layout(xaxis_title="% des clients (triés par CA décroissant)", yaxis_title="% du CA cumulé")
        col1.plotly_chart(fig, use_container_width=True)
        col1.caption(f"**{part_top20:.1f}%** du CA provient des 20% de clients les plus rentables.")

        top10 = clients_ca.head(10)
        fig2 = px.bar(top10.sort_values("chiffre_affaires"), x="chiffre_affaires", y="id_client", orientation="h",
                      title="Top 10 clients par CA")
        col2.plotly_chart(fig2, use_container_width=True)

        seg = dff.groupby("id_client").agg(nb_commandes=("id_commande", "nunique"), clv=("chiffre_affaires", "sum")).reset_index()
        seuil_vip = seg["clv"].quantile(0.8)

        def segment(row):
            if row["clv"] >= seuil_vip:
                return "VIP (top 20% CLV)"
            elif row["nb_commandes"] > 1:
                return "Récurrent"
            return "Occasionnel"

        seg["segment"] = seg.apply(segment, axis=1)
        fig3 = px.scatter(seg, x="nb_commandes", y="clv", color="segment", title="Segmentation clients : commandes vs CLV",
                           color_discrete_map={"VIP (top 20% CLV)": "#C44E52", "Récurrent": "#4C72B0", "Occasionnel": "#B0B0B0"})
        st.plotly_chart(fig3, use_container_width=True)

        st.dataframe(top10.rename(columns={"chiffre_affaires": "ca_total"}).style.format({"ca_total": "{:,.2f}"}),
                     use_container_width=True)
    else:
        st.info("Aucun client dans la sélection actuelle.")

st.markdown("---")
st.caption("AfriMarket · Dashboard généré à partir de data/afrimarket_clean.csv · Projet Python — Analyse des données")
