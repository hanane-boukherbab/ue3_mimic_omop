-- =====================================================================================
-- cdm.death : 1 ligne par patient décédé  (source : src.patients + src.admissions)
--
-- - date : patients.dod (date de décès, hôpital ou registre d'état civil)
-- - heure : admissions.deathtime quand le décès a eu lieu à l'hôpital
-- - death_type_concept_id = 32817 (EHR) ; la cause n'est pas connue dans MIMIC.
-- =====================================================================================
DELETE FROM {SCHEMA}.death;

INSERT INTO {SCHEMA}.death BY NAME
WITH deces_hopital AS (
    SELECT subject_id, min(deathtime) AS deathtime
    FROM src.admissions
    WHERE deathtime IS NOT NULL
    GROUP BY subject_id
)
SELECT
    p.subject_id                                         AS person_id,
    COALESCE(CAST(p.dod AS DATE), CAST(h.deathtime AS DATE)) AS death_date,
    h.deathtime                                          AS death_datetime,
    32817                                                AS death_type_concept_id
FROM src.patients p
LEFT JOIN deces_hopital h USING (subject_id)
WHERE p.dod IS NOT NULL OR h.deathtime IS NOT NULL;
