"""Chemins et paramètres communs à toutes les étapes de l'ETL.

Ce fichier est importé par toutes les étapes (01 à 06) et par run_etl.py.
=> Si un dossier ou un fichier change d'emplacement, c'est ICI qu'il faut le modifier,
   et nulle part ailleurs.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Dossiers du projet
# ---------------------------------------------------------------------------

# Racine du projet = dossier parent de etl/
#   __file__            -> .../Mini projet/etl/config.py
#   .parent             -> .../Mini projet/etl
#   .parent.parent      -> .../Mini projet          (= DOSSIER_PROJET)
DOSSIER_PROJET = Path(__file__).resolve().parent.parent

# Fichiers CSV exportés depuis Usagi (usagi_01.csv ... usagi_06.csv) -> utilisés à l'étape 2
DOSSIER_USAGI          = DOSSIER_PROJET / "data" / "interim" / "mappings_usagi"
# Mappings ICD et NDC faits à la main / par script, hors Usagi -> utilisés à l'étape 4
DOSSIER_MAPPING_DIRECT = DOSSIER_PROJET / "data" / "interim" / "mappings_direct"
# Dossier où est créée la base DuckDB finale (l'entrepôt)
DOSSIER_PROCESSED      = DOSSIER_PROJET / "data" / "processed"
# Données brutes MIMIC-IV demo (fichiers .csv.gz) -> utilisées à l'étape 3
DOSSIER_MIMIC          = DOSSIER_PROJET / "data" / "raw" / "mimic-iv-demo-2.2"
# Vocabulaire OMOP téléchargé depuis Athena -> utilisé à l'étape 5. Deux formats acceptés :
#   - les CSV d'Athena tels quels (CONCEPT.csv, CONCEPT_RELATIONSHIP.csv, ...) dans DOSSIER_VOCAB ;
#   - ou une copie SQLite de ces mêmes tables (CHEMIN_ATHENA), utilisée en priorité si elle existe.
DOSSIER_VOCAB          = DOSSIER_PROJET / "data" / "external" / "vocab_athena"
CHEMIN_ATHENA          = DOSSIER_VOCAB / "omop_vocab.sqlite"

# ---------------------------------------------------------------------------
# Base de données cible
# ---------------------------------------------------------------------------

# Fichier unique DuckDB qui contient tout l'entrepôt. Il contient 3 schémas :
#   - cdm     : les tables OMOP CDM 5.4 (vocabulaire + source_to_concept_map + tables cliniques)
#   - src     : les tables brutes MIMIC copiées telles quelles (étape 3)
#   - etl_map : les tables de travail de mapping ICD / NDC (étapes 4 et 6)
CHEMIN_BASE = DOSSIER_PROCESSED / "warehouse.duckdb"
SCHEMA = "cdm"  # nom du schéma OMOP dans la base

# DDL officiel OHDSI (script SQL qui crée toutes les tables OMOP CDM 5.4, version DuckDB).
# Copie locale, rangée dans le dépôt : l'étape 1 n'a pas besoin d'Internet.
# Provenance : https://github.com/OHDSI/CommonDataModel
#              inst/ddl/5.4/duckdb/OMOPCDM_duckdb_5.4_ddl.sql
#              (commit 0dd2175a77db0ae2e087e9138db193e60704a1e7)
CHEMIN_DDL = DOSSIER_PROJET / "etl" / "01_schema_omop" / "OMOPCDM_duckdb_5.4_ddl.sql"


def lire_sql(chemin):
    """Lit un fichier .sql et remplace {SCHEMA} par le nom du schéma OMOP.

    Permet d'écrire dans les fichiers .sql "{SCHEMA}.concept" au lieu de "cdm.concept" :
    si on change SCHEMA ci-dessus, tous les fichiers .sql suivent automatiquement.
    """
    return Path(chemin).read_text(encoding="utf-8").replace("{SCHEMA}", SCHEMA)
