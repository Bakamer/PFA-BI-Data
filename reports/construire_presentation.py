"""
construire_presentation.py
==============================================================================
Présentation de soutenance PFA (.pptx) — design unifié et épuré.
Suit la trame officielle du "Guide de présentation orale" (9 slides / 10 min),
adaptée à NOTRE projet (NLP + Data Warehouse + Power BI).

Système de design :
  - palette iSMAGi (navy + teal + neutres)
  - en-tête « kicker + titre + filet teal » identique sur chaque slide
  - pied de page discret (titre court + numéro)
  - tuiles de statistiques pour les chiffres clés, encadrés pour les messages
Le SCRIPT À DIRE est placé dans les NOTES de chaque slide.
Sortie : reports/Presentation_PFA.pptx
==============================================================================
"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

RACINE = Path(__file__).resolve().parents[1]
FIG = RACINE / "reports" / "figures"
SORTIE = RACINE / "reports" / "Presentation_PFA.pptx"

# --- Palette ---------------------------------------------------------------
NAVY = RGBColor(0x1B, 0x3A, 0x5F)     # bleu principal
NAVY2 = RGBColor(0x24, 0x4C, 0x77)    # bleu un peu plus clair
TEAL = RGBColor(0x2E, 0x9E, 0x93)     # accent
INK = RGBColor(0x1E, 0x2A, 0x38)      # texte principal
SLATE = RGBColor(0x5A, 0x6B, 0x7B)    # texte secondaire
CLOUD = RGBColor(0xEE, 0xF3, 0xF6)    # panneau clair
BORDER = RGBColor(0xD3, 0xDD, 0xE4)   # filets / cadres
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Calibri"
TITRE_COURT = "Analyse d'avis clients — NLP & BI"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
LW, LH = prs.slide_width, prs.slide_height


# --- Primitives ------------------------------------------------------------
def rect(slide, x, y, w, h, couleur, ligne=None, ligne_w=1.0, rounded=False,
         radius=0.06):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    if couleur is None:
        shp.fill.background()
    else:
        shp.fill.solid(); shp.fill.fore_color.rgb = couleur
    if ligne is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = ligne; shp.line.width = Pt(ligne_w)
    if rounded:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    shp.shadow.inherit = False
    return shp


def texte(slide, x, y, w, h, lignes, anchor=None):
    """lignes = liste de dicts {t, size, bold, color, italic, align, sa, sb}."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    if anchor:
        tf.vertical_anchor = anchor
    for i, l in enumerate(lignes):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = l.get("align", PP_ALIGN.LEFT)
        if "sa" in l: p.space_after = Pt(l["sa"])
        if "sb" in l: p.space_before = Pt(l["sb"])
        r = p.add_run(); r.text = l["t"]
        r.font.name = FONT
        r.font.size = Pt(l.get("size", 18))
        r.font.bold = l.get("bold", False)
        r.font.italic = l.get("italic", False)
        r.font.color.rgb = l.get("color", INK)
    return tb


def entete(slide, kicker, titre):
    """En-tête standard : kicker teal + titre navy + filet teal."""
    texte(slide, 0.75, 0.42, 11.8, 0.4, [
        {"t": kicker.upper(), "size": 13, "bold": True, "color": TEAL}])
    texte(slide, 0.72, 0.72, 11.9, 0.9, [
        {"t": titre, "size": 27, "bold": True, "color": NAVY}])
    rect(slide, 0.78, 1.52, 0.9, 0.055, TEAL)          # accent court
    rect(slide, 0.78, 1.55, 11.8, 0.012, BORDER)       # hairline


def pied(slide, num):
    rect(slide, 0.75, 6.98, 11.8, 0.012, BORDER)
    texte(slide, 0.75, 7.02, 8, 0.35, [
        {"t": TITRE_COURT, "size": 9, "color": SLATE}])
    texte(slide, 11.6, 7.0, 0.95, 0.35, [
        {"t": str(num), "size": 11, "bold": True, "color": NAVY,
         "align": PP_ALIGN.RIGHT}])
    rect(slide, 0, 0, 0.14, 7.5, TEAL)                 # barre latérale marque


