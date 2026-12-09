"""
generer_figures.py
==============================================================================
Génère toutes les figures du rapport PFA à partir des VRAIES données du projet
(data/processed/) + deux schémas dessinés (pipeline, schéma en étoile).
Sortie : reports/figures/*.png
==============================================================================
"""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

RACINE = Path(__file__).resolve().parents[1]
PROC = RACINE / "data" / "processed"
FIG = RACINE / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# --- Charte couleurs (bleu iSMAGi + teal) ----------------------------------
NAVY = "#1F4E79"
BLUE = "#2E75B6"
TEAL = "#3AAEA2"
GRIS = "#595959"
ROUGE = "#C0392B"
AMBRE = "#C9971B"
VERT = "#3AAEA2"

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 11,
    "axes.edgecolor": GRIS,
    "axes.labelcolor": "#202020",
    "text.color": "#202020",
    "figure.dpi": 150,
})

# --- Données ----------------------------------------------------------------
avis = pd.read_csv(PROC / "avis_sentiment.csv", encoding="utf-8")
dim_theme = pd.read_csv(PROC / "dim_theme.csv", encoding="utf-8")
bridge = pd.read_csv(PROC / "bridge_avis_theme.csv", encoding="utf-8")


def sauver(nom):
    plt.tight_layout()
    plt.savefig(FIG / nom, bbox_inches="tight", facecolor="white")
    plt.close()
    print("  ->", nom)


# ===========================================================================
# 1. Répartition par langue (camembert)
# ===========================================================================
plt.figure(figsize=(5, 4))
vc = avis["language"].map({"fr": "Français", "en": "Anglais"}).value_counts()
plt.pie(vc, labels=vc.index, autopct="%1.0f%%", colors=[NAVY, TEAL],
        textprops={"color": "white", "fontweight": "bold"}, startangle=90)
plt.title("Répartition des avis par langue", fontweight="bold", color=NAVY)
sauver("fig_langue.png")

# ===========================================================================
# 2. Répartition équilibrée par note
# ===========================================================================
plt.figure(figsize=(6, 3.6))
vc = avis["stars"].value_counts().sort_index()
plt.bar(vc.index, vc.values, color=BLUE, edgecolor=NAVY)
plt.xlabel("Note attribuée (étoiles)")
plt.ylabel("Nombre d'avis")
plt.title("Échantillon équilibré par note", fontweight="bold", color=NAVY)
plt.xticks([1, 2, 3, 4, 5])
sauver("fig_notes.png")

# ===========================================================================
# 3. Catégories de sentiment
# ===========================================================================
plt.figure(figsize=(6, 3.6))
ordre = ["négatif", "neutre", "positif"]
vc = avis["categorie_sentiment"].value_counts().reindex(ordre)
plt.bar(ordre, vc.values, color=[ROUGE, AMBRE, VERT], edgecolor=GRIS)
for i, v in enumerate(vc.values):
    plt.text(i, v + 10, str(int(v)), ha="center", fontweight="bold")
plt.ylabel("Nombre d'avis")
plt.title("Répartition des avis par catégorie de sentiment",
          fontweight="bold", color=NAVY)
sauver("fig_sentiment_cat.png")

# ===========================================================================
# 4. Note réelle vs sentiment prédit (validation du modèle)
# ===========================================================================
plt.figure(figsize=(6, 3.8))
moy = avis.groupby("stars")["sentiment_etoiles"].mean()
plt.plot(moy.index, moy.values, "o-", color=NAVY, linewidth=2, markersize=8,
         label="Sentiment prédit (moyenne)")
plt.plot([1, 5], [1, 5], "--", color=TEAL, label="Concordance parfaite")
plt.xlabel("Note réelle du client (étoiles)")
plt.ylabel("Sentiment prédit par le texte")
corr = avis["stars"].corr(avis["sentiment_etoiles"])
plt.title(f"Validation : note réelle vs sentiment prédit (r = {corr:.2f})",
          fontweight="bold", color=NAVY)
