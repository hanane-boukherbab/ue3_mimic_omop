-- =====================================================================================
-- cdm.person : 1 ligne par patient  (source : src.patients + src.admissions)
--
-- - person_id      = subject_id (identifiant MIMIC conservé)
-- - year_of_birth  = anchor_year - anchor_age. MIMIC ne donne pas la date de naissance ;
--                    anchor_age est l'âge du patient l'année anchor_year (années décalées
--                    pour l'anonymisation, d'où des dates en 2100-2200).
-- - genre          : M / F -> concepts standard du vocabulaire "Gender"
-- - race / ethnie  : MIMIC les mélange dans une seule colonne (admissions.race).
--                    On prend la valeur du DERNIER séjour du patient, puis :
--                      * race     -> vocabulaire "Race" (White, Black, Asian...) ;
--                      * ethnie   -> vocabulaire "Ethnicity" (Hispanic or Latino ou non).
--                    Valeurs inexploitables (UNKNOWN, OTHER, PORTUGUESE, refus...) -> 0.
--   Ces correspondances sont faites en dur ici (petites listes fermées) plutôt qu'avec Usagi.
-- =====================================================================================
DELETE FROM {SCHEMA}.person;

INSERT INTO {SCHEMA}.person BY NAME
WITH derniere_race AS (
    -- race déclarée lors du séjour le plus récent de chaque patient
    SELECT subject_id, race
    FROM src.admissions
    QUALIFY ROW_NUMBER() OVER (PARTITION BY subject_id ORDER BY admittime DESC) = 1
)
SELECT
    p.subject_id                          AS person_id,
    CASE p.gender WHEN 'M' THEN 8507      -- MALE
                  WHEN 'F' THEN 8532      -- FEMALE
                  ELSE 0 END              AS gender_concept_id,
    p.anchor_year - p.anchor_age          AS year_of_birth,
    CASE
        WHEN r.race LIKE 'WHITE%'                     THEN 8527   -- White
        WHEN r.race LIKE 'BLACK%'                     THEN 8516   -- Black or African American
        WHEN r.race LIKE 'ASIAN%'                     THEN 8515   -- Asian
        WHEN r.race LIKE 'AMERICAN INDIAN%'           THEN 8657   -- American Indian or Alaska Native
        WHEN r.race LIKE 'NATIVE HAWAIIAN%'           THEN 8557   -- Native Hawaiian or Other Pacific Islander
        ELSE 0
    END                                   AS race_concept_id,
    CASE
        WHEN r.race LIKE 'HISPANIC%'                  THEN 38003563  -- Hispanic or Latino
        WHEN r.race IN ('UNKNOWN', 'UNABLE TO OBTAIN', 'PATIENT DECLINED TO ANSWER', 'OTHER')
             OR r.race IS NULL                        THEN 0
        ELSE 38003564                                                -- Not Hispanic or Latino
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
