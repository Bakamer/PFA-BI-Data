"""
04_themes.py
==============================================================================
Étape 4 du pipeline : EXTRACTION DES THÈMES (topic modeling, NLP).

Entrée : data/processed/avis_sentiment.csv
Sorties :
  - data/processed/dim_theme.csv          (table de dimension des thèmes)
  - data/processed/bridge_avis_theme.csv  (table de pont avis <-> thème)

Pourquoi BERTopic ?
-------------------
BERTopic regroupe les avis qui parlent de la même chose en s'appuyant sur des
EMBEDDINGS de phrases (vecteurs de sens), pas sur de simples mots-clés. On
utilise un modèle d'embeddings MULTILINGUE pour traiter le français et l'anglais
dans un seul et même modèle.

Relation plusieurs-à-plusieurs (le point important pour le DW)
-------------------------------------------------------------
Par défaut BERTopic donne UN thème dominant par avis. Mais un avis peut parler
de plusieurs sujets ("la batterie est nulle MAIS la livraison était rapide").
On utilise donc `approximate_distributions()` qui donne la probabilité de CHAQUE
thème pour chaque avis. On garde tous les thèmes dont la probabilité dépasse un
SEUIL -> un avis peut être relié à plusieurs thèmes -> c'est ce qui justifie la
table de pont `bridge_avis_theme`.

ATTENTION : le calcul prend quelques minutes sur CPU (embeddings de 3000 avis).
==============================================================================
"""

from pathlib import Path
import pandas as pd

import nltk
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.cluster import KMeans
from umap import UMAP
from bertopic import BERTopic

# ---------------------------------------------------------------------------
# PARAMÈTRES
# ---------------------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]
FICHIER_ENTREE = RACINE / "data" / "processed" / "avis_sentiment.csv"
FICHIER_DIM_THEME = RACINE / "data" / "processed" / "dim_theme.csv"
FICHIER_BRIDGE = RACINE / "data" / "processed" / "bridge_avis_theme.csv"

# Nombre de thèmes à extraire (clustering KMeans).
# Pourquoi KMeans plutôt que l'algo par défaut (HDBSCAN) ?
# Sur des avis COURTS et multilingues, HDBSCAN classe la plupart des avis comme
# "bruit" et ne renvoie que 2-3 gros thèmes génériques séparés par langue.
# KMeans force un nombre fixe de thèmes équilibrés et interprétables : c'est
# plus adapté ici, et le résultat est stable et facile à présenter.
NB_THEMES = 15

# Seuil d'appartenance : un avis est relié à un thème si sa probabilité
# d'appartenance dépasse ce seuil (permet plusieurs thèmes par avis).
SEUIL_APPARTENANCE = 0.05

GRAINE = 42  # reproductibilité (UMAP est stochastique sinon)


def construire_stopwords() -> list:
    """
    Liste de mots vides FR + EN, pour que les mots-clés des thèmes soient
    lisibles (sinon ils seraient pollués par 'le', 'the', 'de', 'and'...).
    Ces stopwords ne servent QU'À nommer les thèmes : les embeddings, eux,
    sont calculés sur le texte complet.
    """
    nltk.download("stopwords", quiet=True)
    from nltk.corpus import stopwords
    return stopwords.words("french") + stopwords.words("english")


def label_theme(mots: list) -> str:
    """Construit un nom lisible de thème à partir de ses 4 mots-clés."""
    return ", ".join(mot for mot, _ in mots[:4])


