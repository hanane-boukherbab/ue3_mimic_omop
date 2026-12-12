-- =====================================================================================
-- cdm.drug_exposure : médicaments  (3 sources réunies)
--
-- 1) Prescriptions hospitalières (src.prescriptions). Choix du concept, dans l'ordre :
--      a) le code NDC, s'il a une cible RxNorm vérifiée (etl_map.ndc_cibles) ;
--      b) sinon le NOM du médicament, s'il a été aligné dans Usagi (usagi_01) ;
--      c) sinon 0 (la ligne est gardée, sans concept standard).
--    Un nom Usagi peut viser plusieurs principes actifs (ex. Piperacillin-Tazobactam)
--    -> une ligne par principe actif.
--    type = 32838 "EHR prescription". Voie : PO -> 4132161 Oral, IV -> 4171047 Intravenous.
-- 2) Administrations en réanimation (src.inputevents) : seulement les items retenus dans
--    Usagi (usagi_02 : antibiotiques, diurétiques...). type = 32818 "EHR administration
--    record", voie intraveineuse, quantité = dose administrée.
-- 3) Les rares codes ICD de domaine "Drug" (etl_map.evenements_icd).
--
-- drug_source_value = nom du médicament (prescriptions) ou itemid (réanimation) ;
-- drug_source_concept_id = concept NDC du code source quand il existe.
-- =====================================================================================
DELETE FROM {SCHEMA}.drug_exposure;

INSERT INTO {SCHEMA}.drug_exposure BY NAME
WITH presc AS (
    -- on numérote les prescriptions pour pouvoir leur rattacher une ou plusieurs cibles
    SELECT ROW_NUMBER() OVER () AS rid, p.*
    FROM src.prescriptions p
    WHERE p.starttime IS NOT NULL                  -- une exposition doit avoir une date de début
),
cible_ndc AS (                                     -- a) cible par le code NDC
    SELECT p.rid, n.target_concept_id
    FROM presc p
    JOIN etl_map.ndc_cibles n ON n.ndc = p.ndc
    WHERE n.target_concept_id <> 0
),
cible_nom AS (                                     -- b) cible par le nom (Usagi), si pas de NDC
    SELECT p.rid, u.target_concept_id
    FROM presc p
    JOIN etl_map.usagi_cibles u
      ON  u.source_vocabulary_id = 'MIMIC_drug_name'
      AND u.source_code = p.drug
    WHERE u.target_concept_id <> 0
      AND p.rid NOT IN (SELECT rid FROM cible_ndc)
),
cibles AS (
    SELECT * FROM cible_ndc UNION ALL SELECT * FROM cible_nom
),
medicaments AS (
    -- 1) prescriptions
    SELECT p.subject_id, p.hadm_id, NULL::BIGINT AS stay_id,
           COALESCE(c.target_concept_id, 0)          AS concept_id,
           p.starttime                               AS debut,
           COALESCE(GREATEST(p.stoptime, p.starttime), p.starttime) AS fin,
           32838                                     AS type_concept_id,
           NULL::DECIMAL(18,3)                       AS quantite,
           CASE WHEN p.route IN ('PO', 'PO/NG', 'NG', 'ORAL') THEN 4132161
                WHEN p.route IN ('IV', 'IV DRIP', 'IV BOLUS', 'IVPCA') THEN 4171047
                ELSE 0 END                           AS route_concept_id,
           p.route                                   AS route_source_value,
           p.drug                                    AS source_value,
           COALESCE(ndc.concept_id, 0)               AS source_concept_id,
           p.dose_unit_rx                            AS unite,
           TRIM(CONCAT_WS(' ', p.dose_val_rx, p.dose_unit_rx)) AS sig
    FROM presc p
    LEFT JOIN cibles c USING (rid)
    LEFT JOIN {SCHEMA}.concept ndc                   -- concept du code NDC lui-même
      ON ndc.vocabulary_id = 'NDC' AND ndc.concept_code = p.ndc

    UNION ALL

    -- 2) administrations en réanimation
    SELECT e.subject_id, e.hadm_id, e.stay_id,
           u.target_concept_id, e.starttime, COALESCE(e.endtime, e.starttime),
           32818, CAST(e.amount AS DECIMAL(18,3)),
           4171047, 'IV',
           CAST(e.itemid AS VARCHAR), 0, e.amountuom, NULL
    FROM src.inputevents e
    JOIN etl_map.usagi_cibles u
      ON  u.source_vocabulary_id = 'MIMIC_input_item'
      AND u.source_code = CAST(e.itemid AS VARCHAR)

    UNION ALL

    -- 3) codes ICD de domaine Drug
    SELECT subject_id, hadm_id, NULL, target_concept_id, debut, debut,
           32821, NULL, 0, NULL, icd_code, source_concept_id, NULL, NULL
    FROM etl_map.evenements_icd
    WHERE domaine = 'Drug'
)
SELECT
    ROW_NUMBER() OVER (ORDER BY subject_id, debut, source_value) AS drug_exposure_id,
    subject_id               AS person_id,
    concept_id               AS drug_concept_id,
    CAST(debut AS DATE)      AS drug_exposure_start_date,
    debut                    AS drug_exposure_start_datetime,
    CAST(fin AS DATE)        AS drug_exposure_end_date,
    fin                      AS drug_exposure_end_datetime,
    type_concept_id          AS drug_type_concept_id,
    quantite                 AS quantity,
    sig,
    route_concept_id,
    route_source_value,
    hadm_id                  AS visit_occurrence_id,
    stay_id                  AS visit_detail_id,
    source_value             AS drug_source_value,
    source_concept_id        AS drug_source_concept_id,
    unite                    AS dose_unit_source_value
FROM medicaments;
