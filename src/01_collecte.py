"""
01_collecte.py
==============================================================================
Étape 1 du pipeline : COLLECTE des avis.

On télécharge un échantillon du "Multilingual Amazon Reviews Corpus" (MARC),
en français ET en anglais, puis on le sauvegarde dans data/raw/.

Pourquoi ce dataset ?
- avis réels Amazon notés de 1 à 5 (parfait pour la mesure "note" du DW)
- équilibré : 20 % d'avis pour chaque note (pas de biais vers les 5 étoiles)
- contient la catégorie produit et des identifiants (produit, client)
  -> se mappe directement sur le schéma en étoile.

Méthode de téléchargement :
On récupère directement les fichiers .jsonl.gz du dépôt HuggingFace avec
huggingface_hub, puis on les lit avec pandas. C'est plus robuste que de passer
par un "script de chargement" (qui peut casser selon les versions).
==============================================================================
"""

from pathlib import Path
import pandas as pd
from huggingface_hub import hf_hub_download

# ---------------------------------------------------------------------------
# PARAMÈTRES (à ajuster facilement)
# ---------------------------------------------------------------------------
DEPOT = "buruzaemon/amazon_reviews_multi"   # mirror HuggingFace du dataset MARC
LANGUES = ["fr", "en"]                       # français + anglais

# Échantillon : nombre d'avis tirés PAR NOTE (1..5) et PAR LANGUE.
# -> 300 * 5 notes * 2 langues = 3000 avis. Commence petit pour tester !
AVIS_PAR_NOTE = 300

# Graine aléatoire : garantit qu'on tire toujours le même échantillon
# (reproductibilité = indispensable pour un projet académique).
GRAINE = 42

# Dossier de sortie
DOSSIER_RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
FICHIER_SORTIE = DOSSIER_RAW / "avis_bruts.csv"


def charger_langue(langue: str) -> pd.DataFrame:
    """
    Télécharge le fichier d'entraînement d'une langue depuis HuggingFace
    et le renvoie sous forme de DataFrame pandas.
    """
    print(f"  [{langue}] téléchargement du fichier train.jsonl.gz ...")
    chemin_fichier = hf_hub_download(
        repo_id=DEPOT,
        repo_type="dataset",          # important : c'est un dataset, pas un modèle
        filename=f"{langue}/train.jsonl.gz",
    )
    # Lecture du JSON Lines compressé (un objet JSON par ligne).
    df = pd.read_json(chemin_fichier, lines=True, compression="gzip")
    print(f"  [{langue}] {len(df):,} avis disponibles.")
    return df


def echantillon_equilibre(df: pd.DataFrame) -> pd.DataFrame:
    """
    Tire un échantillon ÉQUILIBRÉ : le même nombre d'avis pour chaque note.
    Cela évite que le modèle (et le dashboard) soit dominé par une seule note.
    """
    # Pour chaque groupe de note, on prend AVIS_PAR_NOTE lignes au hasard.
    # groupby(...).sample() fait exactement ça en une ligne, proprement.
    return df.groupby("stars", group_keys=False).sample(
        n=AVIS_PAR_NOTE, random_state=GRAINE
    )


def main():
    DOSSIER_RAW.mkdir(parents=True, exist_ok=True)
    print("=== COLLECTE DES AVIS (MARC : français + anglais) ===")

    morceaux = []
    for langue in LANGUES:
        df_langue = charger_langue(langue)
        df_echantillon = echantillon_equilibre(df_langue)
        morceaux.append(df_echantillon)
        print(f"  [{langue}] échantillon retenu : {len(df_echantillon)} avis.")

    # On empile les deux langues dans un seul tableau.
    avis = pd.concat(morceaux, ignore_index=True)

    # On garde uniquement les colonnes utiles pour la suite du pipeline.
    colonnes = [
        "review_id", "product_id", "reviewer_id",
        "stars", "review_title", "review_body",
        "language", "product_category",
    ]
    avis = avis[colonnes]

    # Sauvegarde en CSV (UTF-8 pour bien gérer les accents).
    avis.to_csv(FICHIER_SORTIE, index=False, encoding="utf-8")

    print("\n=== RÉSUMÉ ===")
    print(f"Total avis collectés : {len(avis)}")
    print("Répartition par langue :")
    print(avis["language"].value_counts().to_string())
    print("Répartition par note :")
    print(avis["stars"].value_counts().sort_index().to_string())
    print(f"\nFichier écrit : {FICHIER_SORTIE}")


if __name__ == "__main__":
    main()
