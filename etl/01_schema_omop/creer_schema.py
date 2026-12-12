"""Étape 1 : création du schéma OMOP CDM 5.4 (DDL officiel OHDSI) dans DuckDB.

Entrée  : le script SQL officiel OHDSI, rangé dans ce dossier (config.CHEMIN_DDL)
Sortie  : toutes les tables OMOP, VIDES, dans le schéma "cdm"
          (person, visit_occurrence, condition_occurrence, drug_exposure, concept,
           source_to_concept_map, etc.)

Les tables sont remplies par les étapes suivantes.
"""
import re

from config import SCHEMA, CHEMIN_DDL


def run_ddl(con, sql, schema, replacements=None):
    """Adapte un DDL officiel (PostgreSQL / OMOP) et l'exécute dans DuckDB, dans `schema`.

    Renvoie (nombre de tables créées, nombre d'index ignorés).
    """
    # --- 1) Nettoyage du script pour qu'il passe dans DuckDB -----------------
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.S)                          # commentaires /* ... */
    sql = "\n".join(re.sub(r"--.*$", "", line) for line in sql.splitlines())  # commentaires --
    sql = re.sub(r"(?i)\bserial\b", "INTEGER", sql)                          # SERIAL -> INTEGER (DuckDB)
    sql = re.sub(r"(?i)default\s*\(\s*(\d+)\s*\)", r"DEFAULT \1", sql)       # default (1) -> DEFAULT 1
    # Remplacements libres, ex. "@cdmDatabaseSchema" -> "cdm"
    for a, b in (replacements or {}).items():
        sql = sql.replace(a, b)

    # --- 2) Création du schéma et positionnement dedans ----------------------
    con.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"').fetchall()
    con.execute(f'SET search_path = "{schema}"').fetchall()  # les CREATE TABLE sans préfixe iront dans ce schéma

    # --- 3) Exécution instruction par instruction (séparées par ";") --------
    tables = idx_skipped = 0
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        try:
            con.execute(stmt).fetchall()
            if stmt.lower().lstrip().startswith("create table"):
                tables += 1
        except Exception as e:
            # Un index qui échoue n'est pas grave (on le compte et on continue) ;
            # toute autre erreur (ex. une table) arrête l'ETL avec un message clair.
            if "index" in stmt.lower()[:25]:
                idx_skipped += 1
            else:
                raise RuntimeError(f"Échec DDL [{stmt[:70]}...] : {e}")

    # On revient au schéma par défaut pour ne pas perturber les étapes suivantes
    con.execute('SET search_path = "main"').fetchall()
    return tables, idx_skipped


def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    # Si la table source_to_concept_map existe déjà, le schéma a déjà été créé :
    # on ne recrée rien (sinon on effacerait le vocabulaire déjà chargé, très long à recharger).
    deja = con.execute("""SELECT count(*) FROM information_schema.tables
                          WHERE table_schema = ? AND table_name = 'source_to_concept_map'""",
                       [SCHEMA]).fetchall()[0][0]
    if deja:
        print(f"Schéma {SCHEMA} déjà présent : création ignorée "
              f"(pour tout recréer : python etl/run_etl.py --reset).")
        return
    # Lecture du DDL local puis exécution ; @cdmDatabaseSchema est le "trou" prévu par OHDSI
    # pour le nom du schéma.
    n_omop, _ = run_ddl(con, CHEMIN_DDL.read_text(encoding="utf-8"), SCHEMA,
                        replacements={"@cdmDatabaseSchema": SCHEMA})
    print(n_omop, "tables OMOP créées dans", SCHEMA)
