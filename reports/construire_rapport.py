"""
construire_rapport.py
==============================================================================
Construit le rapport PFA au format Word (.docx), conforme à la charte
graphique iSMAGi (Times New Roman 12, justifié, interligne 1,5, marges
2,5/3/2 cm, titres numérotés en décimal, figures/tableaux numérotés).

Sortie : reports/Rapport_PFA_Analyse_Avis.docx
==============================================================================
"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

RACINE = Path(__file__).resolve().parents[1]
FIG = RACINE / "reports" / "figures"
SORTIE = RACINE / "reports" / "_corps_rapport.docx"

NAVY = RGBColor(0x1F, 0x4E, 0x79)
TEAL = RGBColor(0x2E, 0x8B, 0x82)

# Compteurs de figures et tableaux
compteur = {"fig": 0, "tab": 0}

# ---------------------------------------------------------------------------
# Mise en place du document et des styles
# ---------------------------------------------------------------------------
doc = Document()

# Marges (charte : haut/bas 2,5 cm, gauche 3 cm, droite 2 cm)
for s in doc.sections:
    s.top_margin = Cm(2.5)
    s.bottom_margin = Cm(2.5)
    s.left_margin = Cm(3)
    s.right_margin = Cm(2)

# Style Normal : Times New Roman 12, justifié, interligne 1,5
normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
pf = normal.paragraph_format
pf.line_spacing = 1.5
pf.space_after = Pt(6)
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def _set_font(run, taille=12, gras=False, italique=False, couleur=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(taille)
    run.font.bold = gras
    run.font.italic = italique
    if couleur is not None:
        run.font.color.rgb = couleur


def para(texte="", gras=False, italique=False, taille=12, align=None,
         couleur=None, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    r = p.add_run(texte)
    _set_font(r, taille, gras, italique, couleur)
    return p


def titre_chapitre(num, texte):
    """Titre de chapitre : nouvelle page, TNR 14 gras."""
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = True
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.space_before = Pt(6)
    r = p.add_run(f"{num}. {texte}" if num else texte)
    _set_font(r, 14, gras=True, couleur=NAVY)
    # marquer comme Heading 1 pour la table des matières
    p.style = doc.styles["Heading 1"]
    for rr in p.runs:
        _set_font(rr, 14, gras=True, couleur=NAVY)
    return p


def titre_section(num, texte, niveau=2):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(f"{num} {texte}")
    _set_font(r, 12, gras=True, couleur=NAVY if niveau == 2 else TEAL)
    p.style = doc.styles["Heading 2" if niveau == 2 else "Heading 3"]
    for rr in p.runs:
        _set_font(rr, 12, gras=True, couleur=NAVY if niveau == 2 else TEAL)
    return p


def puce(texte):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(texte)
    _set_font(r, 12)
    return p


def figure(nom_fichier, legende, largeur_cm=14, source=None):
    compteur["fig"] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(FIG / nom_fichier), width=Cm(largeur_cm))
    # Légende sous la figure (charte : légende figure en dessous, 10 pt italique)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    r = cap.add_run(f"Figure {compteur['fig']} : {legende}")
    _set_font(r, 10, italique=True)
    if source:
        cap2 = doc.add_paragraph()
        cap2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = cap2.add_run(f"Source : {source}")
        _set_font(rr, 9, italique=True)


def legende_tableau(legende):
    compteur["tab"] += 1
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(2)
    r = cap.add_run(f"Tableau {compteur['tab']} : {legende}")
    _set_font(r, 10, italique=True)


def tableau(entetes, lignes, largeurs=None):
    t = doc.add_table(rows=1, cols=len(entetes))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for i, e in enumerate(entetes):
        c = t.rows[0].cells[i]
        c.paragraphs[0].text = ""
        r = c.paragraphs[0].add_run(e)
        _set_font(r, 11, gras=True)
    for ligne in lignes:
        cells = t.add_row().cells
        for i, val in enumerate(ligne):
            cells[i].paragraphs[0].text = ""
            r = cells[i].paragraphs[0].add_run(str(val))
            _set_font(r, 11)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def champ(instruction):
    """Insère un champ Word (TOC, PAGE...) mis à jour à l'ouverture (F9)."""
    p = doc.add_paragraph()
    r = p.add_run()
    fldBegin = OxmlElement("w:fldChar"); fldBegin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    fldSep = OxmlElement("w:fldChar"); fldSep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t"); txt.text = "  (Mettre à jour le champ : clic droit > Mettre à jour les champs)"
    fldEnd = OxmlElement("w:fldChar"); fldEnd.set(qn("w:fldCharType"), "end")
    r._r.append(fldBegin); r._r.append(instr); r._r.append(fldSep)
    r._r.append(txt); r._r.append(fldEnd)
    return p


def pied_de_page_numero():
    """Numéro de page centré en bas (charte : pagination centrée)."""
    section = doc.sections[0]
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = "PAGE"
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    run._r.append(b); run._r.append(i); run._r.append(e)
    _set_font(run, 9)


def saut_page():
    doc.add_page_break()


# ===========================================================================
#  PAGE DE GARDE
#  -> NON générée ici : on utilise le modèle officiel iSMAGi fourni
#     (Page de garde ISMAGI - ES - PFA.docx), assemblé ensuite par Word.
#     Le corps du rapport commence donc directement aux Remerciements.
# ===========================================================================

# ===========================================================================
#  REMERCIEMENTS
# ===========================================================================
titre_chapitre("", "Remerciements")
para("Au terme de ce projet de fin d'année, nous tenons à exprimer notre "
     "profonde gratitude à toutes les personnes qui ont contribué, de près ou "
     "de loin, à son aboutissement.")
para("Nous adressons nos remerciements les plus sincères à notre encadrant(e), "
     "[Nom de l'encadrant(e)], pour son suivi attentif, ses conseils avisés et "
     "sa disponibilité tout au long de ce travail. Ses remarques constructives "
     "ont constitué une aide précieuse dans l'orientation de nos choix "
     "méthodologiques et techniques.")
para("Nos remerciements s'étendent à l'ensemble du corps professoral de "
     "l'iSMAGi, et plus particulièrement aux enseignants du pôle Engineering "
     "School, dont les enseignements en traitement du langage, en apprentissage "
     "automatique, en entrepôts de données et en informatique décisionnelle ont "
     "constitué le socle de connaissances mobilisé dans ce projet.")
para("Nous remercions enfin les membres du jury pour l'honneur qu'ils nous font "
     "en acceptant d'évaluer ce travail, ainsi que nos familles et nos "
     "camarades de promotion pour leur soutien constant.")

# ===========================================================================
#  SOMMAIRE (champ TOC)
# ===========================================================================
titre_chapitre("", "Sommaire")
para("Le sommaire ci-dessous est généré automatiquement par le traitement de "
     "texte. Après ouverture du document, il convient de le mettre à jour "
     "(clic droit sur le champ puis « Mettre à jour les champs »).",
     italique=True, taille=11)
champ('TOC \\o "1-3" \\h \\z \\u')

# ===========================================================================
#  LISTE DES FIGURES ET DES TABLEAUX
# ===========================================================================
titre_chapitre("", "Liste des figures et des tableaux")
titre_section("", "Liste des figures", niveau=3)
champ('TOC \\h \\z \\c "Figure"')
titre_section("", "Liste des tableaux", niveau=3)
champ('TOC \\h \\z \\c "Tableau"')
para("Remarque : les listes ci-dessus se remplissent automatiquement à la mise "
     "à jour des champs.", italique=True, taille=11)

