-- =====================================================================================
-- cdm.condition_occurrence : diagnostics  (source : etl_map.evenements_icd, domaine Condition)
--
-- - condition_concept_id        : concept standard SNOMED (via "Maps to", vérifié à l'étape 6)
--                                 ou 0 si le code n'a pas pu être aligné (il est quand même gardé)
-- - condition_source_value      : code ICD tel qu'il est dans MIMIC (ex. 5849, N179)
-- - condition_source_concept_id : concept du code ICD lui-même (ICD9CM / ICD10CM)
-- - dates : celles du séjour (MIMIC ne date pas les diagnostics, ils sont codés à la sortie)
-- - condition_type_concept_id   = 32821 "EHR billing record" (codage PMSI-like de fin de séjour)
-- - condition_status_concept_id : seq_num = 1 -> 32902 diagnostic principal,
--                                 sinon       -> 32908 diagnostic secondaire
-- =====================================================================================
DELETE FROM {SCHEMA}.condition_occurrence;

INSERT INTO {SCHEMA}.condition_occurrence BY NAME
SELECT
    ROW_NUMBER() OVER (ORDER BY hadm_id, seq_num, target_concept_id) AS condition_occurrence_id,
    subject_id                                  AS person_id,
    target_concept_id                           AS condition_concept_id,
    CAST(debut AS DATE)                         AS condition_start_date,
    debut                                       AS condition_start_datetime,
    CAST(fin AS DATE)                           AS condition_end_date,
    fin                                         AS condition_end_datetime,
    32821                                       AS condition_type_concept_id,
    CASE WHEN seq_num = 1 THEN 32902 ELSE 32908 END AS condition_status_concept_id,
    CAST(seq_num AS VARCHAR)                    AS condition_status_source_value,
    hadm_id                                     AS visit_occurrence_id,
    icd_code                                    AS condition_source_value,
    source_concept_id                           AS condition_source_concept_id
FROM etl_map.evenements_icd
WHERE domaine = 'Condition';
