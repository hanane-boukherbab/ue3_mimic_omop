"""Étape 4 : chargement des mappings ICD et NDC faits hors Usagi dans le schéma etl_map."""
import pandas as pd

from config import DOSSIER_MAPPING_DIRECT

FICHIERS = {
    "mapping_icd": "07_mapping_direct_ICD_hors_Usagi.csv",
    "mapping_ndc": "08_mapping_direct_NDC_hors_Usagi.csv",
}

def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    con.execute("CREATE SCHEMA IF NOT EXISTS etl_map").fetchall()
    for table, fichier in FICHIERS.items():
        df = pd.read_csv(DOSSIER_MAPPING_DIRECT / fichier, dtype=str, keep_default_na=False)
        con.register("tmp_df", df)
        con.execute(f"CREATE OR REPLACE TABLE etl_map.{table} AS SELECT * FROM tmp_df").fetchall()
        con.unregister("tmp_df")
        print(f"etl_map.{table} :", len(df), "lignes")
