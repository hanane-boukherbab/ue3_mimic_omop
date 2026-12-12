/* =========================================================
   questionnaire.js – onglets « Questions & requêtes » et « Requête libre »
   Crée une carte par question (js/questions.js), exécute les requêtes
   avec DuckDB (js/base.js) et affiche le tableau, le graphique et,
   si besoin, le test de Fisher.
   ========================================================= */

/* Le moteur SQL (js/base.js) est chargé à part : si son chargement échoue,
   les cartes s'affichent quand même, avec un message qui explique pourquoi. */
let executer = null;
const etat = document.getElementById("etat-base");
let omopDisponible = false;

function erreurBase(message) {
  etat.textContent = message;
  etat.className = "etat erreur";
}

if (location.protocol === "file:") {
  // Page ouverte par double-clic sur index.html : le navigateur bloque la lecture des données
  erreurBase("Page ouverte par double-clic : fermer et lancer lancer.bat");
} else {
  import("./base.js")
    .then(function (module) { executer = module.executer; return module.pret; })
    .then(function (tables) {
      const schemas = [...new Set(tables.map(t => t.schema))];
      omopDisponible = schemas.includes("omop");
      if (tables.length === 0) return erreurBase("Aucune table : lancer la partie E du notebook");
      etat.textContent = "Entrepôt chargé : " + tables.length + " tables (" + schemas.join(", ") + ")";
      etat.className = "etat ok";
    })
    .catch(function (erreur) {
      console.error(erreur);
      erreurBase("Moteur SQL non chargé : vérifier la connexion Internet (détail : touche F12, onglet Console)");
    });
}

/* ---------- Affichage d'un résultat : tableau + graphique éventuel + Fisher éventuel ---------- */
const graphiquesQuestions = {};

function afficherResultat(zone, resultat, duree, question, cle) {
  const { colonnes, lignes } = resultat;

  // Tableau HTML
  let html = "<p class='meta'>" + lignes.length + " ligne(s) · " + duree + " ms</p>";
  html += "<div class='tableau-defilant'><table><tr>" + colonnes.map(c => "<th>" + c + "</th>").join("") + "</tr>";
  lignes.slice(0, 200).forEach(function (ligne) {
    html += "<tr>" + ligne.map(v => "<td>" + (v === null ? "–" : v) + "</td>").join("") + "</tr>";
  });
  html += "</table></div>";
  if (lignes.length > 200) html += "<p class='meta'>Seules les 200 premières lignes sont affichées.</p>";

  // Test de Fisher : 2 lignes, colonnes [groupe, oui, non]
  if (question && question.fisher && lignes.length === 2) {
    const [a, b] = [lignes[0][1], lignes[0][2]];
    const [c, d] = [lignes[1][1], lignes[1][2]];
    const f = testFisher(a, b, c, d);
    const or = f.oddsRatio === null ? "non calculable" : f.oddsRatio.toFixed(2);
    html += "<p class='fisher'>Test exact de Fisher : odds ratio = " + or + " ; p = " + f.p.toFixed(3) +
      (f.p < 0.05 ? " (significatif)" : " (non significatif)") + "</p>";
  }

  // Emplacement du graphique
  if (question && question.graphique) html += "<div class='zone-graphique'><canvas></canvas></div>";
  zone.innerHTML = html;

  // Graphique en barres
  if (question && question.graphique) {
    const ix = colonnes.indexOf(question.graphique.x);
    const iy = colonnes.indexOf(question.graphique.y);
    if (ix >= 0 && iy >= 0) {
      if (graphiquesQuestions[cle]) graphiquesQuestions[cle].destroy();
      graphiquesQuestions[cle] = new Chart(zone.querySelector("canvas"), {
        type: "bar",
        data: {
          labels: lignes.map(l => String(l[ix])),
          datasets: [{ label: question.graphique.y, data: lignes.map(l => l[iy]), backgroundColor: "#2370cd", borderRadius: 4 }]
        },
        options: { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, title: { display: true, text: question.graphique.y } } } }
      });
    }
  }
}

async function lancer(sql, zone, question, cle) {
  if (!executer || !etat.classList.contains("ok")) {
    zone.innerHTML = "<p class='erreur-sql'>L'entrepôt n'est pas chargé : " + etat.textContent + "</p>";
    return;
  }
  zone.innerHTML = "<p class='meta'>Exécution…</p>";
  try {
    const debut = performance.now();
    const resultat = await executer(sql);
    afficherResultat(zone, resultat, Math.round(performance.now() - debut), question, cle);
  } catch (erreur) {
    zone.innerHTML = "<p class='erreur-sql'>Erreur : " + erreur.message + "</p>";
  }
}

/* ---------- Création des cartes de questions ---------- */
const liste = document.getElementById("liste-questions");

window.QUESTIONS.forEach(function (q, i) {
  const carte = document.createElement("article");
  carte.className = "carte-question";
  carte.innerHTML =
    "<div class='numero'>Q" + (i + 1) + "</div>" +
    "<h2>" + q.titre + "</h2>" +
    "<p class='explication'>" + q.explication + "</p>" +
    "<div class='versions'>" +
    "  <button class='version actif' data-version='source'><span class='badge mimic'>Codes sources MIMIC</span></button>" +
    (q.omop ? "  <button class='version' data-version='omop'><span class='badge omop'>OMOP standardisé</span></button>" : "") +
    "</div>" +
    "<details><summary>Voir / modifier la requête SQL</summary>" +
    "  <textarea class='editeur' spellcheck='false'></textarea></details>" +
    "<div class='actions'><button class='bouton principal executer'>Exécuter la requête</button></div>" +
    "<div class='resultat'></div>";
  liste.appendChild(carte);

  const editeur = carte.querySelector(".editeur");
  const zone = carte.querySelector(".resultat");
  let version = "source";
  editeur.value = q.source;

  // Changer de version (sources / OMOP)
  carte.querySelectorAll(".version").forEach(function (bouton) {
    bouton.addEventListener("click", function () {
      carte.querySelectorAll(".version").forEach(b => b.classList.remove("actif"));
      bouton.classList.add("actif");
      version = bouton.dataset.version;
      editeur.value = version === "omop" ? q.omop : q.source;
      zone.innerHTML = "";
    });
  });

  // Exécuter
  carte.querySelector(".executer").addEventListener("click", function () {
    if (version === "omop" && !omopDisponible) {
      zone.innerHTML = "<p class='erreur-sql'>L'entrepôt OMOP n'est pas encore chargé : " +
        "relancer la partie E du notebook une fois l'entrepôt disponible.</p>";
      return;
    }
    lancer(editeur.value, zone, q, "q" + i);
  });
});

/* ---------- Requête libre ---------- */
document.getElementById("executer-libre").addEventListener("click", function () {
  lancer(document.getElementById("sql-libre").value, document.getElementById("resultat-libre"), null, "libre");
});
document.getElementById("lister-tables").addEventListener("click", function () {
  const sql = "SELECT schema_name AS schema, table_name AS nom_table, estimated_size AS lignes\n" +
              "FROM duckdb_tables() ORDER BY schema, nom_table;";
  document.getElementById("sql-libre").value = sql;
  lancer(sql, document.getElementById("resultat-libre"), null, "libre");
});
