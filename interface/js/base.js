/* ===== base.js – l'entrepôt interrogeable directement dans le navigateur ===== */

import * as duckdb from "https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.32.0/+esm";

let db = null;
let connexion = null;

export const pret = (async function () {
  // 1. Démarrer DuckDB dans un "worker" (tâche de fond du navigateur)
  const bundle = await duckdb.selectBundle(duckdb.getJsDelivrBundles());
  const workerUrl = URL.createObjectURL(
    new Blob([`importScripts("${bundle.mainWorker}");`], { type: "text/javascript" }));
  db = new duckdb.AsyncDuckDB(new duckdb.VoidLogger(), new Worker(workerUrl));
  await db.instantiate(bundle.mainModule, bundle.pthreadWorker);
  URL.revokeObjectURL(workerUrl);
  connexion = await db.connect();

  // 2. Créer les schémas (mimic, etude, omop) et charger chaque table depuis son fichier CSV
  const tables = window.DONNEES.tables || [];
  for (const schema of new Set(tables.map(t => t.schema))) {
    await connexion.query(`CREATE SCHEMA IF NOT EXISTS ${schema}`);
  }
  for (const t of tables) {
    const reponse = await fetch("data/tables/" + t.fichier);
    const octets = new Uint8Array(await reponse.arrayBuffer());
    await db.registerFileBuffer(t.fichier, octets);
    await connexion.query(`CREATE TABLE ${t.schema}.${t.table} AS SELECT * FROM read_csv_auto('${t.fichier}')`);
  }
  return tables;
})();

export async function executer(sql) {
  await pret;
  const resultat = await connexion.query(sql);
  const champs = resultat.schema.fields;
  const colonnes = champs.map(c => c.name);
  const lignes = resultat.toArray().map(ligne =>
    champs.map(c => convertir(ligne[c.name], c.type)));
  return { colonnes, lignes };
}

function convertir(valeur, type) {
  if (valeur === null || valeur === undefined) return null;
  const nomType = String(type);
  if (typeof valeur === "bigint") return Number(valeur);
  if (nomType.startsWith("Timestamp") || nomType.startsWith("Date")) {
    return new Date(Number(valeur)).toISOString().slice(0, 16).replace("T", " ");
  }
  if (nomType.startsWith("Decimal")) return Number(String(valeur)) / 10 ** type.scale;
  if (typeof valeur === "object") return String(valeur);
  return valeur;
}
