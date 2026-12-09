-- ===========================================================================
-- PFA - Création du Data Warehouse d'analyse d'avis clients
-- SGBD : PostgreSQL
-- Modèle : SCHÉMA EN ÉTOILE
--   - 1 table de faits : fait_avis (grain = 1 avis)
--   - dimensions       : dim_date, dim_produit, dim_source, dim_client,
--                        dim_sentiment, dim_theme
--   - 1 table de pont  : bridge_avis_theme (relation avis <-> thème, N..N)
--
-- PRÉREQUIS : créer d'abord la base, puis exécuter ce script dessus :
--   CREATE DATABASE pfa_avis;
--   \c pfa_avis
--   \i sql/01_creation_dw.sql
--
-- CHOIX DE MODÉLISATION (à défendre en soutenance) :
--   * Clés de substitution (SERIAL) pour chaque dimension : la table de faits
--     référence des entiers courts, indépendants des identifiants "métier"
--     (product_id, reviewer_id) qui sont des chaînes. C'est la bonne pratique
--     en entrepôt de données (jointures rapides, indépendance vis-à-vis de la
--     source).
--   * On conserve aussi l'identifiant source (ex: product_id_source) dans la
--     dimension, pour la traçabilité et pour l'ETL.
-- ===========================================================================

-- On supprime dans l'ordre inverse des dépendances (pour pouvoir relancer).
DROP TABLE IF EXISTS bridge_avis_theme CASCADE;
DROP TABLE IF EXISTS fait_avis        CASCADE;
DROP TABLE IF EXISTS dim_date         CASCADE;
DROP TABLE IF EXISTS dim_produit      CASCADE;
DROP TABLE IF EXISTS dim_source       CASCADE;
DROP TABLE IF EXISTS dim_client       CASCADE;
DROP TABLE IF EXISTS dim_sentiment    CASCADE;
DROP TABLE IF EXISTS dim_theme        CASCADE;


-- ===========================================================================
-- DIMENSIONS
-- ===========================================================================

-- --- Dimension DATE --------------------------------------------------------
-- Clé "intelligente" au format AAAAMMJJ (ex: 20190312). Pratique et lisible.
-- NB : le dataset MARC ne fournit pas de date par avis ; les dates sont
--      générées de façon réaliste à l'ETL (période de collecte 2015-2019).
CREATE TABLE dim_date (
    id_date       INTEGER     PRIMARY KEY,   -- AAAAMMJJ
    date_complete DATE        NOT NULL,
    jour          SMALLINT    NOT NULL,      -- 1..31
    mois          SMALLINT    NOT NULL,      -- 1..12
    nom_mois      VARCHAR(15) NOT NULL,      -- janvier, février, ...
    trimestre     SMALLINT    NOT NULL,      -- 1..4
    annee         SMALLINT    NOT NULL,
    jour_semaine  VARCHAR(15) NOT NULL       -- lundi, mardi, ...
);

-- --- Dimension PRODUIT -----------------------------------------------------
CREATE TABLE dim_produit (
    id_produit         SERIAL      PRIMARY KEY,
    product_id_source  VARCHAR(50) NOT NULL UNIQUE,  -- identifiant Amazon
    categorie_produit  VARCHAR(60) NOT NULL          -- home, wireless, toy, ...
);

-- --- Dimension SOURCE ------------------------------------------------------
-- Origine de l'avis : la plateforme et la langue (utile pour filtrer FR/EN).
CREATE TABLE dim_source (
    id_source   SERIAL      PRIMARY KEY,
    plateforme  VARCHAR(30) NOT NULL,        -- 'Amazon'
    code_langue CHAR(2)     NOT NULL,         -- 'fr' / 'en'
    langue      VARCHAR(15) NOT NULL,         -- 'français' / 'anglais'
    UNIQUE (plateforme, code_langue)
);

