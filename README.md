# PFA — Plateforme d'analyse d'avis clients

Projet de fin d'année (cycle ingénieur Data Analyst / BI).
Pipeline complet : **collecte → nettoyage → NLP → Data Warehouse → Power BI**.

L'idée clé : le NLP transforme le texte brut des avis en données structurées
(score de sentiment, thèmes, note), et ce sont ces données enrichies qui
alimentent l'entrepôt en étoile, exploité ensuite dans Power BI.

## Dataset

**Multilingual Amazon Reviews Corpus (MARC)** — avis Amazon en français et en
anglais, notés de 1 à 5, avec catégorie de produit. On en charge un échantillon.

## Pipeline / Schéma

```
avis bruts  →  texte nettoyé  →  + sentiment + thèmes  →  DW étoile  →  dashboard
 (data/raw)   (data/processed)        (NLP)              (PostgreSQL)   (Power BI)
```

## Structure

```
data/raw/        avis bruts téléchargés
data/processed/  avis nettoyés + enrichis (sentiment, thèmes)
notebooks/       exploration Jupyter
src/             scripts Python (collecte, nettoyage, nlp, etl)
sql/             scripts SQL de création du Data Warehouse
requirements.txt dépendances Python
```

## Installation

```bash
# 1. (recommandé) créer un environnement virtuel
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell

# 2. installer les dépendances
pip install -r requirements.txt

# 3. télécharger les modèles spaCy (français + anglais)
python -m spacy download fr_core_news_md
python -m spacy download en_core_web_md
```

## Configuration base de données

Copier `.env.example` en `.env` et renseigner les identifiants PostgreSQL.

## Ordre d'exécution des scripts

```bash
python src/01_collecte.py      # télécharge l'échantillon d'avis -> data/raw
python src/02_nettoyage.py     # nettoie le texte               -> data/processed
python src/03_sentiment.py     # ajoute le score de sentiment
python src/04_themes.py        # extrait les thèmes (BERTopic)
python src/05_etl.py           # charge le tout dans PostgreSQL
```
