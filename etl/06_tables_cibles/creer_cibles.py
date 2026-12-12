"""Étape 6 : construction des tables de cibles (etl_map.icd_cibles, ndc_cibles, usagi_cibles).

Entrée  : etl_map.mapping_icd et etl_map.mapping_ndc (étape 4), cdm.source_to_concept_map
          (étape 2) + cdm.concept (étape 5)
Sortie  : etl_map.icd_cibles, etl_map.ndc_cibles et etl_map.usagi_cibles = mappings nettoyés
          et VÉRIFIÉS contre le vocabulaire (concept cible existant, standard et valide ; sinon 0)

La logique est dans les fichiers icd_cibles.sql, ndc_cibles.sql et usagi_cibles.sql de ce dossier ;
ce script se contente de les exécuter et d'afficher un bilan.
Doit tourner APRÈS l'étape 5, car il a besoin de cdm.concept rempli.
"""
from pathlib import Path

from config import lire_sql

# Dossier de ce script (là où se trouvent les .sql)
ICI = Path(__file__).parent


def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    for nom in ["icd_cibles", "ndc_cibles", "usagi_cibles"]:
        # lire_sql remplace {SCHEMA} par "cdm" dans le fichier, puis on exécute le SQL
        con.execute(lire_sql(ICI / f"{nom}.sql")).fetchall()
        # Bilan : total de lignes, et combien ont une vraie cible (target_concept_id <> 0)
        n, mappes = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE target_concept_id <> 0)
                                    FROM etl_map.{nom}""").fetchall()[0]
        print(f"etl_map.{nom:11s}{n:>8,} lignes, {mappes:,} mappées, {n - mappes:,} non mappées")
