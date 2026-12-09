"""
05_etl.py
==============================================================================
Étape 5 du pipeline : ETL -> chargement du Data Warehouse PostgreSQL.

Entrées (data/processed/) :
  - avis_sentiment.csv       (avis enrichis : note + sentiment + mesures)
  - dim_theme.csv            (thèmes découverts par BERTopic)
  - bridge_avis_theme.csv    (liens avis <-> thème)

Sortie : les tables du schéma en étoile remplies dans PostgreSQL.

Principe de l'ETL (Extract - Transform - Load)
----------------------------------------------
1. EXTRACT  : on lit les CSV produits par les étapes précédentes.
2. TRANSFORM: on construit les dimensions (valeurs distinctes), on génère la
              dimension date, puis on remplace les identifiants "métier"
              (product_id, reviewer_id...) par les CLÉS DE SUBSTITUTION
              générées par la base.
3. LOAD     : on insère les dimensions, la table de faits, puis la table de pont.

PRÉREQUIS :
  - La base et les tables existent (exécuter sql/01_creation_dw.sql avant).
  - Un fichier .env avec les identifiants PostgreSQL (voir .env.example).
==============================================================================
"""

from pathlib import Path
import os

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------------
# CHEMINS ET PARAMÈTRES
# ---------------------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "data" / "processed"
F_AVIS = DOSSIER / "avis_sentiment.csv"
F_DIM_THEME = DOSSIER / "dim_theme.csv"
F_BRIDGE = DOSSIER / "bridge_avis_theme.csv"

GRAINE = 42
# Période de génération des dates (MARC ne fournit pas de date par avis).
DATE_DEBUT = "2015-01-01"
DATE_FIN = "2019-12-31"

# Tables des noms français (on évite la locale Windows, peu fiable).
NOMS_MOIS = {
    1: "janvier", 2: "février", 3: "mars", 4: "avril", 5: "mai", 6: "juin",
    7: "juillet", 8: "août", 9: "septembre", 10: "octobre",
    11: "novembre", 12: "décembre",
}
NOMS_JOURS = {
    0: "lundi", 1: "mardi", 2: "mercredi", 3: "jeudi",
    4: "vendredi", 5: "samedi", 6: "dimanche",
}
LANGUES = {"fr": "français", "en": "anglais"}


def creer_engine():
    """Crée la connexion SQLAlchemy à partir du fichier .env."""
    load_dotenv(RACINE / ".env")
    url = (
        f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )
    return create_engine(url)


def construire_dim_date() -> pd.DataFrame:
    """Construit un calendrier journalier complet sur la période choisie."""
    dates = pd.date_range(DATE_DEBUT, DATE_FIN, freq="D")
    return pd.DataFrame({
        "id_date": dates.strftime("%Y%m%d").astype(int),
        "date_complete": dates.date,
        "jour": dates.day,
        "mois": dates.month,
        "nom_mois": [NOMS_MOIS[m] for m in dates.month],
        "trimestre": dates.quarter,
        "annee": dates.year,
        "jour_semaine": [NOMS_JOURS[j] for j in dates.dayofweek],
    })


def vider_tables(engine):
    """Vide toutes les tables avant rechargement (relance propre de l'ETL)."""
    with engine.begin() as cnx:
        cnx.execute(text("""
            TRUNCATE bridge_avis_theme, fait_avis,
                     dim_date, dim_produit, dim_source, dim_client,
                     dim_sentiment, dim_theme
            RESTART IDENTITY CASCADE;
        """))