def puces(slide, x, y, w, h, items, size=18, gap=9):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    first = True
    for it in items:
        txt, niv = (it if isinstance(it, tuple) else (it, 0))
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap if niv == 0 else max(3, gap - 4))
        marq = p.add_run()
        marq.text = ("▪  " if niv == 0 else "        –  ")
        marq.font.name = FONT
        marq.font.size = Pt(size if niv == 0 else size - 2)
        marq.font.bold = True
        marq.font.color.rgb = TEAL if niv == 0 else SLATE
        r = p.add_run(); r.text = txt
        r.font.name = FONT
        r.font.size = Pt(size if niv == 0 else size - 2)
        r.font.color.rgb = INK if niv == 0 else SLATE
    return tb


def tuile(slide, x, y, w, h, chiffre, label, fill=NAVY):
    box = rect(slide, x, y, w, h, fill, rounded=True, radius=0.09)
    tf = box.text_frame; tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_top = Pt(4); tf.margin_bottom = Pt(4)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = chiffre
    r.font.name = FONT; r.font.size = Pt(30); r.font.bold = True
    r.font.color.rgb = WHITE
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run(); r2.text = label
    r2.font.name = FONT; r2.font.size = Pt(12); r2.font.color.rgb = RGBColor(0xCC, 0xE6, 0xE2)
    return box


def encadre(slide, x, y, w, h, titre, corps, fill=CLOUD, tcol=NAVY, ccol=INK):
    box = rect(slide, x, y, w, h, fill, rounded=True, radius=0.06)
    tf = box.text_frame; tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Pt(14); tf.margin_right = Pt(14)
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = titre
    r.font.name = FONT; r.font.size = Pt(15); r.font.bold = True; r.font.color.rgb = tcol
    if corps:
        p2 = tf.add_paragraph(); p2.space_before = Pt(6)
        r2 = p2.add_run(); r2.text = corps
        r2.font.name = FONT; r2.font.size = Pt(14); r2.font.color.rgb = ccol
    return box


def img_cadre(slide, nom, x, y, w=None, h=None):
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    pic = slide.shapes.add_picture(str(FIG / nom), Inches(x), Inches(y), **kw)
    pic.line.color.rgb = BORDER
    pic.line.width = Pt(1)
    return pic


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t.strip()


# ===========================================================================
# SLIDE 1 — Page de garde
# ===========================================================================
s = prs.slides.add_slide(BLANK)
SW = 13.333                                         # largeur slide en pouces
rect(s, 0, 0, SW, 0.22, TEAL)                       # filet haut
rect(s, 0, 0.22, SW, 0.02, NAVY)
texte(s, 0.9, 0.55, 11.5, 0.5, [
    {"t": "iSMAGi — Institut Supérieur de Management, d'Administration et de Génie Informatique",
     "size": 15, "bold": True, "color": NAVY}])
texte(s, 0.9, 0.95, 11.5, 0.35, [
    {"t": "Pôle Engineering School", "size": 12, "color": SLATE}])

texte(s, 1.0, 2.35, 11.3, 0.5, [
    {"t": "PROJET DE FIN D'ANNÉE", "size": 16, "bold": True, "color": TEAL,
     "align": PP_ALIGN.CENTER}])
texte(s, 1.0, 2.8, 11.3, 1.8, [
    {"t": "Conception et mise en œuvre d'une plateforme d'analyse d'avis "
          "clients combinant NLP, Data Warehouse et Business Intelligence",
     "size": 32, "bold": True, "color": NAVY, "align": PP_ALIGN.CENTER}])
rect(s, 6.17, 4.7, 1.0, 0.06, TEAL)                 # accent central

