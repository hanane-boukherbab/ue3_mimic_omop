"""Lance l'ETL complet, étape par étape, dans l'ordre des dossiers numérotés."""
import argparse
import importlib.util
import time
from pathlib import Path

import duckdb

from config import CHEMIN_BASE

ICI = Path(__file__).parent

ETAPES = [
    "01_schema_omop/creer_schema.py",
    "02_mappings_usagi/charger_usagi.py",
    "03_source_mimic/charger_source.py",
    "04_mappings_directs/charger_mappings_directs.py",
    "05_vocabulaire_athena/charger_athena.py",
    "06_tables_cibles/creer_cibles.py",
    "07_tables_cliniques/charger_cliniques.py",
]

def charger_module(chemin):
    """Importe un fichier .py à partir de son chemin."""
    spec = importlib.util.spec_from_file_location(chemin.stem, chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def supprimer_base():
    """Supprime warehouse.duckdb (et son journal .wal) pour repartir d'une base vide."""
    for f in [CHEMIN_BASE, CHEMIN_BASE.with_name(CHEMIN_BASE.name + ".wal")]:
        if f.exists():
            f.unlink()
            print("Supprimé :", f)

def main(numeros=None, reset=False):
    """Exécute les étapes demandées (toutes si numeros est None)."""
    if reset:
        supprimer_base()
    CHEMIN_BASE.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(CHEMIN_BASE))
    try:
        for etape in ETAPES:
            num = int(etape[:2])
            if numeros and num not in numeros:
                continue
            print(f"\n=== Étape {etape} ===")
            t0 = time.time()
            charger_module(ICI / etape).executer(con)
            print(f"--- terminé en {time.time() - t0:.0f} s")
    finally:
        con.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ETL MIMIC-IV demo -> OMOP CDM 5.4 (DuckDB)")
    parser.add_argument("etapes", nargs="*", type=int,
                        help="numéros des étapes à lancer (par défaut : toutes)")
    parser.add_argument("--reset", action="store_true",
                        help="supprime warehouse.duckdb avant de tout reconstruire depuis zéro")
    args = parser.parse_args()
    if args.reset and args.etapes:
        parser.error("--reset reconstruit tout : ne pas l'utiliser avec des numéros d'étapes")
    main(args.etapes or None, reset=args.reset)
