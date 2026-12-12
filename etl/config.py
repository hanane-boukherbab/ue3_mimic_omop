"""Chemins et paramètres communs à toutes les étapes de l'ETL."""
from pathlib import Path

# ---------------------------------------------------------------------------
# Dossiers du projet
# ---------------------------------------------------------------------------

DOSSIER_PROJET = Path(__file__).resolve().parent.parent

DOSSIER_USAGI          = DOSSIER_PROJET / "data" / "interim" / "mappings_usagi"
DOSSIER_MAPPING_DIRECT = DOSSIER_PROJET / "data" / "interim" / "mappings_direct"
DOSSIER_PROCESSED      = DOSSIER_PROJET / "data" / "processed"
DOSSIER_MIMIC          = DOSSIER_PROJET / "data" / "raw" / "mimic-iv-demo-2.2"
DOSSIER_VOCAB          = DOSSIER_PROJET / "data" / "external" / "vocab_athena"
CHEMIN_ATHENA          = DOSSIER_VOCAB / "omop_vocab.sqlite"

# ---------------------------------------------------------------------------
# Base de données cible
# ---------------------------------------------------------------------------

CHEMIN_BASE = DOSSIER_PROCESSED / "warehouse.duckdb"
SCHEMA = "cdm"

CHEMIN_DDL = DOSSIER_PROJET / "etl" / "01_schema_omop" / "OMOPCDM_duckdb_5.4_ddl.sql"

def lire_sql(chemin):
    """Lit un fichier .sql et remplace {SCHEMA} par le nom du schéma OMOP."""
    return Path(chemin).read_text(encoding="utf-8").replace("{SCHEMA}", SCHEMA)
