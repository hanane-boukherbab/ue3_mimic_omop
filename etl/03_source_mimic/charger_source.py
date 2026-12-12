"""Étape 3 : chargement des tables brutes MIMIC-IV dans le schéma src."""
from config import DOSSIER_MIMIC

TABLES_MIMIC = {
    # --- hosp : données hospitalières --------------------------------------------------
    "patients":        ("hosp/patients",        []),
    "admissions":      ("hosp/admissions",      []),
    "diagnoses_icd":   ("hosp/diagnoses_icd",   ["icd_code"]),
    "procedures_icd":  ("hosp/procedures_icd",  ["icd_code"]),
    "prescriptions":   ("hosp/prescriptions",   ["ndc", "dose_val_rx"]),
    "labevents":       ("hosp/labevents",       ["value", "valueuom"]),
    "d_labitems":      ("hosp/d_labitems",      []),
    # --- icu : réanimation ----------------------------------------------------------------
    "icustays":        ("icu/icustays",         []),
    "inputevents":     ("icu/inputevents",      []),
    "outputevents":    ("icu/outputevents",     []),
    "procedureevents": ("icu/procedureevents",  []),
    "d_items":         ("icu/d_items",          []),
}

def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    con.execute("CREATE SCHEMA IF NOT EXISTS src").fetchall()
    for t, (chemin, colonnes_texte) in TABLES_MIMIC.items():
        fichier = (DOSSIER_MIMIC / (chemin + ".csv.gz")).as_posix()
        types = ", ".join(f"'{c}': 'VARCHAR'" for c in colonnes_texte)
        con.execute(f"""CREATE OR REPLACE TABLE src.{t} AS
                        SELECT * FROM read_csv_auto('{fichier}', sample_size=-1,
                                                    types={{{types}}})""").fetchall()
        n = con.execute(f"SELECT count(*) FROM src.{t}").fetchall()[0][0]
        print(f"src.{t:16s}{n:>10,} lignes")
