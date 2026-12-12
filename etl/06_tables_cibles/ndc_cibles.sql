-- =====================================================================================
-- Vérifier le mapping NDC -> etl_map.ndc_cibles
-- =====================================================================================
CREATE OR REPLACE TABLE etl_map.ndc_cibles AS

-- 1) "net" : nettoyage des colonnes texte
WITH net AS (
    SELECT DISTINCT
        TRIM(ndc) AS ndc,
        drug,
        COALESCE(TRY_CAST(NULLIF(TRIM(target_concept_id), '') AS BIGINT), 0) AS cible_brute,
        statut
    FROM etl_map.mapping_ndc
)

-- 2) Vérification de chaque cible contre le vocabulaire
SELECT
    n.ndc,
    n.drug,
    CASE
        WHEN n.cible_brute = 0 THEN 0
        WHEN c.concept_id IS NOT NULL
             AND c.standard_concept = 'S'
             AND c.invalid_reason IS NULL
            THEN c.concept_id
        ELSE 0
    END AS target_concept_id,
    COALESCE(c.domain_id, 'Drug') AS target_domain_id,
    n.statut
FROM net n
LEFT JOIN {SCHEMA}.concept c
    ON c.concept_id = n.cible_brute;