# ===========================================================================
#  LISTE DES ABRÉVIATIONS
# ===========================================================================
titre_chapitre("", "Liste des abréviations")
abrevs = [
    ("API", "Application Programming Interface (interface de programmation)"),
    ("BERT", "Bidirectional Encoder Representations from Transformers"),
    ("BI", "Business Intelligence (informatique décisionnelle)"),
    ("CSV", "Comma-Separated Values (format de fichier tabulaire)"),
    ("DAX", "Data Analysis Expressions (langage de mesures Power BI)"),
    ("DW", "Data Warehouse (entrepôt de données)"),
    ("ETL", "Extract – Transform – Load (extraction, transformation, chargement)"),
    ("KPI", "Key Performance Indicator (indicateur clé de performance)"),
    ("MARC", "Multilingual Amazon Reviews Corpus"),
    ("NLP", "Natural Language Processing (traitement automatique du langage)"),
    ("PFA", "Projet de Fin d'Année"),
    ("SQL", "Structured Query Language"),
    ("TF-IDF", "Term Frequency – Inverse Document Frequency"),
    ("UMAP", "Uniform Manifold Approximation and Projection"),
]
tableau(["Sigle", "Signification"], abrevs)

# ===========================================================================
#  INTRODUCTION GÉNÉRALE
# ===========================================================================
titre_chapitre("", "Introduction générale")
para("L'essor du commerce électronique et des plateformes de services en ligne "
     "a profondément transformé la relation entre les entreprises et leurs "
     "clients. Désormais, chaque achat peut donner lieu à un avis public : une "
     "appréciation rédigée en langage naturel, accompagnée le plus souvent "
     "d'une note. Ces avis constituent un gisement d'information considérable "
     "sur la satisfaction, les attentes et les motifs d'insatisfaction des "
     "consommateurs. Toutefois, leur volume et leur nature textuelle rendent "
     "leur exploitation manuelle impossible à grande échelle.")
para("Le présent projet de fin d'année s'inscrit dans cette problématique. Il "
     "vise à concevoir et à mettre en œuvre une chaîne de traitement complète "
     "capable de transformer des avis clients rédigés en texte libre en "
     "indicateurs décisionnels exploitables. L'originalité de la démarche "
     "réside dans l'articulation de quatre briques complémentaires, "
     "correspondant aux modules étudiés durant la formation : le traitement "
     "automatique du langage (NLP), l'apprentissage automatique, l'entrepôt de "
     "données et l'informatique décisionnelle (Business Intelligence).")
para("L'idée directrice du projet est la suivante : le NLP joue le rôle de "
     "pont entre le texte brut et l'entrepôt de données. En effet, un avis "
     "textuel n'est pas directement exploitable par un outil décisionnel "
     "classique. Grâce au NLP, ce texte est transformé en données "
     "structurées — un score de sentiment, un ensemble de thèmes, des mesures "
     "quantitatives — qui viennent enrichir l'entrepôt et alimenter, in fine, "
     "un tableau de bord interactif.")
para("Sur le plan économique, l'enjeu est considérable. De nombreuses études "
     "montrent qu'une part importante des consommateurs consulte les avis en "
     "ligne avant un achat et que la note moyenne d'un produit influence "
     "directement son volume de ventes. Les avis constituent donc un actif "
     "stratégique : ils façonnent la réputation numérique de l'entreprise "
     "(e-réputation) et représentent, pour qui sait les analyser, une source "
     "de renseignement continue sur la qualité perçue des produits et des "
     "services. Automatiser leur analyse revient ainsi à doter l'entreprise "
     "d'un véritable dispositif d'écoute client à grande échelle.")
para("Ce rapport est organisé en cinq chapitres. Le premier présente le "
     "contexte, la problématique, les objectifs et les notions fondamentales "
     "mobilisées. Le deuxième décrit la collecte et la préparation des "
     "données. Le troisième détaille le cœur du projet : le traitement NLP, "
     "c'est-à-dire l'analyse de sentiment et l'extraction de thèmes. Le "
     "quatrième porte sur la conception et l'alimentation de l'entrepôt de "
     "données. Le cinquième présente la restitution décisionnelle sous Power BI "
     "ainsi que l'analyse des résultats obtenus. Une conclusion générale dresse "
     "le bilan du travail et ouvre sur des perspectives d'amélioration.")

pied_de_page_numero()

# ===========================================================================
#  CHAPITRE 1
# ===========================================================================
titre_chapitre("1", "Contexte, problématique et fondements théoriques")
para("Ce premier chapitre pose le cadre du projet. Il précise le contexte "
     "métier dans lequel s'inscrit l'analyse d'avis clients, formule la "
     "problématique et les objectifs poursuivis, puis introduit les notions "
     "théoriques indispensables à la compréhension de la suite du rapport.")

titre_section("1.1", "Contexte général")
para("La satisfaction client est aujourd'hui reconnue comme un facteur "
     "déterminant de la performance et de la pérennité des entreprises. Les "
     "avis en ligne en sont l'une des expressions les plus directes : ils "
     "influencent les décisions d'achat des futurs clients et fournissent aux "
     "entreprises un retour d'expérience continu. Or ces avis sont produits en "
     "très grand nombre et dans une forme non structurée — du texte libre — "
     "ce qui complique leur analyse systématique.")
para("Face à ce constat, les entreprises cherchent à automatiser l'analyse de "
     "ces retours afin d'en extraire une connaissance actionnable : quelle est "
     "la tonalité générale des avis ? De quels sujets parlent les clients ? "
     "Quels sont les principaux motifs d'insatisfaction ? C'est précisément à "
     "ces questions que la chaîne développée dans ce projet entend répondre.")
para("L'analyse manuelle de ces retours se heurte à trois limites bien "
     "identifiées. La première est le volume : aucun opérateur humain ne peut "
     "lire et synthétiser des dizaines de milliers d'avis dans un délai utile. "
     "La deuxième est la subjectivité : deux analystes peuvent interpréter "
     "différemment un même texte, ce qui nuit à la fiabilité des conclusions. "
     "La troisième est la difficulté à agréger l'information : même lus, les "
     "avis restent difficiles à quantifier et à croiser avec d'autres "
     "dimensions telles que la catégorie de produit ou la période. "
     "L'automatisation par le NLP et l'organisation des résultats dans un "
     "entrepôt de données apportent une réponse directe à ces trois limites.")

titre_section("1.2", "Problématique")
para("La problématique du projet peut être formulée ainsi : comment "
     "transformer un ensemble volumineux d'avis clients rédigés en langage "
     "naturel, et dans plusieurs langues, en indicateurs fiables et lisibles, "
     "permettant un pilotage décisionnel de la satisfaction ?")
para("Cette problématique soulève plusieurs difficultés. D'abord, le texte "
     "libre est intrinsèquement ambigu et bruité. Ensuite, les avis sont "
     "rédigés en français et en anglais, ce qui impose des outils capables de "
     "traiter le multilinguisme. Enfin, l'information extraite doit être "
     "organisée dans un modèle de données adapté à l'analyse décisionnelle, "
     "puis restituée de manière intelligible à un utilisateur métier.")

titre_section("1.3", "Objectifs du projet")
para("L'objectif principal est de concevoir une chaîne de bout en bout "
     "allant de la collecte des avis jusqu'à leur restitution dans un tableau "
     "de bord. Cet objectif se décline en plusieurs objectifs spécifiques :")
puce("Collecter un ensemble représentatif d'avis clients bilingues (français "
     "et anglais) associés à une note.")
puce("Nettoyer et préparer le texte tout en préservant sa richesse pour les "
     "modèles de langage.")
puce("Déterminer automatiquement le sentiment exprimé par chaque avis.")
puce("Découvrir les thèmes abordés par les clients et relier chaque avis aux "
     "thèmes qu'il traite.")
puce("Modéliser un entrepôt de données en schéma en étoile et l'alimenter au "
     "moyen d'un processus ETL.")
puce("Restituer les résultats dans un tableau de bord décisionnel Power BI.")

