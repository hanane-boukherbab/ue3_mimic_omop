-- =====================================================================================
-- cdm.observation_period : période pendant laquelle on "voit" chaque patient
--
-- Une seule période par patient : de la première à la dernière date connue, toutes
-- sources confondues (séjours, biologie, y compris la biologie hors séjour).
-- C'est la règle la plus simple ; les requêtes OMOP (cohortes) exigent que chaque
-- événement tombe dans une période d'observation.
-- period_type_concept_id = 32817 (EHR).
-- =====================================================================================
DELETE FROM {SCHEMA}.observation_period;

INSERT INTO {SCHEMA}.observation_period BY NAME
WITH dates AS (
    SELECT subject_id, admittime AS d FROM src.admissions
    UNION ALL SELECT subject_id, dischtime FROM src.admissions
    UNION ALL SELECT subject_id, charttime FROM src.labevents
    UNION ALL SELECT subject_id, starttime FROM src.prescriptions
    UNION ALL SELECT subject_id, starttime FROM src.inputevents
    UNION ALL SELECT subject_id, charttime FROM src.outputevents
)
SELECT
    ROW_NUMBER() OVER (ORDER BY subject_id) AS observation_period_id,
    subject_id                              AS person_id,
    CAST(min(d) AS DATE)                    AS observation_period_start_date,
    CAST(max(d) AS DATE)                    AS observation_period_end_date,
    32817                                   AS period_type_concept_id
FROM dates
WHERE d IS NOT NULL
GROUP BY subject_id;
