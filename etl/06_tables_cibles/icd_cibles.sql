-- =====================================================================================
-- Éclater et vérifier le mapping ICD -> etl_map.icd_cibles
-- =====================================================================================
CREATE OR REPLACE TABLE etl_map.icd_cibles AS

-- 1) "eclate" : nettoyage des colonnes texte + 1 ligne par cible
WITH eclate AS (
    SELECT DISTINCT
        "table" AS src_table,
        TRY_CAST(icd_version AS INTEGER) AS icd_version,
        TRIM(icd_code) AS icd_code,
        vocabulary_id,
        COALESCE(TRY_CAST(NULLIF(TRIM(source_concept_id), '') AS BIGINT), 0) AS source_concept_id,
        COALESCE(TRY_CAST(NULLIF(TRIM(val), '') AS BIGINT), 0) AS cible_brute,
        statut
    FROM etl_map.mapping_icd,
    UNNEST(STRING_SPLIT(COALESCE(NULLIF(TRIM(target_concept_ids), ''), '0'), '|')) AS t(val)
)

-- 2) Vérification de chaque cible contre le vocabulaire
SELECT
    e.src_table,
    e.icd_version,
    e.icd_code,
    e.vocabulary_id,
    e.source_concept_id,
    CASE
        WHEN e.cible_brute = 0 THEN 0
        WHEN c.concept_id IS NOT NULL
             AND c.standard_concept = 'S'
             AND c.invalid_reason IS NULL
            THEN c.concept_id
        ELSE 0
    END AS target_concept_id,
    COALESCE(c.domain_id, 'Condition') AS target_domain_id,
    e.statut
FROM eclate e
LEFT JOIN {SCHEMA}.concept c
    ON c.concept_id = e.cible_brute;
