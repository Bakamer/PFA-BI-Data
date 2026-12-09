# Guide Power BI — Dashboard d'analyse des avis

Ce guide explique comment connecter Power BI Desktop au Data Warehouse
PostgreSQL et construire le dashboard. À faire **après** l'ETL (données chargées).

## 1. Connexion à PostgreSQL

1. Ouvrir **Power BI Desktop**.
2. *Accueil → Obtenir les données → Base de données PostgreSQL*.
   - Serveur : `localhost`
   - Base de données : `pfa_avis`
   - Mode : **Importer** (recommandé pour un dashboard académique).
3. S'authentifier (utilisateur `postgres` + mot de passe).
   > Si Power BI demande le connecteur **Npgsql**, l'installer (lien proposé
   > automatiquement), puis relancer Power BI.

## 2. Tables à importer

Importer les tables du schéma en étoile :
`fait_avis`, `dim_date`, `dim_produit`, `dim_source`, `dim_sentiment`,
`dim_theme`, `bridge_avis_theme`.

## 3. Modèle de données (vue *Modèle*)

Power BI détecte souvent les relations automatiquement (grâce aux clés
étrangères). Vérifier / créer les relations **1..\*** :

```
dim_date(id_date)        1 ── *  fait_avis(id_date)
dim_produit(id_produit)  1 ── *  fait_avis(id_produit)
dim_source(id_source)    1 ── *  fait_avis(id_source)
dim_client(id_client)    1 ── *  fait_avis(id_client)
dim_sentiment(id_sent.)  1 ── *  fait_avis(id_sentiment)

-- Relation plusieurs-à-plusieurs via la table de pont :
fait_avis(id_avis)       1 ── *  bridge_avis_theme(id_avis)
dim_theme(id_theme)      1 ── *  bridge_avis_theme(id_theme)
```

Puis : sélectionner `dim_date` → *Outils de table → Marquer comme table de
dates* (colonne `date_complete`). Cela active la hiérarchie temporelle.

## 4. Mesures DAX utiles

```DAX
Nb avis        = COUNTROWS(fait_avis)
Note moyenne   = AVERAGE(fait_avis[note])
Sentiment moyen= AVERAGE(fait_avis[score_sentiment])
% positifs     =
    DIVIDE(
        CALCULATE(COUNTROWS(fait_avis), dim_sentiment[categorie] = "positif"),
        COUNTROWS(fait_avis)
    )
```

## 5. Visuels suggérés (1 page synthèse + 1 page thèmes)

**Page 1 — Vue d'ensemble**
- 3 **cartes KPI** : `Nb avis`, `Note moyenne`, `% positifs`.
- **Histogramme** : `Note moyenne` par `categorie_produit`.
- **Courbe** : `Sentiment moyen` par `annee` / `nom_mois` (axe = dim_date).
- **Camembert** : répartition par `dim_sentiment[categorie]`.
- **Segment (slicer)** : `dim_source[langue]` (FR / EN).

**Page 2 — Analyse des thèmes (NLP)**
- **Graphique à barres** : nombre d'avis par `dim_theme[label_theme]`
  (passe par la table de pont).
- **Barres** : `Sentiment moyen` par thème → fait ressortir les thèmes
  les plus négatifs (sujets d'insatisfaction).
- **Table** : avis incohérents (note élevée mais sentiment négatif) —
  s'appuie sur la vue `v_ecart_note_sentiment`.

## 6. Idée d'analyse à mettre en avant en soutenance

Le croisement **note client ↔ sentiment du texte** (rendu possible par le NLP)
permet de repérer les avis trompeurs et de mesurer l'insatisfaction réelle,
au-delà de la simple note. C'est la valeur ajoutée de la chaîne NLP → DW → BI.
