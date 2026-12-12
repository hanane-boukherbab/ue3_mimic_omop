"""Affiche le nombre de lignes de chaque table de l'entrepôt, pour comparer avec le README.

Utilisation (depuis le dossier "Mini projet") :
    python etl/compter_lignes.py
"""
import duckdb

from config import CHEMIN_BASE

# read_only : on ne modifie rien, et le notebook peut rester ouvert en même temps
con = duckdb.connect(str(CHEMIN_BASE), read_only=True)
tables = con.execute("""SELECT table_schema, table_name FROM information_schema.tables
                        WHERE table_schema IN ('cdm', 'src', 'etl_map')
                        ORDER BY 1, 2""").fetchall()
for schema, table in tables:
    n = con.execute(f"SELECT count(*) FROM {schema}.{table}").fetchall()[0][0]
    if n:  # les tables OMOP non utilisées (vides) ne sont pas affichées
        print(f"{schema + '.' + table:36s}{n:>12,}")
con.close()
