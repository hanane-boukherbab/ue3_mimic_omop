"""Lance l'ETL complet, étape par étape, dans l'ordre des dossiers numérotés.

Utilisation (depuis le dossier "Mini projet") :
    python etl/run_etl.py          -> toutes les étapes (1 à 7)
    python etl/run_etl.py 5 6      -> seulement les étapes 5 et 6
    python etl/run_etl.py --reset  -> supprime warehouse.duckdb puis reconstruit tout depuis zéro

Principe :
    - chaque étape est un fichier .py rangé dans un dossier numéroté (01_..., 02_..., ...)
    - chaque fichier d'étape contient une fonction executer(con)
    - ce script ouvre UNE connexion DuckDB et la passe à chaque étape, l'une après l'autre
    - toutes les étapes sont "relançables" : on peut les rejouer sans créer de doublons
"""
import argparse
import importlib.util
import time
from pathlib import Path

import duckdb

from config import CHEMIN_BASE

# Dossier où se trouve ce script (= etl/)
ICI = Path(__file__).parent

# Liste ordonnée des étapes. Les 2 premiers caractères du chemin = numéro de l'étape.
# Pour ajouter une étape : créer un dossier 07_xxx/ avec un fichier contenant executer(con),
# puis l'ajouter à cette liste.
ETAPES = [
    "01_schema_omop/creer_schema.py",                   # crée les tables OMOP vides
    "02_mappings_usagi/charger_usagi.py",               # mappings Usagi -> cdm.source_to_concept_map
    "03_source_mimic/charger_source.py",                # données brutes MIMIC -> schéma src
    "04_mappings_directs/charger_mappings_directs.py",  # mappings ICD/NDC hors Usagi -> etl_map
    "05_vocabulaire_athena/charger_athena.py",          # vocabulaire Athena -> cdm.concept, etc.
    "06_tables_cibles/creer_cibles.py",                 # vérifie les cibles ICD/NDC/Usagi -> etl_map.*_cibles
    "07_tables_cliniques/charger_cliniques.py",         # src -> tables cliniques OMOP (person, drug_exposure...)
]


def charger_module(chemin):
    """Importe un fichier .py à partir de son chemin.

    Nécessaire car les noms de dossiers commencent par un chiffre (01_schema_omop...),
    ce qui interdit un "import" Python classique.
    """
    spec = importlib.util.spec_from_file_location(chemin.stem, chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def supprimer_base():
    """Supprime warehouse.duckdb (et son journal .wal) pour repartir d'une base vide."""
    for f in [CHEMIN_BASE, CHEMIN_BASE.with_name(CHEMIN_BASE.name + ".wal")]:
        if f.exists():
            f.unlink()   # échoue si la base est ouverte ailleurs (notebook, DBeaver...) : la fermer
            print("Supprimé :", f)


def main(numeros=None, reset=False):
    """Exécute les étapes demandées (toutes si numeros est None).

    reset=True : supprime d'abord l'entrepôt existant (uniquement avec toutes les étapes).
    """
    if reset:
        supprimer_base()
    # Crée data/processed/ s'il n'existe pas encore
    CHEMIN_BASE.parent.mkdir(parents=True, exist_ok=True)
    # Ouvre (ou crée) le fichier warehouse.duckdb
    con = duckdb.connect(str(CHEMIN_BASE))
    try:
        for etape in ETAPES:
            num = int(etape[:2])                 # "01_schema..." -> 1
            if numeros and num not in numeros:   # étape non demandée -> on saute
                continue
            print(f"\n=== Étape {etape} ===")
            t0 = time.time()
            # Importe le fichier de l'étape et appelle sa fonction executer(con)
            charger_module(ICI / etape).executer(con)
            print(f"--- terminé en {time.time() - t0:.0f} s")
    finally:
        # Ferme toujours la base, même en cas d'erreur (sinon le fichier reste verrouillé)
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ETL MIMIC-IV demo -> OMOP CDM 5.4 (DuckDB)")
    parser.add_argument("etapes", nargs="*", type=int,
                        help="numéros des étapes à lancer (par défaut : toutes)")
    parser.add_argument("--reset", action="store_true",
                        help="supprime warehouse.duckdb avant de tout reconstruire depuis zéro")
    args = parser.parse_args()
    # --reset avec seulement quelques étapes laisserait une base incomplète : on l'interdit.
    if args.reset and args.etapes:
        parser.error("--reset reconstruit tout : ne pas l'utiliser avec des numéros d'étapes")
    # Liste vide -> None -> toutes les étapes.
    main(args.etapes or None, reset=args.reset)
