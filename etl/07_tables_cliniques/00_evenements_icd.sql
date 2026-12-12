-- =====================================================================================
-- Table de travail : tous les codes ICD des séjours, avec leur cible et leur domaine OMOP
-- -> etl_map.evenements_icd
--
-- Entrée : src.diagnoses_icd, src.procedures_icd, src.admissions, etl_map.icd_cibles
-- Sortie : 1 ligne par (code ICD d'un séjour, concept cible)
--
-- Pourquoi une table intermédiaire ? En OMOP, c'est le DOMAINE du concept cible qui décide
-- de la table de destination, pas la table source. Un code de diagnostic ICD peut viser
-- une "Observation" (ex. V-codes : antécédents, statut) ou une "Procedure" ; un code de
-- procédure ICD peut viser une "Measurement". Les fichiers 06 à 10 lisent cette table
-- et prennent chacun les lignes de leur domaine.
--
-- Code sans cible (target_concept_id = 0) : domaine par défaut selon la table source
--   (diagnoses_icd -> Condition, procedures_icd -> Procedure), pour ne perdre aucun code.
-- =====================================================================================
CREATE OR REPLACE TABLE etl_map.evenements_icd AS

-- 1) Les codes ICD sources, avec leur date
WITH codes AS (
    -- Diagnostics : pas de date dans diagnoses_icd -> on prend le début et la fin du séjour
    SELECT 'diagnoses_icd' AS src_table,
           d.subject_id, d.hadm_id, d.seq_num, d.icd_version, TRIM(d.icd_code) AS icd_code,
           a.admittime AS debut, a.dischtime AS fin
    FROM src.diagnoses_icd d
    JOIN src.admissions a USING (hadm_id)
    UNION ALL
    -- Procédures : date de réalisation (chartdate), à défaut le début du séjour
    SELECT 'procedures_icd',
           p.subject_id, p.hadm_id, p.seq_num, p.icd_version, TRIM(p.icd_code),
           COALESCE(CAST(p.chartdate AS TIMESTAMP), a.admittime), NULL
    FROM src.procedures_icd p
    JOIN src.admissions a USING (hadm_id)
)

-- 2) Ajout de la cible vérifiée (étape 6) et choix du domaine de destination
SELECT
    c.*,
    COALESCE(m.source_concept_id, 0) AS source_concept_id,
    COALESCE(m.target_concept_id, 0) AS target_concept_id,
    CASE
        WHEN COALESCE(m.target_concept_id, 0) = 0         -- pas de cible : domaine par défaut
            THEN CASE c.src_table WHEN 'diagnoses_icd' THEN 'Condition' ELSE 'Procedure' END
        WHEN m.target_domain_id = 'Episode' THEN 'Condition'   -- 4 codes : rangés avec les pathologies
        ELSE m.target_domain_id
    END AS domaine
FROM codes c
-- LEFT JOIN : un code absent du fichier de mapping est gardé, avec la cible 0
LEFT JOIN etl_map.icd_cibles m
    ON  m.src_table   = c.src_table
    AND m.icd_version = c.icd_version
    AND m.icd_code    = c.icd_code;
