"""Étape 7 : alimentation des tables cliniques OMOP à partir des tables MIMIC (schéma src).

Entrée  : src.* (étape 3) + etl_map.icd_cibles / ndc_cibles / usagi_cibles (étape 6)
Sortie  : tables cliniques OMOP remplies dans "cdm" :
          person, observation_period, visit_occurrence, visit_detail, death,
          condition_occurrence, procedure_occurrence, drug_exposure, measurement,
          observation, cdm_source

Un fichier .sql par table, exécutés dans l'ordre de leur numéro (00_, 01_, ...).
Chaque fichier commence par vider sa table (DELETE) : l'étape est relançable sans doublons.
Doit tourner APRÈS l'étape 6 (elle a besoin des tables de cibles vérifiées).

Identifiants : on garde les identifiants MIMIC quand ils existent
    person_id = subject_id, visit_occurrence_id = hadm_id, visit_detail_id = stay_id
ce qui permet de retrouver facilement la ligne source. Les autres identifiants
(condition_occurrence_id, measurement_id, ...) sont des numéros séquentiels.
"""
from pathlib import Path

from config import SCHEMA, lire_sql

# Dossier de ce script (là où se trouvent les .sql)
ICI = Path(__file__).parent

# Tables OMOP dont on affiche le bilan à la fin, dans l'ordre de chargement
TABLES_CLINIQUES = ["person", "observation_period", "visit_occurrence", "visit_detail", "death",
                    "condition_occurrence", "procedure_occurrence", "drug_exposure",
                    "measurement", "observation"]

# Pour chaque table : la colonne du concept standard (pour compter les lignes mappées)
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
        # Un fichier peut contenir plusieurs instructions (DELETE puis INSERT) :
        # DuckDB les exécute toutes, dans l'ordre.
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
