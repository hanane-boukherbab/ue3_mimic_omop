-- =====================================================================================
-- Éclater et vérifier le mapping ICD -> etl_map.icd_cibles
-- Exécuté par creer_cibles.py (étape 6). {SCHEMA} est remplacé par "cdm" avant exécution.
--
-- Entrée : etl_map.mapping_icd (CSV brut, tout en texte) + {SCHEMA}.concept (vocabulaire)
-- Sortie : 1 ligne par (code ICD, concept cible), avec une cible vérifiée ou 0
--
-- Certaines lignes ont plusieurs cibles (ex. "123|456") -> UNNEST crée 1 ligne par cible.
-- Si la cible n'existe pas dans cdm.concept, n'est pas standard ('S') ou n'est plus valide, on met 0.
-- (0 = "No matching concept" dans OMOP : le code sera gardé, mais sans concept standard.)
-- =====================================================================================
CREATE OR REPLACE TABLE etl_map.icd_cibles AS

-- 1) "eclate" : nettoyage des colonnes texte + 1 ligne par cible
WITH eclate AS (
    SELECT DISTINCT                                   -- DISTINCT : supprime les doublons éventuels
        "table" AS src_table,                         -- table MIMIC d'origine (diagnoses_icd / procedures_icd)
        TRY_CAST(icd_version AS INTEGER) AS icd_version,   -- 9 ou 10
        TRIM(icd_code) AS icd_code,                   -- code ICD sans espaces parasites
        vocabulary_id,                                -- ICD9CM, ICD10CM, ICD9Proc, ICD10PCS
        -- concept_id du code source ; vide ou non numérique -> 0
        COALESCE(TRY_CAST(NULLIF(TRIM(source_concept_id), '') AS BIGINT), 0) AS source_concept_id,
        -- une des cibles proposées, convertie en nombre ; vide -> 0
        COALESCE(TRY_CAST(NULLIF(TRIM(val), '') AS BIGINT), 0) AS cible_brute,
        statut                                        -- statut du mapping (repris tel quel du CSV)
    FROM etl_map.mapping_icd,
    -- STRING_SPLIT("123|456", '|') -> ['123','456'] ; UNNEST -> 2 lignes.
    -- Colonne vide -> '0' pour garder quand même 1 ligne (non mappée) pour ce code.
    UNNEST(STRING_SPLIT(COALESCE(NULLIF(TRIM(target_concept_ids), ''), '0'), '|')) AS t(val)
)

-- 2) Vérification de chaque cible contre le vocabulaire
SELECT
    e.src_table,
    e.icd_version,
    e.icd_code,
    e.vocabulary_id,
    e.source_concept_id,
    CASE
        WHEN e.cible_brute = 0 THEN 0                       -- pas de cible proposée
        WHEN c.concept_id IS NOT NULL                       -- le concept existe
             AND c.standard_concept = 'S'                   -- il est standard
             AND c.invalid_reason IS NULL                   -- il est encore valide
            THEN c.concept_id                               -- -> cible acceptée
        ELSE 0                                              -- sinon -> rejetée
    END AS target_concept_id,
    -- Domaine OMOP de la cible (Condition, Procedure, Observation...) : il dira plus tard
    -- dans quelle table OMOP ranger l'événement. Par défaut 'Condition' si cible inconnue.
    COALESCE(c.domain_id, 'Condition') AS target_domain_id,
    e.statut
FROM eclate e
-- LEFT JOIN : on garde toutes les lignes, même si la cible n'existe pas dans concept
LEFT JOIN {SCHEMA}.concept c
    ON c.concept_id = e.cible_brute;