para("Le périmètre du projet a été délibérément circonscrit afin de rester "
     "maîtrisable dans le cadre d'un projet de fin d'année. Il porte sur deux "
     "langues, le français et l'anglais, et sur un échantillon d'avis de taille "
     "modérée. L'accent a été mis sur la cohérence et la complétude de la "
     "chaîne, de la collecte jusqu'à la restitution, plutôt que sur "
     "l'optimisation d'une brique isolée. Cette orientation correspond à la "
     "vocation pédagogique du projet, qui vise à démontrer la maîtrise de "
     "l'ensemble des maillons et de leur articulation.")

titre_section("1.4", "Fondements théoriques")
titre_section("1.4.1", "Le traitement automatique du langage", niveau=3)
para("Le traitement automatique du langage (NLP) regroupe l'ensemble des "
     "techniques permettant à une machine d'analyser et de comprendre le "
     "langage humain. Dans ce projet, deux tâches de NLP sont mobilisées : "
     "l'analyse de sentiment et la modélisation de thèmes.")
para("L'analyse de sentiment vise à déterminer la polarité d'un texte, "
     "c'est-à-dire son caractère positif, neutre ou négatif. Les approches "
     "modernes reposent sur des modèles de langage pré-entraînés de type "
     "Transformer, dont le plus connu est BERT (Devlin et al., 2019). Ces "
     "modèles capturent le sens des mots en fonction de leur contexte, ce qui "
     "améliore nettement la qualité de l'analyse par rapport aux approches "
     "fondées sur des dictionnaires de mots.")
para("Les modèles de type Transformer reposent sur un mécanisme d'attention "
     "qui, pour chaque mot, pondère l'importance des autres mots de la phrase. "
     "Ce mécanisme permet au modèle de saisir le sens d'un mot en fonction de "
     "son contexte : le terme « pomme » n'est pas interprété de la même manière "
     "dans « une pomme de terre » et dans « un téléphone de la marque à la "
     "pomme ». Cette prise en compte du contexte explique la supériorité de "
     "ces modèles pour des tâches comme l'analyse de sentiment, où la négation "
     "et les tournures ironiques jouent un rôle déterminant. Un modèle dit "
     "multilingue est entraîné simultanément sur plusieurs langues, ce qui lui "
     "permet de traiter indifféremment le français et l'anglais.")
para("La modélisation de thèmes (topic modeling) cherche à regrouper "
     "automatiquement les documents traitant du même sujet. L'approche retenue "
     "dans ce projet, BERTopic (Grootendorst, 2022), s'appuie sur des "
     "représentations vectorielles de phrases (embeddings) produites par un "
     "modèle de type Sentence-BERT (Reimers & Gurevych, 2019). Ces vecteurs "
     "traduisent la proximité de sens entre les textes, indépendamment de la "
     "langue lorsque le modèle est multilingue.")

titre_section("1.4.2", "Entrepôt de données et modélisation dimensionnelle",
              niveau=3)
para("Un entrepôt de données (Data Warehouse) est une base de données "
     "orientée analyse, conçue pour agréger et historiser de grands volumes de "
     "données à des fins décisionnelles (Inmon, 2005). Sa modélisation repose "
     "le plus souvent sur une approche dimensionnelle (Kimball & Ross, 2013), "
     "dont la forme la plus répandue est le schéma en étoile.")
para("Dans un schéma en étoile, une table de faits centrale contient les "
     "mesures numériques que l'on souhaite analyser (ici, la note et le score "
     "de sentiment). Cette table est entourée de tables de dimensions qui "
     "décrivent le contexte des faits (le produit, la date, la source, le "
     "client). Lorsqu'une relation est de type plusieurs-à-plusieurs, on "
     "introduit une table de pont (bridge) qui la matérialise.")

titre_section("1.4.3", "Informatique décisionnelle et processus ETL", niveau=3)
para("L'informatique décisionnelle (Business Intelligence) désigne l'ensemble "
     "des outils permettant de restituer les données sous une forme "
     "exploitable pour la prise de décision, typiquement au moyen de tableaux "
     "de bord. Le processus ETL (Extract – Transform – Load) constitue le trait "
     "d'union entre les sources de données et l'entrepôt : il extrait les "
     "données, les transforme (nettoyage, mise en forme, calcul des clés) puis "
     "les charge dans les tables cibles.")

titre_section("1.4.4", "Représentations vectorielles et mesure de similarité",
              niveau=3)
para("Le regroupement des avis par thème repose sur la notion "
     "d'embedding : chaque texte est projeté dans un espace vectoriel de "
     "grande dimension, dans lequel deux textes de sens proche sont "
     "représentés par deux vecteurs proches. La proximité entre vecteurs se "
     "mesure généralement par la similarité cosinus, qui évalue l'angle entre "
     "eux plutôt que leur distance absolue. C'est cette propriété qui permet à "
     "un modèle multilingue de rapprocher un avis français d'un avis anglais "
     "traitant du même sujet, dès lors que leurs vecteurs pointent dans une "
     "direction voisine. La qualité des thèmes obtenus dépend donc directement "
     "de la qualité de ces représentations.")

titre_section("1.5", "Méthodologie et outils")
para("La démarche adoptée est incrémentale : chaque étape du pipeline a été "
     "développée, testée sur un petit échantillon, puis exécutée sur "
     "l'ensemble des données. L'ensemble des traitements a été implémenté en "
     "langage Python, choisi pour la richesse de son écosystème scientifique. "
     "Le tableau suivant récapitule la pile technologique du projet.")
legende_tableau("Pile technologique du projet")
tableau(["Étape", "Outils / bibliothèques"], [
    ["Collecte", "Python, bibliothèque Hugging Face (datasets / hub)"],
    ["Nettoyage", "Python, pandas, expressions régulières"],
    ["Analyse de sentiment", "Transformers, modèle BERT multilingue, PyTorch"],
    ["Extraction de thèmes", "BERTopic, Sentence-Transformers, UMAP, KMeans"],
    ["Entrepôt de données", "PostgreSQL"],
    ["ETL", "Python, pandas, SQLAlchemy"],
    ["Restitution (BI)", "Microsoft Power BI"],
])
para("La figure suivante synthétise l'enchaînement des étapes, du texte brut "
     "jusqu'au tableau de bord décisionnel.")
figure("fig_pipeline.png", "Chaîne de traitement du projet, de la collecte à "
       "la restitution", largeur_cm=15)
para("Comme l'illustre cette figure, la valeur ajoutée du projet réside dans "
     "l'enchaînement cohérent des briques : le NLP occupe une position "
     "centrale, car c'est lui qui convertit le texte en données structurées "
     "susceptibles d'alimenter l'entrepôt puis le tableau de bord.")
para("Une attention particulière a été portée à la reproductibilité des "
     "traitements. Les graines aléatoires ont été fixées à chaque étape "
     "impliquant un tirage ou un algorithme non déterministe, de sorte qu'une "
     "réexécution du pipeline produise exactement les mêmes résultats. Par "
     "ailleurs, chaque étape a été validée sur un échantillon réduit avant "
     "d'être appliquée à l'ensemble des données, ce qui a permis de détecter "
     "et de corriger rapidement les anomalies sans mobiliser inutilement les "
     "ressources de calcul.")

# ===========================================================================
#  CHAPITRE 2
# ===========================================================================
titre_chapitre("2", "Collecte et préparation des données")
para("Ce chapitre décrit la première phase opérationnelle du projet : le choix "
     "et la constitution du jeu de données, puis sa préparation en vue des "
     "traitements NLP.")

titre_section("2.1", "Choix et présentation du jeu de données")
para("Le jeu de données retenu est le Multilingual Amazon Reviews Corpus "
     "(MARC), publié par Amazon Science à des fins de recherche (Keung et al., "
     "2020). Il rassemble de véritables avis clients rédigés sur la plateforme "
     "Amazon entre 2015 et 2019, dans six langues. Seuls le français et "
     "l'anglais ont été conservés, conformément au périmètre du projet.")
