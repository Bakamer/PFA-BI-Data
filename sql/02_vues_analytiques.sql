-- ===========================================================================
-- PFA - Vues analytiques pour faciliter l'analyse et le dashboard Power BI
-- À exécuter APRÈS le chargement des données (ETL).
--
-- Remarque : pour Power BI, la bonne pratique est d'importer directement les
-- tables du schéma en étoile (Power BI gère alors les relations). Ces vues sont
-- des aides pratiques pour des requêtes rapides et pour la soutenance.
-- ===========================================================================

-- --- Vue dénormalisée : un avis avec tous ses attributs de dimension --------
-- Pratique pour explorer les données sans écrire de jointures à chaque fois.
CREATE OR REPLACE VIEW v_avis_complet AS
SELECT
    f.id_avis,
    f.note,
    f.score_sentiment,
    f.sentiment_etoiles,
    f.longueur_texte,
    f.nombre_mots,
    sent.categorie        AS sentiment,
    d.date_complete,
    d.annee,
    d.trimestre,
    d.nom_mois,
    p.categorie_produit,
    src.langue,
    f.texte_nettoye
FROM fait_avis f
JOIN dim_sentiment sent ON sent.id_sentiment = f.id_sentiment
JOIN dim_date      d    ON d.id_date         = f.id_date
JOIN dim_produit   p    ON p.id_produit      = f.id_produit
JOIN dim_source    src  ON src.id_source     = f.id_source;


-- --- Satisfaction par catégorie de produit ---------------------------------
-- Note moyenne et score de sentiment moyen, par catégorie.
CREATE OR REPLACE VIEW v_satisfaction_categorie AS
SELECT
    p.categorie_produit,
    COUNT(*)                         AS nb_avis,
    ROUND(AVG(f.note), 2)            AS note_moyenne,
    ROUND(AVG(f.score_sentiment), 3) AS sentiment_moyen
FROM fait_avis f
JOIN dim_produit p ON p.id_produit = f.id_produit
GROUP BY p.categorie_produit
ORDER BY note_moyenne DESC;


-- --- Sentiment moyen par thème ---------------------------------------------
-- Utilise la table de pont : un avis peut compter dans plusieurs thèmes.
-- Permet de répondre à "de quoi se plaignent / se réjouissent les clients ?".
CREATE OR REPLACE VIEW v_sentiment_par_theme AS
SELECT
    t.id_theme,
    t.label_theme,
    COUNT(*)                         AS nb_avis,
    ROUND(AVG(f.note), 2)            AS note_moyenne,
    ROUND(AVG(f.score_sentiment), 3) AS sentiment_moyen
FROM bridge_avis_theme b
JOIN fait_avis f  ON f.id_avis  = b.id_avis
JOIN dim_theme t  ON t.id_theme = b.id_theme
GROUP BY t.id_theme, t.label_theme
ORDER BY sentiment_moyen ASC;   -- les thèmes les plus négatifs en premier


-- --- Écarts entre la note du client et le sentiment du texte ----------------
-- Détecte les avis "incohérents" : 5 étoiles mais texte négatif, ou l'inverse.
-- C'est une analyse à forte valeur ajoutée rendue possible par le NLP.
CREATE OR REPLACE VIEW v_ecart_note_sentiment AS
SELECT
    f.id_avis,
    f.note,
    f.sentiment_etoiles,
    ROUND(f.note - f.sentiment_etoiles, 2) AS ecart,
    src.langue,
    p.categorie_produit,
    f.texte_nettoye
FROM fait_avis f
JOIN dim_source  src ON src.id_source  = f.id_source
JOIN dim_produit p   ON p.id_produit   = f.id_produit
WHERE ABS(f.note - f.sentiment_etoiles) >= 2   -- écart marqué
ORDER BY ABS(f.note - f.sentiment_etoiles) DESC;