# bandeau bas
rect(s, 0, 5.75, SW, 1.75, NAVY)
texte(s, 1.0, 6.02, 11.3, 1.3, [
    {"t": "Réalisé par : [Nom et Prénom de l'étudiant(e)]", "size": 16,
     "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "sa": 4},
    {"t": "Encadré par : [Nom de l'encadrant(e)]", "size": 15,
     "color": WHITE, "align": PP_ALIGN.CENTER, "sa": 4},
    {"t": "Cycle Ingénieur — Data Analyst / Business Intelligence   •   "
          "Année universitaire 2025 – 2026",
     "size": 13, "color": RGBColor(0xCC, 0xE6, 0xE2), "align": PP_ALIGN.CENTER}])
notes(s, """
[30 s] Bonjour Mesdames et Messieurs les membres du jury. Je suis [Prénom NOM].
J'ai le plaisir de vous présenter mon Projet de Fin d'Année intitulé
« Conception et mise en œuvre d'une plateforme d'analyse d'avis clients
combinant NLP, Data Warehouse et Business Intelligence », réalisé en cycle
ingénieur Data Analyst / BI, sous l'encadrement de [Nom de l'encadrant].
""")

# ===========================================================================
# SLIDE 2 — Contexte & problématique
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "01 · Introduction", "Contexte et problématique")
pied(s, 2)
puces(s, 0.75, 1.85, 7.4, 4.8, [
    "Domaine : les avis clients en ligne (e-commerce)",
    "Chaque achat génère un avis en texte libre, souvent noté",
    ("Enjeu : volume massif et e-réputation de l'entreprise", 1),
    "Trois difficultés majeures :",
    ("Texte non structuré, ambigu, bruité", 1),
    ("Deux langues : français et anglais", 1),
    ("Analyse manuelle impossible à grande échelle", 1),
], size=18)
encadre(s, 8.55, 2.1, 4.25, 3.9,
        "Problématique",
        "Comment transformer des milliers d'avis en texte libre (FR + EN) "
        "en indicateurs fiables pour piloter la satisfaction client ?",
        fill=NAVY, tcol=TEAL, ccol=WHITE)
notes(s, """
[1 min] Mon projet s'inscrit dans le domaine des avis clients en ligne.
Aujourd'hui, chaque achat peut donner lieu à un avis rédigé en texte libre.
Ces avis sont un actif stratégique : ils pèsent sur la e-réputation et sur les
ventes. Mais ils posent trois difficultés : le texte est non structuré et
ambigu, il est rédigé en plusieurs langues, et le volume rend toute analyse
manuelle impossible. D'où ma problématique : comment transformer des milliers
d'avis en texte libre, en français et en anglais, en indicateurs fiables pour
piloter la satisfaction ? Autrement dit : comment passer de la donnée brute à
la décision ?
""")

# ===========================================================================
# SLIDE 3 — Objectifs & méthodologie
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "01 · Introduction", "Objectifs et méthodologie")
pied(s, 3)
encadre(s, 0.75, 1.85, 11.85, 0.75,
        "Objectif général",
        "Construire une chaîne complète transformant les avis clients en "
        "indicateurs décisionnels — le NLP faisant le pont entre le texte et "
        "l'entrepôt.", fill=CLOUD)
puces(s, 0.75, 2.85, 11.9, 1.5, [
    "Collecter des avis bilingues associés à une note",
    "Nettoyer le texte, analyser le sentiment, extraire les thèmes",
    "Modéliser un entrepôt en étoile et l'alimenter (ETL) puis restituer sous Power BI",
], size=17, gap=6)
img_cadre(s, "fig_pipeline.png", 2.27, 4.35, w=8.8)
notes(s, """
[45 s] Pour répondre à cette problématique, l'objectif général est de construire
une chaîne complète qui transforme les avis en indicateurs décisionnels. Elle se
décline en objectifs spécifiques : collecter, nettoyer, analyser le sentiment,
extraire les thèmes, modéliser un entrepôt de données, et restituer dans un
tableau de bord. La méthodologie suit ce fil : collecte, nettoyage, NLP, Data
Warehouse, Power BI. Le point clé, c'est que le NLP fait le pont entre le texte
brut et l'entrepôt.
""")