plt.legend()
plt.grid(alpha=0.3)
sauver("fig_note_vs_sentiment.png")

# ===========================================================================
# 5. Note moyenne par catégorie de produit (top 12)
# ===========================================================================
plt.figure(figsize=(6.5, 5))
g = (avis.groupby("product_category")["stars"].agg(["mean", "count"])
     .query("count >= 40").sort_values("mean").tail(12))
plt.barh(g.index, g["mean"], color=BLUE, edgecolor=NAVY)
plt.xlabel("Note moyenne")
plt.title("Note moyenne par catégorie de produit (top 12)",
          fontweight="bold", color=NAVY)
plt.xlim(0, 5)
sauver("fig_satisfaction_categorie.png")

# ===========================================================================
# 6. Sentiment moyen par thème (l'insight clé) + taille
# ===========================================================================
b = bridge.merge(avis[["review_id", "score_sentiment"]], on="review_id")
agg = (b.groupby("id_theme")["score_sentiment"].mean()
       .to_frame("sent").join(dim_theme.set_index("id_theme")["label_theme"]))
agg["taille"] = bridge["id_theme"].value_counts()
agg = agg.sort_values("sent")
# raccourcir les labels
agg["lab"] = agg["label_theme"].str.slice(0, 34)
plt.figure(figsize=(7, 6))
couleurs = [ROUGE if s < -0.05 else (AMBRE if s < 0.05 else VERT) for s in agg["sent"]]
plt.barh(agg["lab"], agg["sent"], color=couleurs, edgecolor=GRIS)
plt.axvline(0, color=GRIS, linewidth=0.8)
plt.xlabel("Sentiment moyen (-1 = négatif, +1 = positif)")
plt.title("Sentiment moyen par thème", fontweight="bold", color=NAVY)
sauver("fig_sentiment_theme.png")

# ===========================================================================
# 7. Nombre d'avis par thème
# ===========================================================================
plt.figure(figsize=(7, 6))
t = agg.sort_values("taille")
plt.barh(t["lab"], t["taille"], color=NAVY, edgecolor=GRIS)
plt.xlabel("Nombre d'avis rattachés")
plt.title("Volume d'avis par thème", fontweight="bold", color=NAVY)
sauver("fig_taille_theme.png")

# ===========================================================================
# 8. Distribution du nombre de thèmes par avis (justifie la table de pont)
# ===========================================================================
plt.figure(figsize=(6, 3.6))
nb = bridge.groupby("review_id").size().value_counts().sort_index()
plt.bar(nb.index, nb.values, color=TEAL, edgecolor=NAVY)
plt.xlabel("Nombre de thèmes traités par un avis")
plt.ylabel("Nombre d'avis")
plt.title("Un avis traite souvent plusieurs thèmes",
          fontweight="bold", color=NAVY)
sauver("fig_themes_par_avis.png")

# ===========================================================================
# 8b. Analyse exploratoire : longueur des avis + note moyenne par langue
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 3.8))
# Histogramme du nombre de mots
ax1.hist(avis["nombre_mots"], bins=30, color=BLUE, edgecolor=NAVY)
ax1.set_xlabel("Nombre de mots par avis")
ax1.set_ylabel("Nombre d'avis")
ax1.set_title("Distribution de la longueur des avis", fontweight="bold",
              color=NAVY, fontsize=11)
# Note moyenne par langue
gl = avis.groupby("language")["stars"].mean()
gl.index = gl.index.map({"fr": "Français", "en": "Anglais"})
ax2.bar(gl.index, gl.values, color=[NAVY, TEAL], edgecolor=GRIS)
for i, v in enumerate(gl.values):
    ax2.text(i, v + 0.03, f"{v:.2f}", ha="center", fontweight="bold")
