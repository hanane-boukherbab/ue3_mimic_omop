# Mini-entrepôt de données de santé : MIMIC-IV → OMOP CDM 5.4 (DuckDB)

Question clinique : médicaments néphrotoxiques et insuffisance rénale aiguë (IRA).

Ce document explique comment reconstruire l'entrepôt depuis un dépôt vide jusqu'aux résultats, puis comment vérifier qu'il est correct.

## 1. Ce que contient le dépôt, et ce qu'il faut télécharger

Fourni dans le dépôt :

- le code de l'ETL (`etl/`), dont le script officiel OHDSI qui crée les tables OMOP (`etl/01_schema_omop/OMOPCDM_duckdb_5.4_ddl.sql`). L'ETL n'a donc pas besoin d'Internet ;
- les alignements produits par l'équipe (`data/interim/` : exports Usagi, mappings ICD et NDC) ;
- le notebook d'analyse (`analyses/`).

À télécharger soi-même, car leur licence interdit de les redistribuer ou parce qu'ils sont trop volumineux :

| Quoi | Où le placer | Section |
|---|---|---|
| MIMIC-IV Clinical Database Demo 2.2 | `data/raw/mimic-iv-demo-2.2/` | 3 |
| Vocabulaires OMOP (Athena) | `data/external/vocab_athena/` | 4 |

L'entrepôt `data/processed/warehouse.duckdb` n'est pas fourni : l'ETL le fabrique.

## 2. Installation

Prérequis : Python 3.11 (testé avec 3.11.9) et une dizaine de Go de disque libre (le vocabulaire Athena décompressé et l'entrepôt sont volumineux).

Depuis le dossier `Mini projet` :

```
python -m venv .venv
.venv\Scripts\activate            # Windows ; sous macOS / Linux : source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` fixe les versions exactes utilisées pour produire les résultats (duckdb 2.0.1, pandas 2.3.3, numpy, matplotlib, scipy, ipykernel).

## 3. Données MIMIC-IV demo 2.2

1. Télécharger la version demo, en accès libre sans compte : https://physionet.org/content/mimic-iv-demo/2.2/ (bouton « Download the ZIP file » en bas de page).
2. Décompresser l'archive. Elle contient un dossier `mimic-iv-clinical-database-demo-2.2` : le renommer en `mimic-iv-demo-2.2` et le placer dans `data/raw/`, pour obtenir :

```
data/raw/mimic-iv-demo-2.2/
├── hosp/      admissions.csv.gz, patients.csv.gz, diagnoses_icd.csv.gz, labevents.csv.gz, prescriptions.csv.gz…
├── icu/       icustays.csv.gz, inputevents.csv.gz, outputevents.csv.gz, procedureevents.csv.gz, d_items.csv.gz…
├── demo_subject_id.csv
└── SHA256SUMS.txt
```

Les fichiers restent compressés (`.csv.gz`) : l'ETL les lit tels quels. `SHA256SUMS.txt` permet de vérifier l'intégrité des fichiers téléchargés.

## 4. Vocabulaires OMOP (Athena)

1. Se connecter sur https://athena.ohdsi.org (compte gratuit), onglet « Download ».
2. Cocher les vocabulaires suivants :

| Vocabulaire | Utilisé pour |
|---|---|
| SNOMED | diagnostics et actes (cibles standard) |
| ICD9CM, ICD10CM | diagnostics MIMIC (`diagnoses_icd`) |
| ICD9Proc, ICD10PCS | actes MIMIC (`procedures_icd`) |
| ICD10 | relations entre codes ICD |
| RxNorm, RxNorm Extension | médicaments (cibles standard) |
| NDC, SPL | codes médicaments MIMIC (`prescriptions`) |
| ATC | classes de médicaments (néphrotoxiques) |
| LOINC | biologie (`labevents`), diurèse |
| UCUM | unités |
| CMS Place of Service, OMOP Extension | types de visites |

Athena ajoute automatiquement les vocabulaires de base (Gender, Race, Ethnicity, Visit, Type Concept, Domain…). CPT4 n'est pas nécessaire.

3. Version utilisée pour les résultats ci-dessous : **v5.0 29-AUG-26** (visible dans la table `vocabulary`, ligne `None`). Athena ne propose que la dernière version : avec une version plus récente, les nombres de concepts changent et les nombres de lignes cliniques peuvent varier légèrement.
4. Décompresser l'archive reçue par e-mail dans `data/external/vocab_athena/`, pour obtenir `data/external/vocab_athena/CONCEPT.csv`, `CONCEPT_RELATIONSHIP.csv`, `CONCEPT_ANCESTOR.csv`, `CONCEPT_SYNONYM.csv`, `VOCABULARY.csv`, `DOMAIN.csv`, `CONCEPT_CLASS.csv`, `RELATIONSHIP.csv`, etc.

L'étape 5 lit ces CSV directement. Si un fichier `data/external/vocab_athena/omop_vocab.sqlite` existe (copie SQLite des mêmes tables, utilisée sur le poste de l'équipe), il est utilisé à la place des CSV.

## 5. Construire l'entrepôt

Depuis le dossier `Mini projet` :

```
python etl/run_etl.py --reset    # supprime l'ancien warehouse.duckdb et reconstruit tout depuis zéro
python etl/run_etl.py            # toutes les étapes, en gardant la base existante
python etl/run_etl.py 6 7        # seulement certaines étapes
```

Pour une reconstruction complète, utiliser `--reset`. Sans `--reset`, l'étape 1 ne recrée pas les tables si le schéma `cdm` existe déjà. Fermer avant tout programme qui a ouvert l'entrepôt (notebook, DBeaver), sinon le fichier ne peut pas être supprimé.

