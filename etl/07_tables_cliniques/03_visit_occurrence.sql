-- =====================================================================================
-- cdm.visit_occurrence : 1 ligne par séjour hospitalier  (source : src.admissions)
-- =====================================================================================
DELETE FROM {SCHEMA}.visit_occurrence;

INSERT INTO {SCHEMA}.visit_occurrence BY NAME
SELECT
    hadm_id                                        AS visit_occurrence_id,
    subject_id                                     AS person_id,
    CASE WHEN edregtime IS NOT NULL THEN 262 ELSE 9201 END AS visit_concept_id,
    CAST(admittime AS DATE)                        AS visit_start_date,
    admittime                                      AS visit_start_datetime,
    CAST(dischtime AS DATE)                        AS visit_end_date,
    dischtime                                      AS visit_end_datetime,
    32817                                          AS visit_type_concept_id,
    admission_type                                 AS visit_source_value,
    0                                              AS visit_source_concept_id,
    0                                              AS admitted_from_concept_id,
    admission_location                             AS admitted_from_source_value,
    0                                              AS discharged_to_concept_id,
    discharge_location                             AS discharged_to_source_value,
    LAG(hadm_id) OVER (PARTITION BY subject_id ORDER BY admittime)
                                                   AS preceding_visit_occurrence_id
FROM src.admissions;
