"""Étape 6 : construction des tables de cibles (etl_map.icd_cibles, ndc_cibles, usagi_cibles)."""
from pathlib import Path

from config import lire_sql

ICI = Path(__file__).parent

def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    for nom in ["icd_cibles", "ndc_cibles", "usagi_cibles"]:
        con.execute(lire_sql(ICI / f"{nom}.sql")).fetchall()
        n, mappes = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE target_concept_id <> 0)
                                    FROM etl_map.{nom}""").fetchall()[0]
        print(f"etl_map.{nom:11s}{n:>8,} lignes, {mappes:,} mappées, {n - mappes:,} non mappées")
