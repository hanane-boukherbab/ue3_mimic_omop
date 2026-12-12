"""Étape 7 : alimentation des tables cliniques OMOP à partir des tables MIMIC (schéma src)."""
from pathlib import Path

from config import SCHEMA, lire_sql

ICI = Path(__file__).parent

TABLES_CLINIQUES = ["person", "observation_period", "visit_occurrence", "visit_detail", "death",
                    "condition_occurrence", "procedure_occurrence", "drug_exposure",
                    "measurement", "observation"]

COLONNE_CONCEPT = {
    "condition_occurrence": "condition_concept_id",
    "procedure_occurrence": "procedure_concept_id",
    "drug_exposure":        "drug_concept_id",
    "measurement":          "measurement_concept_id",
    "observation":          "observation_concept_id",
}

def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    # 1) Exécuter les fichiers SQL dans l'ordre (sorted -> 00_, 01_, 02_, ...)
    for fichier in sorted(ICI.glob("*.sql")):
        print(f"  {fichier.name}")
        con.execute(lire_sql(fichier)).fetchall()

    # 2) Bilan : nombre de lignes par table, et part des lignes avec un concept standard
    print()
    for t in TABLES_CLINIQUES:
        n = con.execute(f"SELECT count(*) FROM {SCHEMA}.{t}").fetchall()[0][0]
        ligne = f"{SCHEMA}.{t:22s}{n:>9,} lignes"
        if t in COLONNE_CONCEPT:
            mappes = con.execute(f"SELECT count(*) FROM {SCHEMA}.{t} "
                                 f"WHERE {COLONNE_CONCEPT[t]} <> 0").fetchall()[0][0]
            ligne += f"  ({mappes / n:.0%} avec un concept standard)" if n else ""
        print(ligne)
