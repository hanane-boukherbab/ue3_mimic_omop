"""Étape 3 : chargement des tables brutes MIMIC-IV dans le schéma src.

Entrée  : data/raw/mimic-iv-demo-2.2/hosp/*.csv.gz et icu/*.csv.gz
Sortie  : schéma "src" avec une copie exacte de chaque table MIMIC utilisée

Aucune transformation ici : on copie les données sources telles quelles dans la base,
pour pouvoir ensuite les transformer en OMOP avec du SQL (étape 7).
"""
from config import DOSSIER_MIMIC

# Nom de la table dans DuckDB  ->  (chemin du fichier MIMIC sans .csv.gz, colonnes forcées en texte)
#
# Colonnes forcées en texte : ce sont des CODES, pas des nombres. Sans ça, DuckDB devinerait
# un type entier et supprimerait les zéros en tête (NDC "00002324033" -> 2324033,
# ICD-9 procédure "0040" -> 40), et la jointure avec les mappings échouerait.
TABLES_MIMIC = {
    # --- hosp : données hospitalières --------------------------------------------------
    "patients":        ("hosp/patients",        []),                  # -> cdm.person, cdm.death
    "admissions":      ("hosp/admissions",      []),                  # -> cdm.visit_occurrence
    "diagnoses_icd":   ("hosp/diagnoses_icd",   ["icd_code"]),        # -> cdm.condition_occurrence
    "procedures_icd":  ("hosp/procedures_icd",  ["icd_code"]),        # -> cdm.procedure_occurrence
    "prescriptions":   ("hosp/prescriptions",   ["ndc", "dose_val_rx"]),  # -> cdm.drug_exposure
    "labevents":       ("hosp/labevents",       ["value", "valueuom"]),   # -> cdm.measurement (biologie)
    "d_labitems":      ("hosp/d_labitems",      []),                  # libellés des analyses
    # --- icu : réanimation ----------------------------------------------------------------
    "icustays":        ("icu/icustays",         []),                  # -> cdm.visit_detail
    "inputevents":     ("icu/inputevents",      []),                  # -> cdm.drug_exposure (perfusions)
    "outputevents":    ("icu/outputevents",     []),                  # -> cdm.measurement (diurèse)
    "procedureevents": ("icu/procedureevents",  []),                  # -> cdm.procedure_occurrence
    "d_items":         ("icu/d_items",          []),                  # libellés des items ICU
}


def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    con.execute("CREATE SCHEMA IF NOT EXISTS src").fetchall()
    for t, (chemin, colonnes_texte) in TABLES_MIMIC.items():
        # as_posix() : chemin avec des "/" (DuckDB les accepte mieux que les "\" de Windows)
        fichier = (DOSSIER_MIMIC / (chemin + ".csv.gz")).as_posix()
        # types={...} : force les colonnes de codes en texte (voir plus haut)
        types = ", ".join(f"'{c}': 'VARCHAR'" for c in colonnes_texte)
        # read_csv_auto lit directement le .csv.gz et devine les types des autres colonnes.
        # sample_size=-1 : il lit tout le fichier pour deviner (sinon erreurs possibles
        # sur les grosses tables si une valeur inattendue apparaît tard dans le fichier).
        # CREATE OR REPLACE : la table est recréée à chaque lancement -> relançable.
        con.execute(f"""CREATE OR REPLACE TABLE src.{t} AS
                        SELECT * FROM read_csv_auto('{fichier}', sample_size=-1,
                                                    types={{{types}}})""").fetchall()
        # Contrôle : nombre de lignes chargées
        n = con.execute(f"SELECT count(*) FROM src.{t}").fetchall()[0][0]
        print(f"src.{t:16s}{n:>10,} lignes")
