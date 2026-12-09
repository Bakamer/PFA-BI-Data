"""
02_nettoyage.py
==============================================================================
Étape 2 du pipeline : NETTOYAGE du texte.

Entrée : data/raw/avis_bruts.csv      (avis bruts collectés)
Sortie : data/processed/avis_nettoyes.csv

Philosophie du nettoyage
------------------------
On fait un nettoyage *léger* et on GARDE le texte naturel (majuscules,
ponctuation, accents). Raison : les étapes suivantes utilisent des modèles
BERT (sentiment) et des embeddings de phrases (BERTopic). Ces modèles ont été
entraînés sur du texte naturel ; supprimer la ponctuation ou les majuscules
DÉGRADERAIT leurs résultats.

On se contente donc de :
  - fusionner titre + corps de l'avis (plus de signal),
  - retirer le HTML, les URLs et les caractères de contrôle,
  - normaliser les espaces,
  - supprimer les avis devenus vides ou trop courts.

On en profite pour calculer deux MESURES du Data Warehouse :
  - longueur_texte : nombre de caractères
  - nombre_mots    : nombre de mots
==============================================================================
"""

from pathlib import Path
import re
import html
import pandas as pd

# ---------------------------------------------------------------------------
# CHEMINS
# ---------------------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]
FICHIER_ENTREE = RACINE / "data" / "raw" / "avis_bruts.csv"
FICHIER_SORTIE = RACINE / "data" / "processed" / "avis_nettoyes.csv"

# Longueur minimale (en caractères) pour garder un avis après nettoyage.
LONGUEUR_MIN = 3

# ---------------------------------------------------------------------------
# Expressions régulières compilées une seule fois (plus rapide)
# ---------------------------------------------------------------------------
RE_HTML = re.compile(r"<[^>]+>")             # balises HTML : <br>, <p>, ...
RE_URL = re.compile(r"http\S+|www\.\S+")     # liens internet
RE_CONTROLE = re.compile(r"[\r\n\t]+")       # retours ligne / tabulations
RE_ESPACES = re.compile(r"\s{2,}")           # espaces multiples


def nettoyer_texte(texte: str) -> str:
    """
    Applique le nettoyage léger à une chaîne de caractères.
    """
    if not isinstance(texte, str):
        return ""

    # 1) décoder les entités HTML (&amp; -> &, &quot; -> ", ...)
    texte = html.unescape(texte)
    # 2) supprimer les balises HTML
    texte = RE_HTML.sub(" ", texte)
    # 3) supprimer les URLs
    texte = RE_URL.sub(" ", texte)
    # 4) remplacer retours ligne / tabulations par une espace
    texte = RE_CONTROLE.sub(" ", texte)
    # 5) réduire les espaces multiples en une seule espace
    texte = RE_ESPACES.sub(" ", texte)
    # 6) enlever les espaces en début / fin
    return texte.strip()


def main():
    print("=== NETTOYAGE DU TEXTE ===")
    FICHIER_SORTIE.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(FICHIER_ENTREE, encoding="utf-8")
    print(f"Avis en entrée : {len(df)}")

    # Le titre et le corps peuvent être vides : on remplace les NaN par "".
    df["review_title"] = df["review_title"].fillna("")
    df["review_body"] = df["review_body"].fillna("")

    # Fusion titre + corps : le titre porte souvent l'opinion principale.
    texte_complet = df["review_title"].str.strip() + ". " + df["review_body"].str.strip()

    # Nettoyage léger appliqué à chaque avis.
    df["texte_nettoye"] = texte_complet.apply(nettoyer_texte)

    # MESURES du Data Warehouse calculées sur le texte nettoyé.
    df["longueur_texte"] = df["texte_nettoye"].str.len()
    df["nombre_mots"] = df["texte_nettoye"].str.split().apply(len)

    # On retire les avis devenus vides ou trop courts après nettoyage.
    avant = len(df)
    df = df[df["longueur_texte"] >= LONGUEUR_MIN].copy()
    print(f"Avis supprimés (vides/trop courts) : {avant - len(df)}")

    df.to_csv(FICHIER_SORTIE, index=False, encoding="utf-8")

    print("\n=== RÉSUMÉ ===")
    print(f"Avis conservés : {len(df)}")
    print(f"Longueur moyenne (caractères) : {df['longueur_texte'].mean():.0f}")
    print(f"Nombre de mots moyen          : {df['nombre_mots'].mean():.0f}")
    print(f"\nFichier écrit : {FICHIER_SORTIE}")


if __name__ == "__main__":
    main()
