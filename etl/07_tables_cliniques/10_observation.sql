-- =====================================================================================
-- cdm.observation : faits cliniques qui ne sont ni une maladie, ni un acte, ni une mesure
-- (source : etl_map.evenements_icd, domaine Observation)
--
-- Ce sont surtout des codes ICD "V" / "Z" : antécédents, statut (ex. porteur d'une
-- fistule de dialyse), facteurs de risque. Le vocabulaire OMOP les classe en Observation,
-- donc ils vont ici et non dans condition_occurrence.
-- Dates = début du séjour ; type = 32821 (EHR billing record).
-- =====================================================================================
DELETE FROM {SCHEMA}.observation;

INSERT INTO {SCHEMA}.observation BY NAME
SELECT
    ROW_NUMBER() OVER (ORDER BY hadm_id, seq_num, target_concept_id) AS observation_id,
    subject_id                  AS person_id,
    target_concept_id           AS observation_concept_id,
    CAST(debut AS DATE)         AS observation_date,
    debut                       AS observation_datetime,
    32821                       AS observation_type_concept_id,
    hadm_id                     AS visit_occurrence_id,
    icd_code                    AS observation_source_value,
    source_concept_id           AS observation_source_concept_id
FROM etl_map.evenements_icd
WHERE domaine = 'Observation';