para("Ce corpus présente plusieurs atouts qui ont motivé son choix. Il fournit "
     "pour chaque avis une note de 1 à 5 étoiles, directement exploitable comme "
     "mesure et comme référence pour valider le modèle de sentiment. Il indique "
     "la catégorie du produit ainsi que des identifiants anonymisés de produit "
     "et de client, qui se transposent naturellement dans les dimensions de "
     "l'entrepôt. Enfin, il s'agit de données réelles et reconnues, ce qui "
     "confère au projet une base crédible. Le tableau ci-dessous détaille la "
     "structure des données.")
legende_tableau("Structure des données du corpus MARC")
tableau(["Champ", "Description", "Usage dans le projet"], [
    ["review_body", "Corps de l'avis", "Entrée du NLP"],
    ["review_title", "Titre de l'avis", "Complément de texte"],
    ["stars", "Note de 1 à 5", "Mesure « note »"],
    ["language", "Langue (fr / en)", "Dimension source"],
    ["product_id", "Identifiant produit", "Dimension produit"],
    ["product_category", "Catégorie du produit", "Attribut produit"],
    ["reviewer_id", "Identifiant client", "Dimension client"],
])

titre_section("2.2", "Stratégie d'échantillonnage")
para("Le corpus complet comportant plusieurs centaines de milliers d'avis, un "
     "échantillon de 3 000 avis a été constitué, réparti à parts égales entre "
     "le français et l'anglais. Surtout, l'échantillon a été volontairement "
     "équilibré sur les notes : 600 avis pour chacune des cinq notes. Ce choix "
     "évite que l'analyse ne soit dominée par une note particulière et garantit "
     "que chaque niveau de satisfaction est correctement représenté. La graine "
     "aléatoire a été fixée afin d'assurer la reproductibilité de "
     "l'échantillonnage.")
figure("fig_langue.png", "Répartition des avis par langue", largeur_cm=9)
figure("fig_notes.png", "Répartition équilibrée de l'échantillon par note",
       largeur_cm=12)
para("Les deux figures précédentes confirment l'équilibre recherché : les deux "
     "langues sont représentées à parité et chaque note regroupe un nombre "
     "identique d'avis.")

titre_section("2.2.1", "Aperçu exploratoire des données", niveau=3)
para("Une exploration préalable des données permet d'en cerner les grandes "
     "caractéristiques. La figure suivante présente, à gauche, la distribution "
     "du nombre de mots par avis et, à droite, la note moyenne selon la langue.")
figure("fig_exploration.png", "Distribution de la longueur des avis et note "
       "moyenne par langue", largeur_cm=15)
para("On observe que les avis sont majoritairement courts, la plupart "
     "comportant quelques dizaines de mots seulement. Cette brièveté a des "
     "conséquences directes sur les traitements NLP, en particulier sur "
     "l'extraction de thèmes, comme le chapitre suivant le montrera. La note "
     "moyenne, quant à elle, demeure très proche entre les deux langues, ce qui "
     "s'explique par l'équilibrage volontaire de l'échantillon et confirme "
     "l'absence de biais linguistique dans la constitution du corpus.")

titre_section("2.3", "Nettoyage du texte")
para("Le nettoyage des données textuelles a été conçu selon un principe "
     "important : il doit rester léger. En effet, les modèles de langage "
     "utilisés par la suite (BERT et les embeddings de phrases) ont été "
     "entraînés sur du texte naturel. Supprimer la ponctuation, les majuscules "
     "ou les mots outils dégraderait leur compréhension du sens. Le nettoyage "
     "s'est donc limité aux opérations suivantes :")
puce("Fusion du titre et du corps de l'avis, le titre portant souvent "
     "l'opinion principale.")
puce("Suppression des balises HTML, des adresses internet et des caractères "
     "de contrôle.")
puce("Normalisation des espaces multiples et suppression des avis vides.")
para("Cette étape a également été l'occasion de calculer deux mesures qui "
     "enrichiront la table de faits : la longueur du texte, exprimée en nombre "
     "de caractères, et le nombre de mots. Après nettoyage, la totalité des "
     "3 000 avis a été conservée, avec une longueur moyenne d'environ 190 "
     "caractères et 34 mots par avis.")

titre_section("2.4", "Limites du jeu de données")
para("Le corpus retenu présente néanmoins certaines limites qu'il convient de "
     "reconnaître. La première, déjà évoquée, est l'absence de date associée à "
     "chaque avis, qui a nécessité la construction d'une dimension temporelle "
     "simulée. La deuxième tient au caractère tronqué des avis, limités à "
     "2 000 caractères dans le corpus d'origine ; cette contrainte reste "
     "toutefois sans effet notable, la grande majorité des avis étant courts. "
     "Enfin, l'équilibrage artificiel des notes, s'il facilite l'apprentissage "
     "et l'analyse, ne reflète pas la distribution réelle des avis sur une "
     "plateforme, où les notes extrêmes sont souvent surreprésentées. Ces "
     "limites ne remettent pas en cause la validité de la démarche, mais elles "
     "en délimitent la portée.")

titre_section("2.5", "Synthèse")
para("À l'issue de ce chapitre, nous disposons d'un jeu de 3 000 avis "
     "bilingues, propres et enrichis de mesures textuelles. Ces données "
     "constituent la matière première des traitements NLP présentés dans le "
     "chapitre suivant.")

# ===========================================================================
#  CHAPITRE 3
# ===========================================================================
titre_chapitre("3", "Traitement automatique du langage : sentiment et thèmes")
para("Ce chapitre constitue le cœur méthodologique du projet. Il présente les "
     "deux traitements NLP qui transforment le texte en données structurées : "
     "l'analyse de sentiment, puis l'extraction de thèmes.")

titre_section("3.1", "Analyse de sentiment")
titre_section("3.1.1", "Modèle et méthode", niveau=3)
para("L'analyse de sentiment a été réalisée à l'aide d'un modèle BERT "
     "multilingue spécialisé, capable de traiter nativement le français et "
     "l'anglais. Ce modèle prédit, à partir du texte d'un avis, une note de 1 "
     "à 5 étoiles. Pour chaque avis, il fournit une distribution de "
     "probabilité sur les cinq classes. À partir de cette distribution, nous "
     "calculons l'espérance des étoiles, c'est-à-dire une note continue "
     "comprise entre 1 et 5, que nous convertissons ensuite en un score de "
     "polarité compris entre -1 (très négatif) et +1 (très positif).")
para("Un choix méthodologique mérite d'être souligné. Le sentiment est prédit "
     "à partir du seul texte, indépendamment de la note effectivement attribuée "
     "par le client. Nous disposons ainsi de deux signaux distincts : la note "
     "cliquée et le sentiment exprimé par le texte. Leur comparaison ouvre des "
     "analyses à forte valeur ajoutée, notamment la détection d'avis "
     "incohérents. Chaque avis est enfin classé dans l'une des trois "
     "catégories : négatif, neutre ou positif, qui alimenteront la dimension "
     "de sentiment de l'entrepôt.")
para("Sur le plan technique, chaque avis est d'abord découpé en unités "
     "élémentaires (tokens) par le tokeniseur associé au modèle, puis tronqué "
     "au-delà d'une longueur maximale afin de respecter la capacité du réseau. "
     "Les avis étant courts, cette troncature n'entraîne aucune perte "
     "d'information significative. Pour des raisons de performance, les avis "
     "sont traités par lots plutôt qu'un par un, et l'inférence est réalisée "
     "sans calcul de gradient, le modèle étant utilisé uniquement en prédiction "
     "et non en apprentissage.")

titre_section("3.1.2", "Résultats et validation", niveau=3)
para("La répartition des avis selon la catégorie de sentiment prédite est "
     "présentée ci-dessous.")
figure("fig_sentiment_cat.png", "Répartition des avis par catégorie de "
       "sentiment", largeur_cm=12)