# ===========================================================================
# SLIDE 4 — Jeu de données
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "02 · Cœur du projet", "Le jeu de données")
pied(s, 4)
puces(s, 0.75, 1.9, 7.0, 4.6, [
    "Source : Multilingual Amazon Reviews Corpus (Amazon Science)",
    "Avis réels Amazon, collectés entre 2015 et 2019",
    "Variables : texte, note (1–5), catégorie produit, langue, identifiants",
    "Mesures analysées : la note et le sentiment",
    "Qualité :",
    ("Échantillon équilibré (600 avis par note) → sans biais", 1),
    ("Pas de date par avis → dimension temps simulée", 1),
], size=17)
tuile(s, 8.0, 1.95, 1.5, 1.15, "3000", "avis")
tuile(s, 9.65, 1.95, 1.5, 1.15, "2", "langues", fill=TEAL)
tuile(s, 11.3, 1.95, 1.5, 1.15, "31", "catégories")
img_cadre(s, "fig_notes.png", 8.35, 3.5, w=4.2)
notes(s, """
[45 s] La base repose sur le Multilingual Amazon Reviews Corpus, publié par
Amazon Science : ce sont de vrais avis clients. J'en ai retenu un échantillon de
3 000 avis, moitié français, moitié anglais. Chaque avis fournit le texte, une
note de 1 à 5, la catégorie de produit et des identifiants. J'ai volontairement
équilibré l'échantillon — 600 avis par note — pour éviter tout biais. Seule
limite : le corpus ne contient pas de date, j'ai donc généré une dimension
temporelle, ce que je documente honnêtement.
""")

# ===========================================================================
# SLIDE 5 — Conception de la solution
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "02 · Cœur du projet", "Conception de la solution")
pied(s, 5)
img_cadre(s, "fig_etoile.png", 0.9, 1.9, w=5.85)
puces(s, 7.55, 1.95, 5.3, 2.6, [
    "Pipeline Python + entrepôt PostgreSQL en étoile",
    "NLP : BERT multilingue (sentiment) + BERTopic (thèmes)",
    "Restitution : Power BI connecté au Data Warehouse",
], size=16)
encadre(s, 7.55, 4.5, 5.3, 2.15,
        "Choix techniques justifiés",
        "• Modèles multilingues → un seul modèle pour FR + EN\n"
        "• Schéma en étoile → requêtes analytiques rapides\n"
        "• PostgreSQL + Power BI → standards du décisionnel",
        fill=CLOUD)
notes(s, """
[1 min 30] L'architecture s'articule autour de trois briques : un pipeline Python
de traitement, le NLP (BERT multilingue pour le sentiment, BERTopic pour les
thèmes), et un entrepôt PostgreSQL en étoile exploité par Power BI. À gauche,
l'entrepôt : une table de faits centrale — un avis par ligne — entourée de
dimensions (date, produit, source, client, sentiment, thème) et d'une table de
pont pour la relation avis–thème. Mes choix : des modèles multilingues pour
traiter FR et EN avec un seul modèle ; un schéma en étoile optimisé pour
l'analyse ; PostgreSQL et Power BI, standards du décisionnel.
""")

# ===========================================================================
# SLIDE 6 — Réalisation / modules
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "02 · Cœur du projet", "Réalisation — les modules")
pied(s, 6)
puces(s, 0.75, 1.9, 6.1, 3.4, [
    "Sentiment : BERT multilingue → score de −1 à +1",
    "Thèmes : BERTopic + KMeans → 15 thèmes interprétables",
    "Entrepôt : schéma en étoile PostgreSQL, alimenté par ETL",
    "Dashboard Power BI : 2 pages (synthèse + thèmes)",
], size=17)
tuile(s, 0.75, 5.15, 1.85, 1.15, "15", "thèmes", fill=TEAL)
tuile(s, 2.75, 5.15, 1.85, 1.15, "3000", "faits")
tuile(s, 4.75, 5.15, 1.85, 1.15, "10 121", "liens")
img_cadre(s, "capture_modele_powerbi.png", 7.6, 1.95, h=4.35)
texte(s, 7.0, 6.45, 5.9, 0.45, [
    {"t": "Modèle en étoile reconstitué automatiquement par Power BI",
     "size": 11, "italic": True, "color": SLATE, "align": PP_ALIGN.CENTER}])
