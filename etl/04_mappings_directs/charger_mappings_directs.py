"""Étape 4 : chargement des mappings ICD et NDC faits hors Usagi dans le schéma etl_map.

Entrée  : data/interim/mappings_direct/
            - 07_mapping_direct_ICD_hors_Usagi.csv  (codes diagnostics/procédures ICD-9 et ICD-10)
            - 08_mapping_direct_NDC_hors_Usagi.csv  (codes médicaments NDC)
Sortie  : etl_map.mapping_icd et etl_map.mapping_ndc (copies brutes, tout en texte)

Ces mappings ne passent pas par Usagi (trop de codes) : ils ont été faits directement
via les relations "Maps to" du vocabulaire. Ils sont vérifiés et nettoyés à l'étape 6.
"""
import pandas as pd

from config import DOSSIER_MAPPING_DIRECT

# Nom de la table créée dans etl_map  ->  nom du fichier CSV
FICHIERS = {
    "mapping_icd": "07_mapping_direct_ICD_hors_Usagi.csv",
    "mapping_ndc": "08_mapping_direct_NDC_hors_Usagi.csv",
}


def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    con.execute("CREATE SCHEMA IF NOT EXISTS etl_map").fetchall()
    for table, fichier in FICHIERS.items():
        # Tout lu en texte : les codes NDC / ICD gardent leurs zéros en tête
        df = pd.read_csv(DOSSIER_MAPPING_DIRECT / fichier, dtype=str, keep_default_na=False)
        # On expose le DataFrame à DuckDB sous le nom "tmp_df", puis on en fait une table.
        # CREATE OR REPLACE -> relançable sans doublons.
        con.register("tmp_df", df)
        con.execute(f"CREATE OR REPLACE TABLE etl_map.{table} AS SELECT * FROM tmp_df").fetchall()
        con.unregister("tmp_df")
        print(f"etl_map.{table} :", len(df), "lignes")