para("La validité du modèle a été vérifiée en confrontant le sentiment prédit "
     "à la note réellement attribuée par les clients. Cette confrontation est "
     "riche d'enseignement : la corrélation entre les deux atteint 0,89, ce "
     "qui témoigne d'une très forte concordance. La figure suivante montre que "
     "le sentiment moyen prédit croît de façon régulière avec la note réelle, "
     "de 1,4 étoile pour les avis notés 1 à 4,6 étoiles pour les avis notés 5.")
figure("fig_note_vs_sentiment.png", "Validation du modèle : note réelle du "
       "client comparée au sentiment prédit à partir du texte", largeur_cm=13)
para("Ce résultat valide l'approche retenue et confirme que le modèle "
     "fonctionne correctement sur les deux langues du corpus, sans qu'il soit "
     "nécessaire de recourir à deux modèles distincts.")

titre_section("3.2", "Extraction des thèmes")
titre_section("3.2.1", "Approche et représentation multilingue", niveau=3)
para("L'extraction de thèmes a été réalisée avec BERTopic. La méthode se "
     "déroule en plusieurs temps : chaque avis est d'abord transformé en un "
     "vecteur de sens (embedding) au moyen d'un modèle de phrases multilingue ; "
     "la dimension de ces vecteurs est ensuite réduite par l'algorithme UMAP "
     "(McInnes et al., 2018) ; les vecteurs sont enfin regroupés en thèmes, "
     "chaque thème étant nommé par ses mots-clés les plus représentatifs à "
     "l'aide d'une pondération de type TF-IDF adaptée aux groupes.")
para("Le recours à un modèle d'embeddings multilingue est déterminant : il "
     "place dans le même espace des textes de sens voisin, quelle que soit "
     "leur langue. C'est pourquoi certains thèmes rassemblent des mots-clés "
     "français et anglais, par exemple « phone » et « téléphone », ou encore "
     "« book » et « livre ». Le regroupement s'opère donc par le sens et non "
     "par la langue, ce qui constitue un atout majeur pour un corpus bilingue.")

titre_section("3.2.2", "Du choix de l'algorithme de regroupement", niveau=3)
para("Une première tentative a été menée avec l'algorithme de regroupement "
     "proposé par défaut, fondé sur la densité (HDBSCAN). Sur des avis courts "
     "et génériques, ce dernier a classé la majorité des avis comme du bruit et "
     "n'a produit que deux thèmes trop généraux, séparés essentiellement par la "
     "langue. Ce résultat s'est révélé inexploitable.")
para("Nous avons donc opté pour un regroupement par KMeans avec un nombre de "
     "thèmes fixé à quinze. Ce choix garantit un ensemble de thèmes stable, "
     "équilibré et interprétable, mieux adapté à la nature courte des avis. Le "
     "tableau suivant résume cette comparaison.")
legende_tableau("Comparaison des deux approches de regroupement")
tableau(["Critère", "HDBSCAN (défaut)", "KMeans (retenu)"], [
    ["Nombre de thèmes", "2 (inexploitable)", "15"],
    ["Gestion du bruit", "Majorité en « bruit »", "Aucun avis écarté"],
    ["Interprétabilité", "Faible, thèmes génériques", "Bonne, thèmes ciblés"],
    ["Adaptation aux avis courts", "Faible", "Élevée"],
])

titre_section("3.2.3", "Thèmes obtenus", niveau=3)
para("Quinze thèmes ont été extraits. Ils recouvrent des préoccupations "
     "concrètes des clients : la livraison, la taille des vêtements, "
     "l'autonomie et la charge des téléphones, l'éclairage, l'odeur et le "
     "goût, les livres, les montres, ou encore le son. Les deux figures "
     "suivantes présentent respectivement le sentiment moyen associé à chaque "
     "thème et le volume d'avis qu'il rassemble.")
figure("fig_sentiment_theme.png", "Sentiment moyen par thème", largeur_cm=14)
para("Cette figure met en évidence un résultat particulièrement instructif : "
     "le thème le plus négatif est celui de la livraison (mots-clés « reçu, "
     "jamais, amazon, article »), avec un sentiment nettement inférieur aux "
     "autres. Autrement dit, la première source d'insatisfaction n'est pas le "
     "produit en lui-même mais le fait de ne pas recevoir la commande. À "
     "l'inverse, les thèmes liés aux jeux et aux livres sont les plus positifs.")
figure("fig_taille_theme.png", "Volume d'avis rattachés à chaque thème",
       largeur_cm=14)

titre_section("3.2.4", "Nommage et lisibilité des thèmes", niveau=3)
para("Un thème n'est pas immédiatement lisible : il se présente d'abord comme "
     "un groupe d'avis. Pour le rendre interprétable, chaque thème est nommé "
     "par les mots les plus caractéristiques des avis qui le composent, "
     "identifiés au moyen d'une pondération de type TF-IDF appliquée aux "
     "groupes. Afin d'éviter que ces mots-clés ne soient pollués par des mots "
     "outils dépourvus de sens (articles, prépositions, conjonctions), une "
     "liste de mots vides propre au français et à l'anglais a été appliquée "
     "lors de cette étape de nommage. Il est important de noter que cette "
     "suppression n'intervient qu'au moment de nommer les thèmes : les "
     "embeddings, eux, sont calculés sur le texte intégral, préservant ainsi "
     "toute la richesse sémantique nécessaire au regroupement.")

titre_section("3.3", "Relation entre avis et thèmes")
para("Un avis peut aborder plusieurs sujets à la fois — par exemple critiquer "
     "la qualité d'un produit tout en saluant la rapidité de la livraison. "
     "Pour rendre compte de cette réalité, chaque avis n'est pas rattaché à un "
     "thème unique, mais à l'ensemble des thèmes dont la probabilité "
     "d'appartenance dépasse un seuil. Cette relation est donc de type "
     "plusieurs-à-plusieurs.")
figure("fig_themes_par_avis.png", "Distribution du nombre de thèmes traités "
       "par avis", largeur_cm=12)
para("Comme le montre la figure, une large majorité des avis traite au moins "
     "deux thèmes. Ce constat justifie pleinement le recours à une table de "
     "pont dans l'entrepôt de données : sans elle, il serait impossible de "
     "représenter fidèlement cette multiplicité de thèmes par avis. Ce point "
     "sera développé dans le chapitre consacré à la modélisation.")

# ===========================================================================
#  CHAPITRE 4
# ===========================================================================
titre_section("3.4", "Difficultés rencontrées et solutions apportées")
para("Le traitement NLP a soulevé plusieurs difficultés dont la résolution a "
     "orienté les choix techniques du projet. La principale a concerné la "
     "qualité des thèmes. La méthode de regroupement par défaut, éprouvée sur "
     "des documents longs, s'est révélée inadaptée à des avis courts et "
     "génériques : elle produisait un nombre insuffisant de thèmes, séparés "
     "par la langue plutôt que par le sujet. Cette difficulté a été surmontée "
     "en substituant à cet algorithme un regroupement par KMeans à nombre de "
     "thèmes fixé, mieux adapté à la nature des données.")
para("Une seconde difficulté a tenu au coût de calcul. L'analyse de sentiment "
     "par un modèle de langage volumineux, exécutée sur un processeur "
     "classique, est relativement lente. Le traitement par lots et la "
     "désactivation du calcul de gradient ont permis de le maintenir dans des "
     "durées raisonnables. Enfin, la cohabitation du français et de l'anglais "
     "dans un même corpus, potentielle source de complexité, a été résolue par "
     "le recours systématique à des modèles multilingues, évitant le "
     "développement et la maintenance de deux chaînes de traitement distinctes.")

titre_chapitre("4", "Conception et alimentation de l'entrepôt de données")
para("Une fois les avis enrichis d'un sentiment et de thèmes, ces données "
     "doivent être organisées dans une structure propice à l'analyse "
     "décisionnelle. Ce chapitre présente la modélisation de l'entrepôt puis "
     "le processus ETL qui l'alimente.")

