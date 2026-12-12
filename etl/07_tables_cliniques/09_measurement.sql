-- =====================================================================================
-- cdm.measurement : mesures  (3 sources réunies)
--
-- 1) Biologie (src.labevents) : TOUTES les analyses sont chargées.
--    Les 72 analyses retenues dans Usagi (usagi_03 : créatinine, urée, potassium...) ont
--    un concept LOINC ; les autres gardent 0 mais restent interrogeables par leur itemid.
--    Une partie de la biologie est faite hors séjour (hadm_id vide) -> visit_occurrence_id NULL.
--    type = 32856 "Lab".
-- 2) Diurèse en réanimation (src.outputevents) : seulement les items urinaires retenus
--    dans Usagi (usagi_04 : Foley, Void...), tous alignés vers le LOINC "Urine output".
--    type = 32817 (EHR).
-- 3) Les rares codes ICD de domaine "Measurement" (etl_map.evenements_icd).
-- 4) Poids en réanimation (src.procedureevents.patientweight) -> 3025315 "Body weight",
--    en kg (9529). Une ligne par valeur distincte et par horaire. Il sert au calcul du
--    stade KDIGO par la diurèse (mL/kg/h). type = 32817 (EHR).
--
-- Unité : alignée avec Usagi (usagi_06, vocabulaire UCUM) ; non alignée -> 0,
-- l'unité d'origine reste dans unit_source_value.
-- =====================================================================================
DELETE FROM {SCHEMA}.measurement;

INSERT INTO {SCHEMA}.measurement BY NAME
WITH mesures AS (
    -- 1) biologie
    SELECT l.subject_id, l.hadm_id, NULL::BIGINT AS stay_id,
           COALESCE(u.target_concept_id, 0) AS concept_id,
           l.charttime AS date_heure, 32856 AS type_concept_id,
           l.valuenum AS valeur, l.valueuom AS unite,
           l.ref_range_lower AS borne_basse, l.ref_range_upper AS borne_haute,
           CAST(l.itemid AS VARCHAR) AS source_value, 0 AS source_concept_id,
           l.value AS valeur_source, NULL::INTEGER AS unite_concept_id
    FROM src.labevents l
    LEFT JOIN etl_map.usagi_cibles u          -- LEFT JOIN : toutes les analyses sont gardées
      ON  u.source_vocabulary_id = 'MIMIC_lab_item'
      AND u.source_code = CAST(l.itemid AS VARCHAR)

    UNION ALL

    -- 2) diurèse en réanimation
    SELECT o.subject_id, o.hadm_id, o.stay_id,
           u.target_concept_id, o.charttime, 32817,
           o.value, o.valueuom, NULL, NULL,
           CAST(o.itemid AS VARCHAR), 0, CAST(o.value AS VARCHAR), NULL
    FROM src.outputevents o
    JOIN etl_map.usagi_cibles u               -- JOIN : uniquement les items urinaires d'Usagi
      ON  u.source_vocabulary_id = 'MIMIC_output_item'
      AND u.source_code = CAST(o.itemid AS VARCHAR)

    UNION ALL

    -- 3) codes ICD de domaine Measurement
    SELECT subject_id, hadm_id, NULL, target_concept_id, debut, 32821,
           NULL, NULL, NULL, NULL, icd_code, source_concept_id, NULL, NULL
    FROM etl_map.evenements_icd
    WHERE domaine = 'Measurement'

    UNION ALL

    -- 4) poids en réanimation
    SELECT DISTINCT subject_id, hadm_id, stay_id, 3025315, starttime, 32817,
           patientweight, 'kg', NULL, NULL, 'patientweight', 0,
           CAST(patientweight AS VARCHAR), 9529
    FROM src.procedureevents
    WHERE patientweight IS NOT NULL
)
SELECT
    ROW_NUMBER() OVER (ORDER BY m.subject_id, m.date_heure, m.source_value) AS measurement_id,
    m.subject_id                     AS person_id,
    m.concept_id                     AS measurement_concept_id,
    CAST(m.date_heure AS DATE)       AS measurement_date,
    m.date_heure                     AS measurement_datetime,
    m.type_concept_id                AS measurement_type_concept_id,
    m.valeur                         AS value_as_number,
    COALESCE(m.unite_concept_id, un.target_concept_id, 0) AS unit_concept_id,
    m.borne_basse                    AS range_low,
    m.borne_haute                    AS range_high,
    m.hadm_id                        AS visit_occurrence_id,
    m.stay_id                        AS visit_detail_id,
    m.source_value                   AS measurement_source_value,
    m.source_concept_id              AS measurement_source_concept_id,
    m.unite                          AS unit_source_value,
    m.valeur_source                  AS value_source_value
FROM mesures m
LEFT JOIN etl_map.usagi_cibles un             -- alignement de l'unité (UCUM)
  ON  un.source_vocabulary_id = 'MIMIC_unit'
  AND un.source_code = m.unite;
