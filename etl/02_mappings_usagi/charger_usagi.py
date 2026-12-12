"""Étape 2 : chargement des CSV Usagi dans cdm.source_to_concept_map.

Entrée  : data/interim/mappings_usagi/usagi_01.csv ... usagi_06.csv
          (exports Usagi au format "source_to_concept_map" : 1 ligne = 1 code source -> 1 concept OMOP)
Sortie  : table OMOP cdm.source_to_concept_map remplie

Cette table OMOP sert plus tard à traduire les codes locaux MIMIC (genre, type d'admission,
voie d'administration, etc.) en concepts standard OMOP.
"""
import glob

import pandas as pd

from config import DOSSIER_USAGI, SCHEMA


def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    # --- 1) Lecture --------------------------------------------------------
    # Lecture et concaténation des fichiers usagi_01 à usagi_06.
    # dtype=str + keep_default_na=False : tout est lu en texte et les cases vides restent ""
    # (sinon pandas transforme des codes comme "0123" en 123, ou "NA" en valeur manquante).
    fichiers = sorted(glob.glob(str(DOSSIER_USAGI / "usagi_0*.csv")))
    stcm = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in fichiers],
                     ignore_index=True)
    # Contrôle : nombre total de lignes et répartition par vocabulaire source
    print(len(stcm), "lignes Usagi")
    print(stcm.source_vocabulary_id.value_counts().to_string())

    # --- 2) Conversion des types attendus par la table OMOP ----------------
    stcm["source_concept_id"] = stcm.source_concept_id.astype(int)
    stcm["target_concept_id"] = stcm.target_concept_id.astype(int)
    stcm["valid_start_date"]  = pd.to_datetime(stcm.valid_start_date).dt.date
    stcm["valid_end_date"]    = pd.to_datetime(stcm.valid_end_date).dt.date
    stcm["invalid_reason"]    = None   # NULL = mapping valide

    # --- 3) Écriture dans DuckDB -------------------------------------------
    # con.register rend le DataFrame pandas visible en SQL sous le nom "stcm_df".
    con.register("stcm_df", stcm)
    # DELETE avant INSERT : relançable sans doublons (pas de clé primaire dans OMOP sur cette table).
    # On ne supprime que les vocabulaires présents dans les CSV, pas le reste de la table.
    con.execute(f"""DELETE FROM {SCHEMA}.source_to_concept_map
                    WHERE source_vocabulary_id IN (SELECT DISTINCT source_vocabulary_id FROM stcm_df)""").fetchall()
    # BY NAME : les colonnes sont associées par leur nom, pas par leur position
    con.execute(f"INSERT INTO {SCHEMA}.source_to_concept_map BY NAME SELECT * FROM stcm_df").fetchall()
    con.unregister("stcm_df")