notes(s, """
[1 min 30] Quatre modules ont été réalisés. Le sentiment, via un BERT multilingue,
produit un score de −1 à +1. Les thèmes, via BERTopic : comme l'algorithme par
défaut donnait des thèmes trop génériques sur des avis courts, j'ai opté pour un
clustering KMeans à 15 thèmes, plus stable et interprétable. L'entrepôt en étoile
a été alimenté par ETL : 3 000 faits et plus de 10 000 liens avis–thème. Enfin,
le tableau de bord Power BI comporte deux pages. À droite, Power BI a reconstitué
seul toutes les relations à partir des clés étrangères — une validation de la
cohérence du modèle.
""")

# ===========================================================================
# SLIDE 7 — Résultats
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "02 · Cœur du projet", "Résultats obtenus")
pied(s, 7)
img_cadre(s, "fig_note_vs_sentiment.png", 0.75, 1.9, w=5.8)
encadre(s, 0.75, 5.95, 5.8, 0.85,
        "Sentiment validé : corrélation 0,89 avec les notes réelles",
        "", fill=CLOUD, tcol=NAVY)
img_cadre(s, "fig_sentiment_theme.png", 7.35, 1.85, w=5.15)
encadre(s, 7.15, 6.3, 5.65, 0.6,
        "Insight clé : la LIVRAISON = 1ᵉʳ motif d'insatisfaction",
        "", fill=TEAL, tcol=WHITE)
notes(s, """
[1 min] Premier résultat : la validation du sentiment. À gauche, la corrélation
entre le sentiment prédit à partir du texte et la note réelle atteint 0,89 —
très élevé, et valable pour les deux langues. Deuxième résultat, à droite : le
croisement thème / sentiment. Il fait ressortir un enseignement fort — le thème
le plus négatif est la livraison, pas le produit. La première source
d'insatisfaction est donc logistique. J'ai aussi détecté une vingtaine d'avis
incohérents, par exemple 4 étoiles avec un texte très négatif : c'est la valeur
ajoutée du NLP, qui lit le texte là où la note seule peut tromper. En toute
honnêteté, la dimension temporelle repose sur des dates simulées.
""")

# ===========================================================================
# SLIDE 8 — Démonstration
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "02 · Cœur du projet", "Démonstration — tableau de bord Power BI")
pied(s, 8)
img_cadre(s, "capture_dashboard_p2.png", 0.75, 1.9, w=8.05)
texte(s, 9.05, 1.95, 3.75, 0.5, [
    {"t": "Scénario de démonstration", "size": 15, "bold": True, "color": NAVY}])
puces(s, 9.05, 2.55, 3.85, 4.2, [
    "Ouvrir le tableau de bord",
    "Page synthèse : KPI + note par catégorie",
    "Filtrer FR / EN (slicer)",
    "Page thèmes : sentiment par thème",
    "Montrer un avis incohérent (note ≠ texte)",
], size=15, gap=10)
notes(s, """
[2 min] Démonstration en direct. J'ouvre le tableau de bord sur la page de
synthèse — trois indicateurs clés, la note moyenne par catégorie, la répartition
des sentiments. Je clique sur le filtre de langue : toute la page se met à jour
instantanément, preuve que le modèle en étoile fonctionne. Je passe sur la page
des thèmes, où la livraison ressort comme thème le plus négatif. Enfin, j'affiche
le tableau des avis incohérents, avec par exemple cet avis noté 4 étoiles dont le
texte est négatif.
[Rappel : répéter la démo au moins 3 fois ; prévoir une capture vidéo de secours.]
""")

