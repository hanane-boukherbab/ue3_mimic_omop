-- =====================================================================================
-- Vérifier le mapping NDC -> etl_map.ndc_cibles
-- Exécuté par creer_cibles.py (étape 6). {SCHEMA} est remplacé par "cdm" avant exécution.
--
-- Entrée : etl_map.mapping_ndc (CSV brut, tout en texte) + {SCHEMA}.concept (vocabulaire)
-- Sortie : 1 ligne par code NDC (médicament), avec une cible vérifiée ou 0
--
-- target_concept_id vide -> 0 ; cible non standard ou invalide dans cdm.concept -> 0.
-- (Contrairement à l'ICD, il n'y a qu'une seule cible par NDC : pas besoin d'UNNEST.)
-- =====================================================================================
CREATE OR REPLACE TABLE etl_map.ndc_cibles AS

-- 1) "net" : nettoyage des colonnes texte
WITH net AS (
    SELECT DISTINCT                                   -- DISTINCT : supprime les doublons éventuels
        TRIM(ndc) AS ndc,                             -- code NDC (texte : garde les zéros en tête)
        drug,                                         -- libellé du médicament dans MIMIC
        -- cible proposée convertie en nombre ; vide ou non numérique -> 0
        COALESCE(TRY_CAST(NULLIF(TRIM(target_concept_id), '') AS BIGINT), 0) AS cible_brute,
        statut                                        -- statut du mapping (repris tel quel du CSV)
    FROM etl_map.mapping_ndc
)

-- 2) Vérification de chaque cible contre le vocabulaire
SELECT
    n.ndc,
    n.drug,
    CASE
        WHEN n.cible_brute = 0 THEN 0                       -- pas de cible proposée
        WHEN c.concept_id IS NOT NULL                       -- le concept existe
             AND c.standard_concept = 'S'                   -- il est standard
             AND c.invalid_reason IS NULL                   -- il est encore valide
            THEN c.concept_id                               -- -> cible acceptée
        ELSE 0                                              -- sinon -> rejetée
    END AS target_concept_id,
    -- Domaine OMOP de la cible ; par défaut 'Drug' (-> table drug_exposure)
    COALESCE(c.domain_id, 'Drug') AS target_domain_id,
    n.statut
FROM net n
-- LEFT JOIN : on garde tous les NDC, même si la cible n'existe pas dans concept
LEFT JOIN {SCHEMA}.concept c
    ON c.concept_id = n.cible_brute;
