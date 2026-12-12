-- =====================================================================================
-- cdm.person : 1 ligne par patient  (source : src.patients + src.admissions)
-- =====================================================================================
DELETE FROM {SCHEMA}.person;

INSERT INTO {SCHEMA}.person BY NAME
WITH derniere_race AS (
    SELECT subject_id, race
    FROM src.admissions
    QUALIFY ROW_NUMBER() OVER (PARTITION BY subject_id ORDER BY admittime DESC) = 1
)
SELECT
    p.subject_id                          AS person_id,
    CASE p.gender WHEN 'M' THEN 8507
                  WHEN 'F' THEN 8532
                  ELSE 0 END              AS gender_concept_id,
    p.anchor_year - p.anchor_age          AS year_of_birth,
    CASE
        WHEN r.race LIKE 'WHITE%'                     THEN 8527
        WHEN r.race LIKE 'BLACK%'                     THEN 8516
        WHEN r.race LIKE 'ASIAN%'                     THEN 8515
        WHEN r.race LIKE 'AMERICAN INDIAN%'           THEN 8657
        WHEN r.race LIKE 'NATIVE HAWAIIAN%'           THEN 8557
        ELSE 0
    END                                   AS race_concept_id,
    CASE
        WHEN r.race LIKE 'HISPANIC%'                  THEN 38003563
        WHEN r.race IN ('UNKNOWN', 'UNABLE TO OBTAIN', 'PATIENT DECLINED TO ANSWER', 'OTHER')
             OR r.race IS NULL                        THEN 0
        ELSE 38003564
    END                                   AS ethnicity_concept_id,
    CAST(p.subject_id AS VARCHAR)         AS person_source_value,
    p.gender                              AS gender_source_value,
    0                                     AS gender_source_concept_id,
    r.race                                AS race_source_value,
    0                                     AS race_source_concept_id,
    r.race                                AS ethnicity_source_value,
    0                                     AS ethnicity_source_concept_id
FROM src.patients p
LEFT JOIN derniere_race r USING (subject_id);
