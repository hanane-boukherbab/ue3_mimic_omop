-- =====================================================================================
-- cdm.cdm_source : fiche d'identité de l'entrepôt (1 ligne)
-- Lue par les outils OHDSI (Achilles, Data Quality Dashboard, Atlas).
-- =====================================================================================
DELETE FROM {SCHEMA}.cdm_source;

INSERT INTO {SCHEMA}.cdm_source BY NAME
SELECT
    'MIMIC-IV demo 2.2 - mini-entrepot OMOP'                   AS cdm_source_name,
    'MIMIC_DEMO_OMOP'                                          AS cdm_source_abbreviation,
    'Mini projet UE Entrepots'                                 AS cdm_holder,
    'MIMIC-IV Clinical Database Demo v2.2 (100 patients), '
    || 'theme : medicaments nephrotoxiques et insuffisance renale aigue'
                                                               AS source_description,
    'https://physionet.org/content/mimic-iv-demo/2.2/'         AS source_documentation_reference,
    DATE '2023-01-06'                                          AS source_release_date,
    current_date                                               AS cdm_release_date,
    'v5.4'                                                     AS cdm_version,
    -- 756265 = "OMOP CDM Version 5.4" ; 0 si ce concept n'est pas dans le vocabulaire chargé
    COALESCE((SELECT concept_id FROM {SCHEMA}.concept WHERE concept_id = 756265), 0)
                                                               AS cdm_version_concept_id,
    COALESCE((SELECT vocabulary_version FROM {SCHEMA}.vocabulary WHERE vocabulary_id = 'None'),
             'inconnue')                                       AS vocabulary_version;
