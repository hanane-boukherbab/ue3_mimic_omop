-- =====================================================================================
-- cdm.visit_detail : 1 ligne par passage en réanimation  (source : src.icustays)
--
-- Un passage en réanimation est une partie d'un séjour hospitalier : il est rattaché
-- à son séjour par visit_occurrence_id = hadm_id.
-- - visit_detail_id         = stay_id (identifiant MIMIC conservé)
-- - visit_detail_concept_id = 32037 "Intensive Care"
-- - le nom de l'unité (MICU, SICU...) est gardé dans visit_detail_source_value.
-- =====================================================================================
DELETE FROM {SCHEMA}.visit_detail;

INSERT INTO {SCHEMA}.visit_detail BY NAME
SELECT
    stay_id                                   AS visit_detail_id,
    subject_id                                AS person_id,
    32037                                     AS visit_detail_concept_id,
    CAST(intime AS DATE)                      AS visit_detail_start_date,
    intime                                    AS visit_detail_start_datetime,
    CAST(outtime AS DATE)                     AS visit_detail_end_date,
    outtime                                   AS visit_detail_end_datetime,
    32817                                     AS visit_detail_type_concept_id,
    first_careunit                            AS visit_detail_source_value,
    0                                         AS visit_detail_source_concept_id,
    hadm_id                                   AS visit_occurrence_id,
    LAG(stay_id) OVER (PARTITION BY subject_id ORDER BY intime) AS preceding_visit_detail_id
FROM src.icustays;
