"""Étape 2 : chargement des CSV Usagi dans cdm.source_to_concept_map."""
import glob

import pandas as pd

from config import DOSSIER_USAGI, SCHEMA

def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    # --- 1) Lecture --------------------------------------------------------
    fichiers = sorted(glob.glob(str(DOSSIER_USAGI / "usagi_0*.csv")))
    stcm = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in fichiers],
                     ignore_index=True)
    print(len(stcm), "lignes Usagi")
    print(stcm.source_vocabulary_id.value_counts().to_string())

    # --- 2) Conversion des types attendus par la table OMOP ----------------
    stcm["source_concept_id"] = stcm.source_concept_id.astype(int)
    stcm["target_concept_id"] = stcm.target_concept_id.astype(int)
    stcm["valid_start_date"]  = pd.to_datetime(stcm.valid_start_date).dt.date
    stcm["valid_end_date"]    = pd.to_datetime(stcm.valid_end_date).dt.date
    stcm["invalid_reason"]    = None

    # --- 3) Écriture dans DuckDB -------------------------------------------
    con.register("stcm_df", stcm)
    con.execute(f"""DELETE FROM {SCHEMA}.source_to_concept_map
                    WHERE source_vocabulary_id IN (SELECT DISTINCT source_vocabulary_id FROM stcm_df)""").fetchall()
    con.execute(f"INSERT INTO {SCHEMA}.source_to_concept_map BY NAME SELECT * FROM stcm_df").fetchall()
    con.unregister("stcm_df")