ax2.set_ylim(0, 5)
ax2.set_ylabel("Note moyenne")
ax2.set_title("Note moyenne par langue", fontweight="bold", color=NAVY,
              fontsize=11)
sauver("fig_exploration.png")

# ===========================================================================
# 9. Schéma du pipeline (dessin)
# ===========================================================================
fig, ax = plt.subplots(figsize=(9, 2.6))
ax.axis("off")
etapes = ["Collecte\n(avis FR+EN)", "Nettoyage\n(texte + mesures)",
          "NLP\n(sentiment + thèmes)", "Data Warehouse\n(schéma étoile)",
          "Power BI\n(dashboard)"]
couleurs_e = [NAVY, BLUE, TEAL, BLUE, NAVY]
x = 0.02
larg = 0.176
for i, (txt, col) in enumerate(zip(etapes, couleurs_e)):
    box = FancyBboxPatch((x, 0.3), larg, 0.4, boxstyle="round,pad=0.01",
                         facecolor=col, edgecolor="none")
    ax.add_patch(box)
    ax.text(x + larg / 2, 0.5, txt, ha="center", va="center",
            color="white", fontweight="bold", fontsize=9)
    if i < len(etapes) - 1:
        ax.add_patch(FancyArrowPatch((x + larg, 0.5), (x + larg + 0.014, 0.5),
                     arrowstyle="-|>", mutation_scale=18, color=GRIS))
    x += larg + 0.028
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_title("Chaîne de traitement : du texte brut à la décision",
             fontweight="bold", color=NAVY, fontsize=12)
sauver("fig_pipeline.png")

# ===========================================================================
# 10. Schéma en étoile (dessin)
# ===========================================================================
fig, ax = plt.subplots(figsize=(8, 6.5))
ax.axis("off")
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)


def boite(cx, cy, w, h, titre, lignes, coul):
    box = FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                         boxstyle="round,pad=0.05", facecolor="white",
                         edgecolor=coul, linewidth=2)
    ax.add_patch(box)
    ax.text(cx, cy + h / 2 - 0.28, titre, ha="center", va="center",
            fontweight="bold", color=coul, fontsize=9.5)
    ax.text(cx, cy - 0.15, "\n".join(lignes), ha="center", va="center",
            fontsize=7.3, color="#333333")


# Faits au centre
boite(5, 5, 3.0, 2.1, "fait_avis",
      ["note, score_sentiment", "sentiment_etoiles", "longueur_texte, nb_mots",
       "+ 5 clés étrangères"], NAVY)
# Dimensions autour
dims = [
    (5, 8.6, "dim_date", ["annee, mois", "trimestre, jour"]),
    (1.7, 7, "dim_produit", ["categorie_produit"]),
    (1.5, 3.2, "dim_client", ["reviewer_id"]),
    (5, 1.4, "dim_sentiment", ["catégorie"]),
    (8.4, 3.2, "dim_source", ["langue (FR/EN)"]),
    (8.5, 7, "dim_theme", ["label_theme", "mots_cles"]),
]
for cx, cy, t, l in dims:
    boite(cx, cy, 2.2, 1.2, t, l, TEAL)
    ax.add_patch(FancyArrowPatch((cx, cy), (5, 5), arrowstyle="-",
                 color=GRIS, linewidth=1, alpha=0.6))
# table de pont entre fait et theme
boite(8.5, 5, 2.0, 1.0, "bridge_avis_theme", ["id_avis, id_theme", "poids"], AMBRE)
ax.add_patch(FancyArrowPatch((6.5, 5), (7.5, 5), arrowstyle="-", color=AMBRE, linewidth=1.5))
ax.add_patch(FancyArrowPatch((8.5, 5.5), (8.5, 6.4), arrowstyle="-", color=AMBRE, linewidth=1.5))
ax.set_title("Modèle en étoile du Data Warehouse", fontweight="bold",
             color=NAVY, fontsize=13)
sauver("fig_etoile.png")

print("\nToutes les figures sont générées dans", FIG)
