-- =====================================================================================
-- cdm.procedure_occurrence : actes  (2 sources réunies)
-- =====================================================================================
DELETE FROM {SCHEMA}.procedure_occurrence;

INSERT INTO {SCHEMA}.procedure_occurrence BY NAME
WITH actes AS (
    -- 1) actes codés en ICD
    SELECT subject_id, hadm_id, NULL::BIGINT AS stay_id,
           target_concept_id AS concept_id, debut, NULL::TIMESTAMP AS fin,
           32821 AS type_concept_id, icd_code AS source_value, source_concept_id
    FROM etl_map.evenements_icd
    WHERE domaine = 'Procedure'

    UNION ALL

    -- 2) actes de réanimation alignés avec Usagi
    SELECT e.subject_id, e.hadm_id, e.stay_id,
           u.target_concept_id, e.starttime, e.endtime,
           32817, CAST(e.itemid AS VARCHAR), 0
    FROM src.procedureevents e
    JOIN etl_map.usagi_cibles u
      ON  u.source_vocabulary_id = 'MIMIC_proc_item'
      AND u.source_code = CAST(e.itemid AS VARCHAR)
)
SELECT
    ROW_NUMBER() OVER (ORDER BY subject_id, debut, source_value) AS procedure_occurrence_id,
    subject_id               AS person_id,
    concept_id               AS procedure_concept_id,
    CAST(debut AS DATE)      AS procedure_date,
    debut                    AS procedure_datetime,
    CAST(fin AS DATE)        AS procedure_end_date,
    fin                      AS procedure_end_datetime,
    type_concept_id          AS procedure_type_concept_id,
    hadm_id                  AS visit_occurrence_id,
    stay_id                  AS visit_detail_id,
    source_value             AS procedure_source_value,
    source_concept_id        AS procedure_source_concept_id
FROM actes;