titre_section("4.1", "Modèle en étoile")
para("Le modèle retenu est un schéma en étoile. Il se compose d'une table de "
     "faits, de six dimensions et d'une table de pont. La figure suivante en "
     "donne une représentation d'ensemble.")
figure("fig_etoile.png", "Modèle en étoile de l'entrepôt de données",
       largeur_cm=14)
para("Ce modèle, une fois l'entrepôt alimenté, est repris tel quel par l'outil "
     "décisionnel. La figure suivante présente le modèle tel que Power BI le "
     "reconstitue automatiquement à partir de la base.")
figure("capture_modele_powerbi.png", "Modèle de données reconstitué dans "
       "Power BI à partir de l'entrepôt PostgreSQL", largeur_cm=15,
       source="Capture d'écran Power BI Desktop")
para("Il convient de souligner que Power BI a détecté seul l'ensemble des "
     "relations, sans intervention manuelle. Cette détection automatique "
     "s'appuie sur les contraintes de clés étrangères déclarées lors de la "
     "création du schéma : elle constitue donc une validation indirecte de la "
     "cohérence de la modélisation. On distingue par ailleurs la double flèche "
     "portée par la relation entre la table de faits et la table de pont, dont "
     "la justification est donnée au chapitre 5.")
para("La table de faits, nommée fait_avis, a pour grain un avis : chaque ligne "
     "correspond à un avis unique. Elle contient les mesures numériques du "
     "projet (la note, le score de sentiment, le sentiment prédit, la longueur "
     "du texte et le nombre de mots) ainsi que les clés étrangères vers les "
     "dimensions. Le tableau ci-dessous récapitule mesures et dimensions.")
legende_tableau("Mesures et dimensions de l'entrepôt")
tableau(["Élément", "Type", "Rôle"], [
    ["note", "Mesure", "Note attribuée par le client (1 à 5)"],
    ["score_sentiment", "Mesure", "Polarité du texte (-1 à +1)"],
    ["sentiment_etoiles", "Mesure", "Sentiment prédit (1 à 5)"],
    ["longueur_texte / nombre_mots", "Mesure", "Volume textuel de l'avis"],
    ["dim_date", "Dimension", "Analyse temporelle"],
    ["dim_produit", "Dimension", "Produit et catégorie"],
    ["dim_source", "Dimension", "Plateforme et langue"],
    ["dim_client", "Dimension", "Client anonymisé"],
    ["dim_sentiment", "Dimension", "Catégorie de sentiment"],
    ["dim_theme", "Dimension", "Thèmes issus du NLP"],
    ["bridge_avis_theme", "Table de pont", "Relation avis – thème (N..N)"],
])

titre_section("4.2", "Choix de conception")
para("Plusieurs décisions de modélisation structurent l'entrepôt et méritent "
     "d'être justifiées.")
titre_section("4.2.1", "Clés de substitution", niveau=3)
para("Chaque dimension est dotée d'une clé de substitution, c'est-à-dire un "
     "identifiant entier généré par la base, indépendant des identifiants "
     "métier issus de la source. La table de faits ne référence que ces clés "
     "entières, ce qui accélère les jointures et rend l'entrepôt indépendant "
     "des évolutions de la source. Les identifiants d'origine sont néanmoins "
     "conservés dans les dimensions à des fins de traçabilité.")
titre_section("4.2.2", "Table de pont pour les thèmes", niveau=3)
para("Comme établi au chapitre précédent, un avis traite fréquemment plusieurs "
     "thèmes. Cette relation plusieurs-à-plusieurs ne peut être représentée "
     "directement dans un schéma en étoile classique. Elle est donc "
     "matérialisée par la table de pont bridge_avis_theme, qui associe un avis "
     "à un thème et conserve, pour chaque association, un poids d'appartenance "
     "fourni par le NLP.")
titre_section("4.2.3", "Dimension temporelle", niveau=3)
para("Le corpus MARC ne fournit pas de date pour chaque avis. Afin de "
     "permettre néanmoins des analyses temporelles dans le tableau de bord, une "
     "dimension date a été construite sous la forme d'un calendrier complet "
     "couvrant la période de collecte (2015-2019), et une date a été affectée à "
     "chaque avis. Ce point est explicitement documenté comme une simulation, "
     "afin de ne pas induire le lecteur en erreur.")

titre_section("4.3", "Processus ETL")
para("L'alimentation de l'entrepôt suit la logique Extract – Transform – Load. "
     "L'étape d'extraction lit les fichiers issus des traitements précédents. "
     "L'étape de transformation construit les dimensions à partir des valeurs "
     "distinctes, génère la dimension date, puis remplace les identifiants "
     "métier par les clés de substitution générées par la base. L'étape de "
     "chargement insère successivement les dimensions, la table de faits, puis "
     "la table de pont, en respectant les contraintes d'intégrité "
     "référentielle.")
para("À l'issue de l'ETL, l'entrepôt contient 3 000 faits, 15 thèmes et plus "
     "de 10 000 associations avis – thème. Des vues analytiques ont enfin été "
     "créées afin de faciliter l'exploitation décisionnelle : satisfaction par "
     "catégorie, sentiment par thème et détection des avis incohérents.")

# ===========================================================================
#  CHAPITRE 5
# ===========================================================================
titre_section("4.4", "Qualité et intégrité des données")
para("L'entrepôt a été conçu pour garantir l'intégrité des données. Les clés "
     "étrangères de la table de faits référencent obligatoirement une ligne "
     "existante des dimensions, ce qui interdit l'insertion d'un avis rattaché "
     "à un produit ou à une source inconnus. Une contrainte de validation "
     "impose par ailleurs que la note soit comprise entre 1 et 5. Des index "
     "ont été créés sur les clés étrangères afin d'accélérer les jointures "
     "sollicitées par le tableau de bord. Enfin, le processus ETL a été rendu "
     "ré-exécutable : il vide les tables avant chaque chargement, de sorte "
     "qu'une nouvelle exécution reparte toujours d'un état propre et cohérent.")
para("Le choix d'un schéma en étoile, plutôt qu'un modèle entièrement "
     "normalisé, mérite d'être justifié. Un modèle normalisé limite la "
     "redondance et convient aux applications transactionnelles ; un schéma en "
     "étoile, au contraire, assume une certaine redondance au profit de la "
     "simplicité des requêtes analytiques et de la performance. Cette seconde "
     "logique est celle qui prévaut dans les entrepôts décisionnels, et c'est "
     "pourquoi elle a été retenue ici.")

titre_chapitre("5", "Restitution décisionnelle et analyse des résultats")
para("Ce dernier chapitre présente la restitution des données dans un tableau "
     "de bord Power BI, puis l'analyse des principaux résultats obtenus.")

titre_section("5.1", "Architecture de restitution")
para("Power BI se connecte directement à l'entrepôt PostgreSQL et importe les "
     "tables du schéma en étoile. Les relations entre la table de faits et les "
     "dimensions y sont définies, la dimension date étant déclarée comme table "
     "de dates afin d'activer les fonctions temporelles. Aucune transformation "
     "supplémentaire n'est nécessaire dans l'outil : l'ensemble du travail de "
     "préparation ayant été réalisé en amont, Power BI se limite à la lecture "
     "et à la visualisation. C'est là tout l'intérêt de disposer d'un véritable "
     "entrepôt de données.")
para("Un ajustement technique s'est toutefois révélé indispensable, lié à la "
     "table de pont. Par défaut, dans un modèle décisionnel, les filtres se "
     "propagent uniquement du côté « un » vers le côté « plusieurs » d'une "
     "relation. Or la table de pont se situe du côté « plusieurs » de ses deux "
     "relations : un filtre appliqué sur un thème atteignait donc la table de "
     "pont, mais s'arrêtait là, sans jamais parvenir à la table de faits. "
     "Concrètement, tous les thèmes affichaient la même valeur, égale à la "
     "moyenne globale.")