def main():
    print("=== ETL : chargement du Data Warehouse ===")
    engine = creer_engine()

    # --- EXTRACT ----------------------------------------------------------
    avis = pd.read_csv(F_AVIS, encoding="utf-8")
    dim_theme = pd.read_csv(F_DIM_THEME, encoding="utf-8")
    bridge = pd.read_csv(F_BRIDGE, encoding="utf-8")
    print(f"Avis lus : {len(avis)} | thèmes : {len(dim_theme)} | liens : {len(bridge)}")

    vider_tables(engine)

    # --- TRANSFORM + LOAD des DIMENSIONS ----------------------------------

    # 1) dim_date (calendrier complet)
    dim_date = construire_dim_date()
    dim_date.to_sql("dim_date", engine, if_exists="append", index=False)

    # 2) dim_produit : couples (product_id, catégorie) distincts
    dim_produit = (
        avis[["product_id", "product_category"]]
        .drop_duplicates()
        .rename(columns={"product_id": "product_id_source",
                         "product_category": "categorie_produit"})
    )
    dim_produit.to_sql("dim_produit", engine, if_exists="append", index=False)

    # 3) dim_source : plateforme + langue
    dim_source = pd.DataFrame({
        "plateforme": "Amazon",
        "code_langue": sorted(avis["language"].unique()),
    })
    dim_source["langue"] = dim_source["code_langue"].map(LANGUES)
    dim_source.to_sql("dim_source", engine, if_exists="append", index=False)

    # 4) dim_client : clients distincts
    dim_client = pd.DataFrame({
        "reviewer_id_source": avis["reviewer_id"].drop_duplicates().tolist()
    })
    dim_client.to_sql("dim_client", engine, if_exists="append", index=False)

    # 5) dim_sentiment : 3 catégories
    dim_sentiment = pd.DataFrame({"categorie": ["négatif", "neutre", "positif"]})
    dim_sentiment.to_sql("dim_sentiment", engine, if_exists="append", index=False)

    # 6) dim_theme : thèmes BERTopic (id explicite)
    dim_theme.to_sql("dim_theme", engine, if_exists="append", index=False)

    print("Dimensions chargées.")

    # --- Relecture des clés de substitution générées par la base ----------
    map_produit = pd.read_sql("SELECT id_produit, product_id_source FROM dim_produit", engine)
    map_source = pd.read_sql("SELECT id_source, code_langue FROM dim_source", engine)
    map_client = pd.read_sql("SELECT id_client, reviewer_id_source FROM dim_client", engine)
    map_sentiment = pd.read_sql("SELECT id_sentiment, categorie FROM dim_sentiment", engine)

    d_produit = dict(zip(map_produit.product_id_source, map_produit.id_produit))
    d_source = dict(zip(map_source.code_langue, map_source.id_source))
    d_client = dict(zip(map_client.reviewer_id_source, map_client.id_client))
    d_sentiment = dict(zip(map_sentiment.categorie, map_sentiment.id_sentiment))

    # --- TRANSFORM de la table de FAITS -----------------------------------
    rng = np.random.default_rng(GRAINE)
    # Date aléatoire (mais reproductible) pour chaque avis.
    ids_date = dim_date["id_date"].to_numpy()
    date_par_avis = rng.choice(ids_date, size=len(avis))

    fait = pd.DataFrame({
        "review_id_source": avis["review_id"],
        "id_date": date_par_avis,
        "id_produit": avis["product_id"].map(d_produit),
        "id_source": avis["language"].map(d_source),
        "id_client": avis["reviewer_id"].map(d_client),
        "id_sentiment": avis["categorie_sentiment"].map(d_sentiment),
        "note": avis["stars"],
        "score_sentiment": avis["score_sentiment"],
        "sentiment_etoiles": avis["sentiment_etoiles"],
        "longueur_texte": avis["longueur_texte"],
        "nombre_mots": avis["nombre_mots"],
        "texte_nettoye": avis["texte_nettoye"],
    })
    fait.to_sql("fait_avis", engine, if_exists="append", index=False)
    print(f"Table de faits chargée : {len(fait)} lignes.")

    # --- TRANSFORM + LOAD de la TABLE DE PONT -----------------------------
    # On relie review_id (source) -> id_avis (clé de substitution de la base).
    map_avis = pd.read_sql("SELECT id_avis, review_id_source FROM fait_avis", engine)
    d_avis = dict(zip(map_avis.review_id_source, map_avis.id_avis))

    bridge_charge = pd.DataFrame({
        "id_avis": bridge["review_id"].map(d_avis),
        "id_theme": bridge["id_theme"],
        "poids": bridge["poids"],
    })
    # Sécurité : on retire d'éventuels liens dont l'avis n'existe pas.
    bridge_charge = bridge_charge.dropna(subset=["id_avis"])
    bridge_charge["id_avis"] = bridge_charge["id_avis"].astype(int)
    bridge_charge.to_sql("bridge_avis_theme", engine, if_exists="append", index=False)
    print(f"Table de pont chargée : {len(bridge_charge)} liens.")

    # --- Contrôles rapides ------------------------------------------------
    print("\n=== CONTRÔLES ===")
    for table in ["dim_date", "dim_produit", "dim_source", "dim_client",
                  "dim_sentiment", "dim_theme", "fait_avis", "bridge_avis_theme"]:
        n = pd.read_sql(f"SELECT COUNT(*) AS n FROM {table}", engine)["n"][0]
        print(f"  {table:20s} : {n} lignes")
    print("\nETL terminé avec succès.")


if __name__ == "__main__":
    main()