La reconstruction complète prend quelques minutes, surtout pour la copie du vocabulaire (étape 5).

| Étape | Dossier | Rôle |
|---|---|---|
| 1 | `01_schema_omop` | crée les tables OMOP vides à partir du DDL OHDSI inclus dans le dépôt |
| 2 | `02_mappings_usagi` | alignements Usagi → `cdm.source_to_concept_map` |
| 3 | `03_source_mimic` | fichiers MIMIC → schéma `src` |
| 4 | `04_mappings_directs` | mappings ICD et NDC hors Usagi → schéma `etl_map` |
| 5 | `05_vocabulaire_athena` | vocabulaire Athena → `cdm.concept`, `concept_relationship`, `concept_ancestor`… |
| 6 | `06_tables_cibles` | vérifie que chaque cible existe et est standard |
| 7 | `07_tables_cliniques` | tables cliniques OMOP : person, visites, conditions, actes, médicaments, mesures, observations |

## 6. Vérifier le résultat

À la fin, chaque étape affiche ses nombres de lignes. Pour les relire à tout moment :

```
python etl/compter_lignes.py
```

Nombres attendus avec MIMIC-IV demo 2.2 et le vocabulaire Athena v5.0 29-AUG-26 :

**Tables cliniques OMOP (schéma `cdm`)**

| Table | Lignes | Avec un concept standard |
|---|---|---|
| person | 100 | |
| observation_period | 100 | |
| visit_occurrence | 275 | |
| visit_detail | 140 | |
| death | 31 | |
| condition_occurrence | 3 962 | 99 % |
| procedure_occurrence | 1 924 | 95 % |
| drug_exposure | 25 740 | 82 % |
| measurement | 116 332 | 79 % |
| observation | 744 | 100 % |
| cdm_source | 1 | |
| source_to_concept_map | 300 | |

`measurement` contient la biologie (dont la créatinine), la diurèse de réanimation et le poids (1 241 mesures), ce qui permet de calculer les stades KDIGO de l'IRA.

**Vocabulaire (schéma `cdm`)** : ces nombres dépendent des vocabulaires cochés et de la version d'Athena.

| Table | Lignes |
|---|---|
| vocabulary | 62 |
| domain | 50 |
| concept_class | 433 |
| relationship | 724 |
| concept | 6 470 070 |
| concept_relationship | 39 643 940 |
| concept_ancestor | 76 479 154 |
| concept_synonym | 2 795 636 |

**Données sources (schéma `src`)**

| Table | Lignes |
|---|---|
| patients | 100 |
| admissions | 275 |
| diagnoses_icd | 4 506 |
| procedures_icd | 722 |
| prescriptions | 18 087 |
| labevents | 107 727 |
| d_labitems | 1 622 |
| icustays | 140 |
| inputevents | 20 404 |
| outputevents | 9 362 |
| procedureevents | 1 468 |
| d_items | 4 014 |

**Tables de travail (schéma `etl_map`)**

| Table | Lignes |
|---|---|
| mapping_icd | 1 826 |
| mapping_ndc | 1 204 |
| icd_cibles | 1 933 |
| ndc_cibles | 1 204 |
| usagi_cibles | 300 |
| evenements_icd | 5 497 |

## 7. Lancer les analyses

Ouvrir `analyses/UE3_requetes.ipynb` (VS Code avec l'extension Jupyter, ou `pip install notebook` puis `jupyter notebook`), choisir l'environnement `.venv` comme noyau et exécuter toutes les cellules (Run All). Les chemins sont relatifs au dossier `analyses/` :

- parties A à C : lisent directement les fichiers MIMIC de `data/raw/` ;
- partie D : interroge l'entrepôt `data/processed/warehouse.duckdb` en lecture seule (tables de travail temporaires). Il faut donc avoir lancé l'ETL avant.

Les tableaux (`.csv`) et graphiques (`.png`) sont écrits dans `analyses/resultats_UE3/`.

## Organisation des dossiers

```
Mini projet/
├── requirements.txt          versions exactes des paquets Python
├── data/
│   ├── raw/                  données sources brutes, jamais modifiées (à télécharger, section 3)
│   │   └── mimic-iv-demo-2.2/      hosp/, icu/ (fichiers .csv.gz)
│   ├── external/             référentiels venant de l'extérieur (à télécharger, section 4)
│   │   └── vocab_athena/           CSV Athena (ou omop_vocab.sqlite)
│   ├── interim/              fichiers intermédiaires produits par l'équipe
│   │   ├── mappings_usagi/         usagi_01 à 06 (format source_to_concept_map)
│   │   └── mappings_direct/        07 ICD, 08 NDC (hors Usagi)
│   └── processed/            résultat final (fabriqué par l'ETL)
│       └── warehouse.duckdb        entrepôt OMOP (schéma cdm)
├── etl/                      code de l'ETL (étapes 01 à 07)
│   ├── config.py                   chemins et paramètres communs
│   ├── run_etl.py                  lance toutes les étapes (option --reset)
│   ├── compter_lignes.py           nombre de lignes par table, pour vérifier
│   └── 01_schema_omop/             dont OMOPCDM_duckdb_5.4_ddl.sql (DDL OHDSI)
├── analyses/                 exploitation de l'entrepôt
│   ├── UE3_requetes.ipynb          requêtes de la question clinique (parties A à D)
│   └── resultats_UE3/              tableaux (.csv) et graphiques (.png) produits par le notebook
├── docs/
│   ├── sujet/                énoncé, notes de reprise
│   └── white_rabbit/         ScanReport (White Rabbit / Rabbit-in-a-Hat)
├── tools/                    White Rabbit, Usagi
└── reports/
    ├── rapport/              rapport IMRaD (8 pages)
    └── figures/
```