para("La solution a consisté à activer le filtrage croisé bidirectionnel sur "
     "la relation reliant la table de faits à la table de pont. Les filtres de "
     "thème se propagent alors correctement jusqu'aux faits. Ce point illustre "
     "une difficulté classique de la modélisation des relations "
     "plusieurs-à-plusieurs dans les outils décisionnels.")

titre_section("5.2", "Indicateurs restitués")
para("Le tableau de bord s'organise autour d'indicateurs clés et de "
     "visualisations croisées. Parmi les indicateurs figurent le nombre "
     "d'avis, la note moyenne, le score de sentiment moyen et la part d'avis "
     "positifs. Ces indicateurs peuvent être filtrés par langue, par catégorie "
     "de produit, par thème ou par période.")
para("Ces indicateurs sont définis dans Power BI au moyen de mesures écrites "
     "dans le langage DAX, qui recalcule automatiquement leur valeur en "
     "fonction des filtres appliqués par l'utilisateur. Le tableau suivant "
     "présente les principales mesures du tableau de bord.")
legende_tableau("Principales mesures décisionnelles (DAX)")
tableau(["Indicateur", "Définition"], [
    ["Nombre d'avis", "Comptage des lignes de la table de faits"],
    ["Note moyenne", "Moyenne de la mesure « note »"],
    ["Sentiment moyen", "Moyenne du score de sentiment"],
    ["Part d'avis positifs", "Proportion d'avis de catégorie « positif »"],
])
para("Le tableau de bord se structure en deux pages : une page de synthèse "
     "consacrée à la satisfaction globale, et une page dédiée à l'analyse des "
     "thèmes issus du NLP. La première page est reproduite ci-dessous.")
figure("capture_dashboard_p1.png", "Page de synthèse du tableau de bord "
       "Power BI", largeur_cm=15,
       source="Capture d'écran Power BI Desktop")
para("Cette page combine trois cartes d'indicateurs, la note moyenne par "
     "catégorie de produit et la répartition des sentiments. On notera que la "
     "note moyenne globale s'établit exactement à 3,00 : ce résultat n'est pas "
     "fortuit, il découle mécaniquement de l'équilibrage volontaire de "
     "l'échantillon, qui comporte autant d'avis pour chacune des cinq notes. "
     "L'information pertinente ne réside donc pas dans cette moyenne globale, "
     "mais dans ses déclinaisons par catégorie, par thème et par langue.")

titre_section("5.3", "Analyse des résultats")
titre_section("5.3.1", "Satisfaction par catégorie de produit", niveau=3)
para("L'analyse de la note moyenne par catégorie de produit révèle des écarts "
     "de satisfaction sensibles selon les familles de produits, comme "
     "l'illustre la figure suivante.")
figure("fig_satisfaction_categorie.png", "Note moyenne par catégorie de "
       "produit", largeur_cm=13)
para("Les catégories liées aux contenus culturels, comme les livres "
     "numériques, obtiennent les meilleures notes, tandis que d'autres "
     "familles de produits présentent une satisfaction plus mitigée. Ce type "
     "de lecture permet d'orienter les efforts d'amélioration vers les "
     "catégories les plus fragiles.")
titre_section("5.3.2", "Thèmes d'insatisfaction", niveau=3)
para("Le croisement des thèmes et du sentiment constitue l'un des apports "
     "majeurs de la démarche. La seconde page du tableau de bord y est "
     "entièrement consacrée.")
figure("capture_dashboard_p2.png", "Page d'analyse des thèmes du tableau de "
       "bord Power BI", largeur_cm=15,
       source="Capture d'écran Power BI Desktop")
para("La lecture de cette page est immédiate. Les seuls thèmes nettement "
     "négatifs sont celui de la livraison (« reçu, jamais, amazon, article ») "
     "et celui des produits défectueux, tandis que les thèmes associés au "
     "loisir — les jeux et les livres — sont les plus positifs. Cette "
     "information est directement actionnable : elle suggère qu'un effort "
     "portant sur la logistique aurait un impact supérieur à celui d'une "
     "action portant sur le produit lui-même.")
para("On observera également que les thèmes « book, read, story, livre » et "
     "« jeu, très, great, fun » associent des mots-clés français et anglais au "
     "sein d'un même thème. Il s'agit de la confirmation visuelle, au niveau du "
     "tableau de bord, que le regroupement multilingue opère bien par le sens "
     "et non par la langue.")
titre_section("5.3.3", "Détection des avis incohérents", niveau=3)
para("Enfin, la confrontation entre la note et le sentiment du texte permet "
     "d'isoler les avis incohérents, pour lesquels la note et le contenu "
     "divergent fortement. Le tableau figurant en bas de la seconde page du "
     "tableau de bord (figure précédente) recense ces cas, dans les deux sens.")
para("Trois exemples illustrent la valeur de cette détection. Un avis noté "
     "quatre étoiles s'ouvre sur « Worst assembly instructions ever ! », pour "
     "un sentiment prédit de 1,23 : la note ne reflète manifestement pas le "
     "contenu. À l'inverse, un avis noté une étoile exprime un texte plutôt "
     "positif, avec un écart de -2,46. Enfin, un avis noté deux étoiles dont le "
     "texte se réduit à la répétition « bon produit 1, bon produit 2, bon "
     "produit 3… » obtient un sentiment de 4,05 : il s'agit vraisemblablement "
     "d'un avis artificiel, que la seule lecture de la note n'aurait jamais "
     "permis de repérer.")
para("Ces situations, invisibles pour une analyse fondée uniquement sur les "
     "notes, ne sont détectables que parce que le NLP fournit un second signal, "
     "indépendant, issu du texte lui-même. Elles constituent des cas d'étude "
     "intéressants tant pour la fiabilité des notes que pour la détection "
     "d'avis douteux.")

titre_section("5.4", "Lecture managériale")
para("Au-delà de la technique, la chaîne développée offre une lecture "
     "managériale de la satisfaction. Elle répond à trois questions "
     "essentielles : les clients sont-ils globalement satisfaits (indicateurs "
     "de sentiment) ; de quoi parlent-ils (thèmes) ; et quels sont les motifs "
     "précis d'insatisfaction (croisement thème – sentiment). En transformant "
     "un texte non structuré en indicateurs pilotables, le projet démontre la "
     "complémentarité du NLP, de l'entrepôt de données et de l'informatique "
     "décisionnelle.")

# ===========================================================================
#  CONCLUSION GÉNÉRALE
# ===========================================================================
titre_section("5.5", "Limites et pistes d'amélioration")
para("La solution développée comporte des limites qu'il importe de mentionner. "
     "La dimension temporelle repose sur des dates simulées, ce qui interdit "
     "toute conclusion réelle sur l'évolution de la satisfaction dans le temps. "
     "L'analyse de sentiment fournit une polarité globale par avis, sans "
     "distinguer la tonalité propre à chaque thème mentionné : un avis à la "
     "fois élogieux sur le produit et critique sur la livraison reçoit un "
     "sentiment moyen unique. Enfin, le volume de données, volontairement "
     "réduit pour ce projet, limite la finesse des thèmes obtenus.")
para("Ces limites tracent naturellement des pistes d'amélioration, développées "
     "dans la conclusion : recours à des données réellement datées, mise en "
     "place d'une analyse de sentiment par aspect, et extension du volume "
     "traité. Elles n'enlèvent rien à la validité de la démonstration, qui "
     "établit la faisabilité et l'intérêt d'une chaîne complète reliant le "
     "texte brut à la décision.")

titre_chapitre("", "Conclusion générale")
para("Ce projet de fin d'année avait pour ambition de concevoir une chaîne "
     "complète transformant des avis clients rédigés en langage naturel en "
     "indicateurs décisionnels. Cet objectif a été atteint : une plateforme "
     "fonctionnelle a été mise en œuvre, de la collecte des avis jusqu'à leur "
     "restitution dans un tableau de bord.")