-- --- Dimension CLIENT ------------------------------------------------------
-- Client anonymisé (identifiant fourni par Amazon, déjà anonyme).
CREATE TABLE dim_client (
    id_client          SERIAL      PRIMARY KEY,
    reviewer_id_source VARCHAR(50) NOT NULL UNIQUE
);

-- --- Dimension SENTIMENT ---------------------------------------------------
-- Petite dimension de qualification : négatif / neutre / positif.
CREATE TABLE dim_sentiment (
    id_sentiment SERIAL      PRIMARY KEY,
    categorie    VARCHAR(10) NOT NULL UNIQUE  -- 'négatif','neutre','positif'
);

-- --- Dimension THÈME -------------------------------------------------------
-- Thèmes découverts par le NLP (BERTopic). id_theme = identifiant du thème.
CREATE TABLE dim_theme (
    id_theme    INTEGER       PRIMARY KEY,    -- id du thème issu de BERTopic
    label_theme VARCHAR(120)  NOT NULL,       -- nom lisible (mots-clés)
    mots_cles   VARCHAR(255)                  -- top mots-clés du thème
);


-- ===========================================================================
-- TABLE DE FAITS
-- Grain : UN avis = UNE ligne.
-- Mesures : note, score_sentiment, sentiment_etoiles, longueur_texte, nombre_mots
-- ===========================================================================
CREATE TABLE fait_avis (
    id_avis          SERIAL      PRIMARY KEY,
    review_id_source VARCHAR(50) NOT NULL UNIQUE,  -- traçabilité vers la source

    -- Clés étrangères vers les dimensions
    id_date      INTEGER NOT NULL REFERENCES dim_date(id_date),
    id_produit   INTEGER NOT NULL REFERENCES dim_produit(id_produit),
    id_source    INTEGER NOT NULL REFERENCES dim_source(id_source),
    id_client    INTEGER NOT NULL REFERENCES dim_client(id_client),
    id_sentiment INTEGER NOT NULL REFERENCES dim_sentiment(id_sentiment),

    -- Mesures
    note              SMALLINT NOT NULL CHECK (note BETWEEN 1 AND 5), -- note client 1..5
    score_sentiment   NUMERIC(4,3),       -- polarité du texte, entre -1 et +1
    sentiment_etoiles NUMERIC(4,3),       -- étoiles prédites par le NLP (1..5)
    longueur_texte    INTEGER,            -- nb de caractères
    nombre_mots       INTEGER,            -- nb de mots

    -- On garde le texte nettoyé (facultatif, pratique pour l'exploration BI).
    texte_nettoye     TEXT
);


-- ===========================================================================
-- TABLE DE PONT (relation plusieurs-à-plusieurs avis <-> thème)
-- Un avis peut traiter plusieurs thèmes ; un thème concerne plusieurs avis.
-- 'poids' = force d'appartenance de l'avis au thème (donnée par le NLP).
-- ===========================================================================
CREATE TABLE bridge_avis_theme (
    id_avis  INTEGER NOT NULL REFERENCES fait_avis(id_avis),
    id_theme INTEGER NOT NULL REFERENCES dim_theme(id_theme),
    poids    NUMERIC(4,3),
    PRIMARY KEY (id_avis, id_theme)   -- clé composite : un lien unique par couple
);


-- ===========================================================================
-- INDEX sur les clés étrangères de la table de faits
-- -> accélère les jointures dimension/faits utilisées par Power BI.
-- ===========================================================================
CREATE INDEX idx_fait_date      ON fait_avis(id_date);
CREATE INDEX idx_fait_produit   ON fait_avis(id_produit);
CREATE INDEX idx_fait_source    ON fait_avis(id_source);
CREATE INDEX idx_fait_client    ON fait_avis(id_client);
CREATE INDEX idx_fait_sentiment ON fait_avis(id_sentiment);
CREATE INDEX idx_bridge_theme   ON bridge_avis_theme(id_theme);
