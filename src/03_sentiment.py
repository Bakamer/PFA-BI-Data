"""
03_sentiment.py
==============================================================================
Étape 3 du pipeline : ANALYSE DE SENTIMENT (NLP).

Entrée : data/processed/avis_nettoyes.csv
Sortie : data/processed/avis_sentiment.csv  (mêmes colonnes + sentiment)

Modèle utilisé
--------------
nlptown/bert-base-multilingual-uncased-sentiment
  - BERT multilingue (gère le français ET l'anglais nativement)
  - prédit une note de 1 à 5 étoiles À PARTIR DU TEXTE de l'avis.

Pourquoi prédire le sentiment alors qu'on a déjà la note du client ?
Parce que ce sont DEUX signaux différents :
  - "stars"  = la note cliquée par le client
  - sentiment = ce que le TEXTE exprime réellement
Les comparer permet de détecter les incohérences (ex : 5 étoiles mais texte
négatif), ce qui enrichit l'analyse BI.

Ce qu'on calcule pour chaque avis
---------------------------------
À partir de la distribution de probabilité sur les 5 classes (étoiles) :
  - sentiment_etoiles : espérance des étoiles  (continu, entre 1 et 5)
  - score_sentiment   : polarité rééchelonnée entre -1 (négatif) et +1 (positif)
  - categorie_sentiment : 'négatif' / 'neutre' / 'positif'  (pour dim_sentiment)

NOTE : sur CPU, le calcul prend quelques minutes pour quelques milliers d'avis.
Mettre LIMITE à un petit nombre pour un test rapide avant de tout lancer.
==============================================================================
"""

from pathlib import Path
import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from tqdm import tqdm

# ---------------------------------------------------------------------------
# PARAMÈTRES
# ---------------------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]
FICHIER_ENTREE = RACINE / "data" / "processed" / "avis_nettoyes.csv"
FICHIER_SORTIE = RACINE / "data" / "processed" / "avis_sentiment.csv"

MODELE = "nlptown/bert-base-multilingual-uncased-sentiment"
TAILLE_LOT = 32          # nombre d'avis traités d'un coup (batch)
LONGUEUR_MAX = 256       # tokens max par avis (les avis sont courts)
LIMITE = None            # mettre p.ex. 50 pour tester, None pour tout traiter


def categoriser(etoiles: float) -> str:
    """Transforme une note prédite (1-5) en catégorie de sentiment."""
    if etoiles <= 2.5:
        return "négatif"
    elif etoiles < 3.5:
        return "neutre"
    else:
        return "positif"


def main():
    print("=== ANALYSE DE SENTIMENT ===")
    df = pd.read_csv(FICHIER_ENTREE, encoding="utf-8")
    if LIMITE:
        df = df.head(LIMITE).copy()
    print(f"Avis à traiter : {len(df)}")

    # --- Chargement du modèle et du tokenizer (téléchargés au 1er lancement) ---
    print(f"Chargement du modèle : {MODELE}")
    tokenizer = AutoTokenizer.from_pretrained(MODELE)
    modele = AutoModelForSequenceClassification.from_pretrained(MODELE)
    modele.eval()  # mode évaluation (pas d'entraînement)

    # Vecteur des étoiles [1,2,3,4,5] pour calculer l'espérance.
    etoiles_possibles = torch.arange(1, 6, dtype=torch.float)

    textes = df["texte_nettoye"].astype(str).tolist()
    esperances = []  # espérance des étoiles pour chaque avis

    # --- Traitement par lots (plus rapide que un par un) ---
    for debut in tqdm(range(0, len(textes), TAILLE_LOT), desc="Sentiment"):
        lot = textes[debut:debut + TAILLE_LOT]

        # Tokenisation du lot (padding pour aligner les longueurs).
        encodage = tokenizer(
            lot,
            padding=True,
            truncation=True,
            max_length=LONGUEUR_MAX,
            return_tensors="pt",
        )

        # Inférence sans calcul de gradient (plus rapide, moins de mémoire).
        with torch.no_grad():
            logits = modele(**encodage).logits           # [taille_lot, 5]
            probas = torch.softmax(logits, dim=1)         # distribution sur 1..5

        # Espérance = somme(probabilité_i * étoile_i)  -> valeur continue dans [1,5]
        esperance_lot = (probas * etoiles_possibles).sum(dim=1)
        esperances.extend(esperance_lot.tolist())

    # --- Construction des colonnes de sortie ---
    df["sentiment_etoiles"] = [round(e, 3) for e in esperances]
    # Polarité dans [-1, 1] : (étoiles - 3) / 2  -> 1 étoile = -1, 5 étoiles = +1
    df["score_sentiment"] = [round((e - 3) / 2, 3) for e in esperances]
    df["categorie_sentiment"] = df["sentiment_etoiles"].apply(categoriser)

    df.to_csv(FICHIER_SORTIE, index=False, encoding="utf-8")

    print("\n=== RÉSUMÉ ===")
    print("Répartition des catégories de sentiment :")
    print(df["categorie_sentiment"].value_counts().to_string())
    print(f"\nScore de sentiment moyen : {df['score_sentiment'].mean():.3f}")
    # Cohérence note client vs sentiment du texte (corrélation = bon signe)
    correlation = df["stars"].corr(df["sentiment_etoiles"])
    print(f"Corrélation note client / sentiment texte : {correlation:.3f}")
    print(f"\nFichier écrit : {FICHIER_SORTIE}")


if __name__ == "__main__":
    main()
