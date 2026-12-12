"""Étape 1 : création du schéma OMOP CDM 5.4 (DDL officiel OHDSI) dans DuckDB."""
import re

from config import SCHEMA, CHEMIN_DDL

def run_ddl(con, sql, schema, replacements=None):
    """Adapte un DDL officiel (PostgreSQL / OMOP) et l'exécute dans DuckDB, dans `schema`."""
    # --- 1) Nettoyage du script pour qu'il passe dans DuckDB -----------------
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.S)
    sql = "\n".join(re.sub(r"--.*$", "", line) for line in sql.splitlines())
    sql = re.sub(r"(?i)\bserial\b", "INTEGER", sql)
    sql = re.sub(r"(?i)default\s*\(\s*(\d+)\s*\)", r"DEFAULT \1", sql)
    for a, b in (replacements or {}).items():
        sql = sql.replace(a, b)

    # --- 2) Création du schéma et positionnement dedans ----------------------
    con.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"').fetchall()
    con.execute(f'SET search_path = "{schema}"').fetchall()

    # --- 3) Exécution instruction par instruction (séparées par ";") --------
    tables = idx_skipped = 0
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        try:
            con.execute(stmt).fetchall()
            if stmt.lower().lstrip().startswith("create table"):
                tables += 1
        except Exception as e:
            if "index" in stmt.lower()[:25]:
                idx_skipped += 1
            else:
                raise RuntimeError(f"Échec DDL [{stmt[:70]}...] : {e}")

    con.execute('SET search_path = "main"').fetchall()
    return tables, idx_skipped

def executer(con):
    """Point d'entrée appelé par run_etl.py."""
    deja = con.execute("""SELECT count(*) FROM information_schema.tables
                          WHERE table_schema = ? AND table_name = 'source_to_concept_map'""",
                       [SCHEMA]).fetchall()[0][0]
    if deja:
        print(f"Schéma {SCHEMA} déjà présent : création ignorée "
              f"(pour tout recréer : python etl/run_etl.py --reset).")
        return
    n_omop, _ = run_ddl(con, CHEMIN_DDL.read_text(encoding="utf-8"), SCHEMA,
                        replacements={"@cdmDatabaseSchema": SCHEMA})
    print(n_omop, "tables OMOP créées dans", SCHEMA)
