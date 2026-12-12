"""Étape 5 : copie du vocabulaire Athena dans le schéma cdm."""
import time

from config import CHEMIN_ATHENA, DOSSIER_VOCAB, SCHEMA

TABLES_VOCAB = ["vocabulary", "domain", "concept_class", "relationship",
                "concept", "concept_relationship", "concept_ancestor", "concept_synonym"]

DATES_CSV = {
    "concept":              ["valid_start_date", "valid_end_date"],
    "concept_relationship": ["valid_start_date", "valid_end_date"],
}

def source_csv(table):
    """Expression SQL qui lit le CSV Athena d'une table (ex. CONCEPT.csv pour concept)."""
    fichier = (DOSSIER_VOCAB / f"{table.upper()}.csv").as_posix()
    dates = ", ".join(f"'{c}': 'DATE'" for c in DATES_CSV.get(table, []))
    return (f"read_csv('{fichier}', delim='\t', quote='', escape='', header=true, "
            f"all_varchar=true, dateformat='%Y%m%d', types={{{dates}}})")

def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    if CHEMIN_ATHENA.exists():
        con.execute("INSTALL sqlite; LOAD sqlite;").fetchall()
        try:
            con.execute("DETACH athena").fetchall()
        except Exception:
            pass
        con.execute(f"ATTACH '{CHEMIN_ATHENA.as_posix()}' AS athena (TYPE sqlite, READ_ONLY)").fetchall()
        source = lambda t: f"athena.{t}"
        print("Source :", CHEMIN_ATHENA)
    else:
        manquants = [f"{t.upper()}.csv" for t in TABLES_VOCAB
                     if not (DOSSIER_VOCAB / f"{t.upper()}.csv").exists()]
        if manquants:
            raise FileNotFoundError(
                f"Vocabulaire Athena introuvable dans {DOSSIER_VOCAB} : ni {CHEMIN_ATHENA.name}, "
                f"ni les CSV {', '.join(manquants)} (voir README, section Vocabulaires).")
        source = source_csv
        print("Source : CSV Athena dans", DOSSIER_VOCAB)

    for t in TABLES_VOCAB:
        t0 = time.time()
        con.execute(f"DELETE FROM {SCHEMA}.{t}").fetchall()
        con.execute(f"INSERT INTO {SCHEMA}.{t} BY NAME SELECT * FROM {source(t)}").fetchall()
        n = con.execute(f"SELECT count(*) FROM {SCHEMA}.{t}").fetchall()[0][0]
        print(f"{t:22s}{n:>12,} lignes  ({time.time() - t0:.0f} s)")

    if CHEMIN_ATHENA.exists():
        con.execute("DETACH athena").fetchall()
