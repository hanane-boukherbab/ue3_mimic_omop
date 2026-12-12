-- =====================================================================================
-- Vérifier les mappings Usagi -> etl_map.usagi_cibles
-- Exécuté par creer_cibles.py (étape 6). {SCHEMA} est remplacé par "cdm" avant exécution.
--
-- Entrée : {SCHEMA}.source_to_concept_map (étape 2) + {SCHEMA}.concept (étape 5)
-- Sortie : 1 ligne par (vocabulaire source, code source, concept cible), cible vérifiée ou 0
--
-- Même règle que pour l'ICD et le NDC : une cible doit exister, être standard ('S')
-- et encore valide, sinon on met 0. Les unités (MIMIC_unit) visent le domaine "Unit".
-- Un même code peut avoir plusieurs cibles (ex. médicament à 2 principes actifs :
-- Piperacillin-Tazobactam) -> plusieurs lignes, donc plusieurs lignes OMOP à l'étape 7.
-- =====================================================================================
CREATE OR REPLACE TABLE etl_map.usagi_cibles AS
SELECT DISTINCT
    m.source_vocabulary_id,                        -- MIMIC_lab_item, MIMIC_drug_name, MIMIC_unit...
    m.source_code,                                 -- itemid (en texte), nom du médicament, unité
    m.source_code_description,
    CASE
        WHEN m.target_concept_id = 0 THEN 0        -- Usagi n'a rien proposé
        WHEN c.concept_id IS NOT NULL
             AND c.standard_concept = 'S'
             AND c.invalid_reason IS NULL
            THEN c.concept_id                      -- cible acceptée
        ELSE 0                                     -- cible rejetée
    END AS target_concept_id,
    c.domain_id AS target_domain_id
FROM {SCHEMA}.source_to_concept_map m
LEFT JOIN {SCHEMA}.concept c
    ON c.concept_id = m.target_concept_id
WHERE m.source_vocabulary_id LIKE 'MIMIC_%';