def main():
    print("=== EXTRACTION DES THÈMES (BERTopic) ===")
    df = pd.read_csv(FICHIER_ENTREE, encoding="utf-8")
    documents = df["texte_nettoye"].astype(str).tolist()
    print(f"Avis à analyser : {len(documents)}")

    # --- Configuration du modèle ------------------------------------------
    # UMAP avec graine fixe -> résultats reproductibles d'un run à l'autre.
    umap_model = UMAP(
        n_neighbors=15, n_components=5, min_dist=0.0,
        metric="cosine", random_state=GRAINE,
    )
    # CountVectorizer : retire les mots vides et garde mots + bigrammes
    # (ex: "service client") pour des noms de thèmes plus parlants.
    vectorizer = CountVectorizer(
        stop_words=construire_stopwords(),
        ngram_range=(1, 2),
        min_df=3,
    )
    # Clustering KMeans : nombre de thèmes fixé, équilibré, reproductible.
    cluster_model = KMeans(n_clusters=NB_THEMES, random_state=GRAINE, n_init=10)

    topic_model = BERTopic(
        language="multilingual",            # embeddings FR + EN
        umap_model=umap_model,
        hdbscan_model=cluster_model,        # on remplace HDBSCAN par KMeans
        vectorizer_model=vectorizer,
        calculate_probabilities=False,      # on calculera les distributions après
        verbose=True,
    )

    # --- Entraînement : regroupe les avis par thème -----------------------
    print("Calcul des embeddings et regroupement (quelques minutes)...")
    topics, _ = topic_model.fit_transform(documents)

    # --- Construction de la dimension des thèmes --------------------------
    # info contient un thème par ligne ; le thème -1 = avis "hors thème".
    info = topic_model.get_topic_info()
    info = info[info["Topic"] != -1]  # on retire le bruit

    lignes_dim = []
    for topic_id in info["Topic"]:
        mots = topic_model.get_topic(topic_id)          # [(mot, score), ...]
        lignes_dim.append({
            "id_theme": int(topic_id),
            "label_theme": label_theme(mots),
            "mots_cles": " | ".join(mot for mot, _ in mots[:8]),
        })
    dim_theme = pd.DataFrame(lignes_dim)
    dim_theme.to_csv(FICHIER_DIM_THEME, index=False, encoding="utf-8")
    print(f"\nThèmes trouvés : {len(dim_theme)}")

    # --- Table de pont : plusieurs thèmes possibles par avis --------------
    # approximate_distributions -> matrice [n_avis, n_themes] de probabilités.
    print("Calcul des distributions de thèmes par avis...")
    distributions, _ = topic_model.approximate_distribution(documents)

    ids_themes = sorted(dim_theme["id_theme"].tolist())
    lignes_bridge = []
    for i, review_id in enumerate(df["review_id"]):
        proba_avis = distributions[i]
        # On garde tous les thèmes dont la probabilité dépasse le seuil.
        themes_retenus = [
            (tid, float(proba_avis[j]))
            for j, tid in enumerate(ids_themes)
            if proba_avis[j] >= SEUIL_APPARTENANCE
        ]
        # Sécurité : si aucun thème ne passe le seuil, on prend le plus probable.
        if not themes_retenus and len(ids_themes):
            j = int(proba_avis.argmax())
            themes_retenus = [(ids_themes[j], float(proba_avis[j]))]

        for tid, poids in themes_retenus:
            lignes_bridge.append({
                "review_id": review_id,
                "id_theme": tid,
                "poids": round(poids, 3),
            })

    bridge = pd.DataFrame(lignes_bridge)
    bridge.to_csv(FICHIER_BRIDGE, index=False, encoding="utf-8")

    # --- Résumé -----------------------------------------------------------
    print("\n=== RÉSUMÉ ===")
    print(f"Thèmes (dim_theme)            : {len(dim_theme)}")
    print(f"Liens avis-thème (bridge)     : {len(bridge)}")
    themes_par_avis = bridge.groupby("review_id").size()
    print(f"Thèmes par avis (moyenne)     : {themes_par_avis.mean():.2f}")
    print(f"Thèmes par avis (max)         : {themes_par_avis.max()}")
    print("\nAperçu des thèmes :")
    print(dim_theme[["id_theme", "label_theme"]].head(12).to_string(index=False))
    print(f"\nFichiers écrits :\n  {FICHIER_DIM_THEME}\n  {FICHIER_BRIDGE}")


if __name__ == "__main__":
    main()