para("Le projet a permis de mobiliser et d'articuler plusieurs domaines "
     "étudiés durant la formation. Le traitement automatique du langage a "
     "occupé une place centrale, en convertissant le texte en un score de "
     "sentiment et en un ensemble de thèmes. L'analyse de sentiment, validée "
     "par une forte corrélation avec les notes réelles, s'est révélée fiable "
     "sur les deux langues. L'extraction de thèmes a fait émerger des "
     "préoccupations concrètes, tout en confirmant la pertinence des "
     "représentations multilingues. Ces informations enrichies ont ensuite "
     "alimenté un entrepôt de données en étoile, exploité dans un tableau de "
     "bord décisionnel.")
para("Le principal enseignement du projet est que la valeur naît de "
     "l'articulation des briques plutôt que de chacune prise isolément : c'est "
     "la conversion du texte en données structurées qui rend possible "
     "l'analyse décisionnelle et fait émerger des conclusions actionnables, "
     "comme la prépondérance de la livraison parmi les motifs "
     "d'insatisfaction.")
para("Sur le plan pédagogique, ce projet a constitué une occasion de mettre en "
     "pratique et d'articuler des compétences habituellement enseignées de "
     "façon cloisonnée. Il a nécessité de passer de la théorie à "
     "l'implémentation effective, de confronter des choix méthodologiques à la "
     "réalité des données, et de justifier chaque décision technique. Cette "
     "démarche intégrative constitue, au-delà du résultat produit, l'un des "
     "principaux apports du travail réalisé.")
para("Plusieurs perspectives d'amélioration peuvent être envisagées. Le volume "
     "de données pourrait être étendu afin d'affiner les thèmes. Une analyse de "
     "sentiment par aspect permettrait d'associer une polarité à chaque thème "
     "d'un même avis. L'ajout de sources réellement datées ouvrirait la voie à "
     "de véritables analyses de tendance. Enfin, l'industrialisation de la "
     "chaîne, par une automatisation périodique des traitements, constituerait "
     "une étape naturelle vers une solution exploitable en production.")

# ===========================================================================
#  BIBLIOGRAPHIE
# ===========================================================================
titre_chapitre("", "Bibliographie et webographie")
titre_section("", "Ouvrages et articles scientifiques", niveau=3)
refs = [
    "Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. (2019). BERT : "
    "Pre-training of Deep Bidirectional Transformers for Language "
    "Understanding. Proceedings of NAACL-HLT 2019, 4171–4186.",
    "Grootendorst, M. (2022). BERTopic : Neural topic modeling with a "
    "class-based TF-IDF procedure. arXiv:2203.05794.",
    "Inmon, W. H. (2005). Building the Data Warehouse (4ᵉ éd.). Wiley.",
    "Keung, P., Lu, Y., Szarvas, G., & Smith, N. A. (2020). The Multilingual "
    "Amazon Reviews Corpus. Proceedings of EMNLP 2020, 4563–4568.",
    "Kimball, R., & Ross, M. (2013). The Data Warehouse Toolkit : The "
    "Definitive Guide to Dimensional Modeling (3ᵉ éd.). Wiley.",
    "McInnes, L., Healy, J., & Melville, J. (2018). UMAP : Uniform Manifold "
    "Approximation and Projection for Dimension Reduction. arXiv:1802.03426.",
    "Reimers, N., & Gurevych, I. (2019). Sentence-BERT : Sentence Embeddings "
    "using Siamese BERT-Networks. Proceedings of EMNLP-IJCNLP 2019, 3982–3992.",
]
for r in refs:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(r)
    _set_font(run, 11)
titre_section("", "Webographie", niveau=3)
webs = [
    "Hugging Face. (2025). Datasets Hub — Multilingual Amazon Reviews Corpus. "
    "https://huggingface.co/datasets — Consulté le 14 juillet 2026.",
    "Microsoft. (2025). Documentation Power BI. "
    "https://learn.microsoft.com/power-bi — Consulté le 14 juillet 2026.",
    "The PostgreSQL Global Development Group. (2025). PostgreSQL 17 "
    "Documentation. https://www.postgresql.org/docs — Consulté le 14 juillet 2026.",
]
for r in webs:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(r)
    _set_font(run, 11)

# ===========================================================================
#  ANNEXES
# ===========================================================================
titre_chapitre("", "Annexes")
titre_section("", "Annexe A — Extrait du script de création du schéma SQL",
              niveau=3)
para("L'extrait ci-dessous présente la définition de la table de faits et de "
     "la table de pont (langage SQL, PostgreSQL).", taille=11)
code_sql = (
    "CREATE TABLE fait_avis (\n"
    "    id_avis          SERIAL PRIMARY KEY,\n"
    "    review_id_source VARCHAR(50) NOT NULL UNIQUE,\n"
    "    id_date      INTEGER NOT NULL REFERENCES dim_date(id_date),\n"
    "    id_produit   INTEGER NOT NULL REFERENCES dim_produit(id_produit),\n"
    "    id_source    INTEGER NOT NULL REFERENCES dim_source(id_source),\n"
    "    id_client    INTEGER NOT NULL REFERENCES dim_client(id_client),\n"
    "    id_sentiment INTEGER NOT NULL REFERENCES dim_sentiment(id_sentiment),\n"
    "    note              SMALLINT CHECK (note BETWEEN 1 AND 5),\n"
    "    score_sentiment   NUMERIC(4,3),\n"
    "    longueur_texte    INTEGER,\n"
    "    nombre_mots       INTEGER\n"
    ");\n\n"
    "CREATE TABLE bridge_avis_theme (\n"
    "    id_avis  INTEGER REFERENCES fait_avis(id_avis),\n"
    "    id_theme INTEGER REFERENCES dim_theme(id_theme),\n"
    "    poids    NUMERIC(4,3),\n"
    "    PRIMARY KEY (id_avis, id_theme)\n"
    ");"
)
p = doc.add_paragraph()
run = p.add_run(code_sql)
run.font.name = "Consolas"
run.font.size = Pt(9)

titre_section("", "Annexe B — Liste des quinze thèmes extraits", niveau=3)
para("Le tableau suivant recense les quinze thèmes découverts par le NLP, "
     "identifiés par leurs mots-clés principaux.", taille=11)
themes_liste = [
    ["reçu, jamais, amazon, article", "Livraison / non-réception"],
    ["produit, déçu, product, work", "Produit défectueux"],
    ["bracelet, montre, verre, watch", "Montres"],
    ["stars, star, one star, five stars", "Expressions de notation"],
    ["qualité, très, bof, trop", "Qualité perçue"],
    ["size, fit, small, wear", "Taille / vêtements"],
    ["water, peu, eau, très", "Produits liés à l'eau"],
    ["hair, dog, chat, food", "Animaux / soin"],
    ["volume, sound, qualité, plus", "Son / audio"],
    ["phone, charge, très, téléphone", "Téléphonie / charge"],
    ["smell, product, smells, taste", "Odeur / goût"],
    ["light, lights, color, très", "Éclairage / couleur"],
    ["produit, bon, très, bon produit", "Appréciation générale positive"],
    ["jeu, très, great, fun", "Jeux / jouets"],
    ["book, read, story, livre", "Livres / lecture"],
]
tableau(["Mots-clés du thème", "Interprétation"], themes_liste)

# ===========================================================================
#  TABLE DES MATIÈRES (fin)
# ===========================================================================
titre_chapitre("", "Table des matières")
para("La table des matières ci-dessous est générée automatiquement. Après "
     "ouverture du document, la mettre à jour (clic droit puis « Mettre à jour "
     "les champs », option « Mettre à jour toute la table »).",
     italique=True, taille=11)
champ('TOC \\o "1-3" \\h \\z \\u')

doc.save(str(SORTIE))
print("Rapport enregistré :", SORTIE)
print(f"Figures insérées : {compteur['fig']} | Tableaux : {compteur['tab']}")