# ===========================================================================
# SLIDE 9 — Conclusion & perspectives
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "03 · Conclusion", "Conclusion et perspectives")
pied(s, 9)
encadre(s, 0.75, 1.9, 6.05, 1.5,
        "Bilan",
        "Chaîne complète et fonctionnelle, du texte à la décision. "
        "Sentiment validé (0,89), 15 thèmes, dashboard opérationnel.",
        fill=CLOUD, tcol=NAVY)
texte(s, 0.75, 3.65, 6.05, 0.4, [
    {"t": "LIMITES", "size": 13, "bold": True, "color": TEAL}])
puces(s, 0.75, 4.05, 6.05, 2.4, [
    "Dates simulées (pas de tendance réelle)",
    "Sentiment global, non par aspect",
    "Volume volontairement réduit",
], size=15, gap=7)
texte(s, 7.05, 1.9, 5.75, 0.4, [
    {"t": "PERSPECTIVES", "size": 13, "bold": True, "color": TEAL}])
puces(s, 7.05, 2.3, 5.75, 2.6, [
    "Court terme : étendre le volume d'avis",
    "Moyen terme : analyse de sentiment par aspect",
    "Long terme : sources datées, automatisation du pipeline",
], size=15, gap=9)
encadre(s, 7.05, 5.05, 5.75, 1.35, "Merci de votre attention.",
        "Je reste à votre disposition pour vos questions.",
        fill=NAVY, tcol=TEAL, ccol=WHITE)
notes(s, """
[45 s] En conclusion, ce projet a permis de construire une chaîne complète et
fonctionnelle, du texte brut jusqu'à la décision, en articulant NLP, entrepôt de
données et Business Intelligence. Le sentiment est validé par une corrélation de
0,89, quinze thèmes interprétables ont été extraits, le tableau de bord est
opérationnel. Limites retenues : dates simulées, sentiment global plutôt que par
aspect, volume réduit. En perspective : étendre le volume, mettre en place une
analyse de sentiment par aspect, automatiser le pipeline. Je vous remercie pour
votre attention.
""")

# ===========================================================================
# SLIDE 10 — Annexe : questions du jury
# ===========================================================================
s = prs.slides.add_slide(BLANK)
entete(s, "Annexe", "Questions probables du jury")
pied(s, 10)
paires = [
    ("Pourquoi BERTopic + KMeans et pas HDBSCAN ?",
     "HDBSCAN donnait 2 thèmes génériques sur des avis courts ; KMeans donne 15 thèmes stables."),
    ("Prédire le sentiment alors qu'on a la note ?",
     "2 signaux indépendants → détection des avis incohérents : la valeur ajoutée du NLP."),
    ("Comment gérez-vous le bilingue ?",
     "Embeddings multilingues : un thème regroupe FR et EN (ex. « phone » et « téléphone »)."),
    ("Pourquoi un schéma en étoile ?",
     "Optimisé pour l'analyse ; la table de pont gère la relation N..N avis–thème."),
    ("La note moyenne vaut 3,00, pourquoi ?",
     "Conséquence de l'échantillon équilibré ; l'intérêt est dans les déclinaisons."),
    ("Fiabilité des données ?",
     "Avis réels (Amazon Science), traités en local, identifiants déjà anonymisés."),
]
yy = 1.85
for i, (q, a) in enumerate(paires):
    col = 0 if i < 3 else 1
    x = 0.75 + col * 6.15
    y = 1.85 + (i % 3) * 1.65
    box = encadre(s, x, y, 5.85, 1.45, q, a, fill=CLOUD, tcol=NAVY, ccol=SLATE)
notes(s, "Slide de secours (non comptée dans les 10 minutes) pour répondre aux questions récurrentes.")

prs.save(str(SORTIE))
print("Présentation enregistrée :", SORTIE)
print("Slides :", len(prs.slides._sldIdLst))
