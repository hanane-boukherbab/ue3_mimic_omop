-- =====================================================================================
-- Vérifier les mappings Usagi -> etl_map.usagi_cibles
-- =====================================================================================
CREATE OR REPLACE TABLE etl_map.usagi_cibles AS
SELECT DISTINCT
    m.source_vocabulary_id,
    m.source_code,
    m.source_code_description,
    CASE
        WHEN m.target_concept_id = 0 THEN 0
        WHEN c.concept_id IS NOT NULL
             AND c.standard_concept = 'S'
             AND c.invalid_reason IS NULL
            THEN c.concept_id
        ELSE 0
    END AS target_concept_id,
    c.domain_id AS target_domain_id
FROM {SCHEMA}.source_to_concept_map m
LEFT JOIN {SCHEMA}.concept c
    ON c.concept_id = m.target_concept_id
WHERE m.source_vocabulary_id LIKE 'MIMIC_%';
