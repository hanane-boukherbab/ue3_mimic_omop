"""Étape 5 : copie du vocabulaire Athena dans le schéma cdm.

Entrée  : le vocabulaire téléchargé depuis Athena, dans data/external/vocab_athena/, au choix :
            - omop_vocab.sqlite (config.CHEMIN_ATHENA) : utilisé en priorité s'il existe ;
            - sinon les CSV d'Athena tels quels : CONCEPT.csv, CONCEPT_RELATIONSHIP.csv, ...
              (fichiers séparés par des tabulations, dates au format AAAAMMJJ)
Sortie  : tables de vocabulaire OMOP remplies dans "cdm" (concept, concept_relationship, ...)

C'est l'étape la plus longue (concept_relationship et concept_ancestor sont très gros).
Pour ne relancer que la suite sans la refaire :  python etl/run_etl.py 6 7
"""
import time

from config import CHEMIN_ATHENA, DOSSIER_VOCAB, SCHEMA

# Tables du vocabulaire OMOP à copier (toutes existent déjà, vides, depuis l'étape 1)
TABLES_VOCAB = ["vocabulary", "domain", "concept_class", "relationship",
                "concept", "concept_relationship", "concept_ancestor", "concept_synonym"]

# Colonnes de dates dans les CSV Athena (écrites AAAAMMJJ, ex. 20991231)
DATES_CSV = {
    "concept":              ["valid_start_date", "valid_end_date"],
    "concept_relationship": ["valid_start_date", "valid_end_date"],
}


def source_csv(table):
    """Expression SQL qui lit le CSV Athena d'une table (ex. CONCEPT.csv pour concept).

    all_varchar : tout est lu en texte (les codes gardent leurs zéros en tête) ; DuckDB convertit
    ensuite chaque colonne vers le type de la table OMOP au moment de l'INSERT.
    quote='' : Athena n'entoure pas les textes de guillemets, un " dans un libellé est un caractère normal.
    """
    fichier = (DOSSIER_VOCAB / f"{table.upper()}.csv").as_posix()
    dates = ", ".join(f"'{c}': 'DATE'" for c in DATES_CSV.get(table, []))
    return (f"read_csv('{fichier}', delim='\t', quote='', escape='', header=true, "
            f"all_varchar=true, dateformat='%Y%m%d', types={{{dates}}})")


def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    if CHEMIN_ATHENA.exists():
        # Extension DuckDB qui permet de lire directement une base SQLite
        con.execute("INSTALL sqlite; LOAD sqlite;").fetchall()
        # Détacher 'athena' s'il est déjà attaché, pour pouvoir relancer
        try:
            con.execute("DETACH athena").fetchall()
        except Exception:
            pass  # pas attaché -> rien à faire
        # On "branche" le fichier SQLite sous le nom "athena", en lecture seule :
        # ses tables deviennent accessibles en SQL comme athena.concept, athena.vocabulary, etc.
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
        con.execute(f"DELETE FROM {SCHEMA}.{t}").fetchall()  # relançable sans doublons
        # Copie -> DuckDB ; BY NAME associe les colonnes par nom
        con.execute(f"INSERT INTO {SCHEMA}.{t} BY NAME SELECT * FROM {source(t)}").fetchall()
        # Contrôle : nombre de lignes copiées et durée
        n = con.execute(f"SELECT count(*) FROM {SCHEMA}.{t}").fetchall()[0][0]
        print(f"{t:22s}{n:>12,} lignes  ({time.time() - t0:.0f} s)")

    if CHEMIN_ATHENA.exists():
        # On débranche le fichier SQLite (il n'est plus nécessaire)
        con.execute("DETACH athena").fetchall()
