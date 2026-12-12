/* =========================================================
   questions.js – les questions posées à l'entrepôt
   Pour ajouter une question : copier un bloc { ... } et l'adapter.
     titre        : la question, telle qu'affichée
     explication  : ce que fait la requête et ce qu'il faut regarder
     source       : requête SQL sur les données sources (schémas mimic.* et etude.*)
     omop         : requête SQL sur l'entrepôt standardisé (schéma omop.*), ou null
     graphique    : { x: "colonne", y: "colonne" } pour tracer des barres, ou null
     fisher       : true si le résultat est un tableau 2 × 2 (2 lignes : groupe, oui, non)
   ========================================================= */

window.QUESTIONS = [

  {
    titre: "Combien de patients présentent une IRA, et à quel stade ?",
    explication: "Répartition des patients (premier séjour en réanimation) selon le stade KDIGO maximal, " +
      "tous critères confondus (créatinine, diurèse, dialyse).",
    source: `SELECT stade,
       COUNT(*) AS patients,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)::DOUBLE AS pourcentage
FROM etude.patients
GROUP BY stade
ORDER BY stade;`,
    omop: null,
    graphique: { x: "stade", y: "patients" },
    fisher: false
  },

  {
    titre: "Comment le stade KDIGO « créatinine » est-il calculé ?",
    explication: "Requête complète exécutée en direct : créatinine de base (minimum des 7 jours avant la réa, " +
      "sinon première valeur), hausse sur 48 h, puis stade selon les seuils KDIGO. Comparez les identifiants : " +
      "itemid local dans MIMIC, code LOINC 2160-0 dans OMOP.",
    source: `WITH pop AS (
  SELECT subject_id, CAST(intime AS TIMESTAMP) AS intime, CAST(outtime AS TIMESTAMP) AS outtime
  FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY subject_id ORDER BY intime) AS rn FROM mimic.icustays)
  WHERE rn = 1
),
creat AS (
  SELECT p.subject_id, p.intime, p.outtime, CAST(l.charttime AS TIMESTAMP) AS t, l.valuenum AS cr
  FROM pop p JOIN mimic.labevents l ON l.subject_id = p.subject_id
  WHERE l.itemid IN (SELECT itemid FROM mimic.d_labitems
                     WHERE lower(label) = 'creatinine' AND lower(fluid) = 'blood')   -- codes locaux
    AND l.valuenum > 0
    AND CAST(l.charttime AS TIMESTAMP) BETWEEN p.intime - INTERVAL 7 DAYS AND p.outtime
),
base AS (
  SELECT subject_id, COALESCE(MIN(cr) FILTER (WHERE t < intime),
                              arg_min(cr, t) FILTER (WHERE t >= intime)) AS cr_base
  FROM creat GROUP BY subject_id
),
calc AS (
  SELECT c.*, b.cr_base,
         c.cr - MIN(c.cr) OVER (PARTITION BY c.subject_id ORDER BY c.t
                                RANGE BETWEEN INTERVAL 48 HOURS PRECEDING AND CURRENT ROW) AS hausse_48h
  FROM creat c JOIN base b USING (subject_id)
),
stades AS (
  SELECT subject_id,
    MAX(CASE WHEN cr / cr_base >= 3 OR (cr >= 4.0 AND hausse_48h >= 0.3) THEN 3
             WHEN cr / cr_base >= 2 THEN 2
             WHEN cr / cr_base >= 1.5 OR hausse_48h >= 0.3 THEN 1 ELSE 0 END) AS stade_creat
  FROM calc WHERE t BETWEEN intime AND outtime GROUP BY subject_id
)
SELECT stade_creat, COUNT(*) AS patients FROM stades GROUP BY 1 ORDER BY 1;`,
    omop: `WITH pop AS (
  SELECT person_id, visit_detail_start_datetime AS debut, visit_detail_end_datetime AS fin
  FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY person_id ORDER BY visit_detail_start_datetime) AS rn
        FROM omop.visit_detail WHERE visit_detail_concept_id = 32037)          -- Intensive Care
  WHERE rn = 1
),
creat AS (
  SELECT p.person_id, p.debut, p.fin, m.measurement_datetime AS t, m.value_as_number AS cr
  FROM pop p
  JOIN omop.measurement m ON m.person_id = p.person_id
  JOIN omop.concept c ON c.concept_id = m.measurement_concept_id
  WHERE c.vocabulary_id = 'LOINC' AND c.concept_code = '2160-0'                -- concept standard
    AND m.value_as_number > 0
    AND m.measurement_datetime BETWEEN p.debut - INTERVAL 7 DAYS AND p.fin
),
base AS (
  SELECT person_id, COALESCE(MIN(cr) FILTER (WHERE t < debut),
                             arg_min(cr, t) FILTER (WHERE t >= debut)) AS cr_base
  FROM creat GROUP BY person_id
),
calc AS (
  SELECT c.*, b.cr_base,
         c.cr - MIN(c.cr) OVER (PARTITION BY c.person_id ORDER BY c.t
                                RANGE BETWEEN INTERVAL 48 HOURS PRECEDING AND CURRENT ROW) AS hausse_48h
  FROM creat c JOIN base b USING (person_id)
),
stades AS (
  SELECT person_id,
    MAX(CASE WHEN cr / cr_base >= 3 OR (cr >= 4.0 AND hausse_48h >= 0.3) THEN 3
             WHEN cr / cr_base >= 2 THEN 2
             WHEN cr / cr_base >= 1.5 OR hausse_48h >= 0.3 THEN 1 ELSE 0 END) AS stade_creat
  FROM calc WHERE t BETWEEN debut AND fin GROUP BY person_id
)
SELECT stade_creat, COUNT(*) AS patients FROM stades GROUP BY 1 ORDER BY 1;`,
    graphique: { x: "stade_creat", y: "patients" },
    fisher: false
  },

  {
    titre: "L'exposition aux néphrotoxiques est-elle associée à l'IRA ?",
    explication: "Exposé = vancomycine IV ou autre néphrotoxique prescrit entre l'entrée en réa et la première IRA. " +
      "Le test exact de Fisher compare la proportion d'IRA entre exposés et non exposés.",
    source: `SELECT CASE WHEN expose = 1 THEN 'Exposés' ELSE 'Non exposés' END AS groupe,
       SUM(ira)     AS ira,
       SUM(1 - ira) AS pas_ira,
       ROUND(100.0 * AVG(ira), 1)::DOUBLE AS pct_ira
FROM etude.patients
GROUP BY expose
ORDER BY expose DESC;`,
    omop: null,
    graphique: { x: "groupe", y: "pct_ira" },
    fisher: true
  },

  {
    titre: "La vancomycine IV est-elle associée à une IRA plus grave ?",
    explication: "Proportion d'IRA et de stades 3 selon l'exposition à la vancomycine (seule ou associée " +
      "à un autre néphrotoxique). Regardez surtout la colonne pct_stade_3 et l'effectif n.",
    source: `SELECT groupe_vanco,
       COUNT(*) AS n,
       ROUND(100.0 * AVG(ira), 1)::DOUBLE                               AS pct_ira,
       ROUND(100.0 * AVG(CASE WHEN stade = 3 THEN 1 ELSE 0 END), 1)::DOUBLE AS pct_stade_3
FROM etude.patients
GROUP BY groupe_vanco
ORDER BY pct_stade_3 DESC;`,
    omop: null,
    graphique: { x: "groupe_vanco", y: "pct_stade_3" },
    fisher: false
  },

  {
    titre: "Vancomycine IV et IRA sévère (stade 3) : test de Fisher",
    explication: "Patients sous vancomycine IV (seule ou associée) comparés à tous les autres, " +
      "sur la proportion de stades 3.",
    source: `SELECT CASE WHEN vanco_iv = 1 THEN 'Vancomycine IV' ELSE 'Pas de vancomycine IV' END AS groupe,
       SUM(CASE WHEN stade = 3 THEN 1 ELSE 0 END)  AS stade_3,
       SUM(CASE WHEN stade < 3 THEN 1 ELSE 0 END)  AS pas_stade_3
FROM etude.patients
GROUP BY vanco_iv
ORDER BY vanco_iv DESC;`,
    omop: null,
    graphique: null,
    fisher: true
  },

  {
    titre: "Quel est le délai entre la première dose de vancomycine IV et l'IRA ?",
    explication: "Délai (en jours) chez les patients ayant fait une IRA après le début de la vancomycine IV. " +
      "La néphrotoxicité de la vancomycine apparaît habituellement après plusieurs jours de traitement.",
    source: `WITH d AS (
  SELECT CASE WHEN autre_nephro = 1 THEN 'Vanco IV + autre(s)' ELSE 'Vanco IV seule' END AS groupe,
         delai_vanco_ira_j AS delai
  FROM etude.patients
  WHERE vanco_iv = 1 AND ira = 1 AND delai_vanco_ira_j IS NOT NULL
)
SELECT COALESCE(groupe, 'Total') AS "Groupe",
       COUNT(*)                                  AS ira,
       ROUND(median(delai), 1)::DOUBLE           AS delai_median_j,
       ROUND(quantile_cont(delai, 0.25), 1)::DOUBLE AS q1_j,
       ROUND(quantile_cont(delai, 0.75), 1)::DOUBLE AS q3_j,
       SUM(CASE WHEN delai < 2 THEN 1 ELSE 0 END)  AS ira_avant_48h
FROM d
GROUP BY ROLLUP (groupe)
ORDER BY GROUPING(groupe), groupe;`,
    omop: null,
    graphique: null,
    fisher: false
  },

  {
    titre: "Standardisation : combien de patients ont une IRA codée ?",
    explication: "Sans standardisation, il faut lister soi-même les codes des deux versions de la CIM (N17, 584). " +
      "Avec OMOP, un seul concept SNOMED et tous ses descendants suffisent.",
    source: `WITH ira AS (
  SELECT * FROM mimic.diagnoses_icd
  WHERE (icd_version = 10 AND icd_code LIKE 'N17%')     -- CIM-10
     OR (icd_version = 9  AND icd_code LIKE '584%')     -- CIM-9
)
SELECT * FROM (
  SELECT 'CIM-' || icd_version AS version, icd_code AS code, COUNT(DISTINCT subject_id) AS patients
  FROM ira GROUP BY icd_version, icd_code
  UNION ALL
  SELECT 'Total', 'tous codes', COUNT(DISTINCT subject_id) FROM ira
)
ORDER BY (version = 'Total'), version, code;`,
    omop: `WITH ira AS (
  SELECT co.person_id, c2.concept_name
  FROM omop.condition_occurrence co
  JOIN omop.concept_ancestor ca ON ca.descendant_concept_id = co.condition_concept_id
  JOIN omop.concept c2 ON c2.concept_id = co.condition_concept_id
  WHERE ca.ancestor_concept_id = 197320    -- SNOMED « Acute kidney injury » + tous ses descendants
)
SELECT * FROM (
  SELECT concept_name AS concept_trouve, COUNT(DISTINCT person_id) AS patients FROM ira GROUP BY concept_name
  UNION ALL
  SELECT 'Total', COUNT(DISTINCT person_id) FROM ira
)
ORDER BY (concept_trouve = 'Total'), concept_trouve;`,
    graphique: null,
    fisher: false
  },

  {
    titre: "Standardisation : comment la vancomycine est-elle identifiée ?",
    explication: "Dans les sources : plusieurs libellés et plusieurs façons d'écrire la voie, dont des formes " +
      "orales non néphrotoxiques. Dans OMOP : un concept RxNorm et une voie standardisée (route_concept_id).",
    source: `SELECT drug AS libelle, route AS voie, COUNT(*) AS prescriptions
FROM mimic.prescriptions
WHERE regexp_matches(drug, 'vanco', 'i')
GROUP BY drug, route
ORDER BY prescriptions DESC;`,
    omop: `SELECT d.concept_name AS medicament, COALESCE(r.concept_name, 'non renseignée') AS voie,
       COUNT(*) AS prescriptions
FROM omop.drug_exposure de
JOIN omop.concept_ancestor ca ON ca.descendant_concept_id = de.drug_concept_id
JOIN omop.concept atc ON atc.concept_id = ca.ancestor_concept_id
JOIN omop.concept d   ON d.concept_id   = de.drug_concept_id
LEFT JOIN omop.concept r ON r.concept_id = de.route_concept_id
WHERE atc.vocabulary_id = 'ATC' AND atc.concept_code = 'J01XA01'
GROUP BY d.concept_name, r.concept_name
ORDER BY prescriptions DESC;`,
    graphique: null,
    fisher: false
  },

  {
    titre: "Standardisation : combien de patients ont reçu un néphrotoxique ?",
    explication: "Recherche par libellé (liste de mots à maintenir soi-même) contre recherche par classes ATC " +
      "(hiérarchie des vocabulaires OMOP). Comparez les deux nombres.",
    source: `SELECT COUNT(DISTINCT subject_id) AS patients_exposes_libelles
FROM mimic.prescriptions
WHERE regexp_matches(drug,
  'vancomycin|gentamicin|tobramycin|amikacin|ketorolac|ibuprofen|naproxen|indomethacin|celecoxib|' ||
  'lisinopril|captopril|enalapril|losartan|valsartan|acyclovir|ganciclovir|tacrolimus|cyclosporine|' ||
  'amphotericin|colistin|polymyxin|piperacillin', 'i');`,
    omop: `SELECT COUNT(DISTINCT de.person_id) AS patients_exposes_atc
FROM omop.drug_exposure de
JOIN omop.concept_ancestor ca ON ca.descendant_concept_id = de.drug_concept_id
JOIN omop.concept atc ON atc.concept_id = ca.ancestor_concept_id
WHERE atc.vocabulary_id = 'ATC'
  AND atc.concept_code IN ('J01XA01','J01GB','C09A','C09C','J05AB','L04AD','J02AA01','J01XB','J01CR05',
                           -- AINS : codes des molécules (M01A inclut des associations avec le paracétamol)
                           'M01AB15','M01AE01','M01AE02','M01AB01','M01AH01');`,
    graphique: null,
    fisher: false
  }
];
