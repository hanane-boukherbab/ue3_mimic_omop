/* =========================================================
   app.js – fonctionnement de l'interface
   1. Onglets   2. Vue d'ensemble   3. Néphrotoxiques   4. Dossier patient
   Les données viennent de data/donnees.js (variable window.DONNEES).
   ========================================================= */

const DONNEES = window.DONNEES;
const PATIENTS = DONNEES.patients;

// Couleurs des stades : gris = pas d'IRA, bleu de plus en plus foncé = stade 1 à 3
const COULEURS_STADES = ["#d9d9d9", "#9dc8f7", "#2370cd", "#0e3d7e"];
const NOMS_STADES = ["Pas d'IRA", "Stade 1", "Stade 2", "Stade 3"];

// Les graphiques sont gardés ici pour pouvoir les effacer avant de les redessiner
const graphiques = {};
function dessiner(id, configuration) {
  if (graphiques[id]) graphiques[id].destroy();
  graphiques[id] = new Chart(document.getElementById(id), configuration);
}

document.getElementById("source").textContent = DONNEES.source;


/* =========================================================
   1. ONGLETS
   ========================================================= */
document.querySelectorAll(".onglet").forEach(function (bouton) {
  bouton.addEventListener("click", function () {
    document.querySelectorAll(".onglet").forEach(b => b.classList.remove("actif"));
    document.querySelectorAll(".section").forEach(s => s.classList.remove("active"));
    bouton.classList.add("actif");
    document.getElementById(bouton.dataset.onglet).classList.add("active");
    // Un graphique dessiné dans un onglet caché a une taille nulle :
    // on redessine tout quand l'onglet devient visible.
    toutMettreAJour();
  });
});

// Critères KDIGO cochés dans l'onglet 1 (utilisés dans tous les onglets)
function criteresCoches() {
  const criteres = { diurese: false, creatinine: false, dialyse: false };
  document.querySelectorAll(".critere").forEach(c => { criteres[c.value] = c.checked; });
  return criteres;
}


/* =========================================================
   2. VUE D'ENSEMBLE
   ========================================================= */
function majVueEnsemble() {
  const sexe = document.getElementById("filtre-sexe").value;
  const criteres = criteresCoches();
  const liste = PATIENTS.filter(p => sexe === "tous" || p.sexe === sexe);

  // Compter les patients par stade
  const parStade = [0, 0, 0, 0];
  liste.forEach(p => { parStade[stadeKdigo(p, criteres).stade] += 1; });
  const nbIra = parStade[1] + parStade[2] + parStade[3];
  const nbDialyse = liste.filter(p => p.dialyse_h !== null).length;

  // Chiffres clés
  document.getElementById("kpi-patients").textContent = liste.length;
  document.getElementById("kpi-ira").textContent = nbIra + " (" + pourcentage(nbIra, liste.length) + ")";
  document.getElementById("kpi-stade3").textContent = parStade[3] + " (" + pourcentage(parStade[3], liste.length) + ")";
  document.getElementById("kpi-dialyse").textContent = nbDialyse + " (" + pourcentage(nbDialyse, liste.length) + ")";

  // Graphique en barres des stades
  dessiner("graph-stades", {
    type: "bar",
    data: {
      labels: NOMS_STADES,
      datasets: [{ label: "Patients", data: parStade, backgroundColor: COULEURS_STADES, borderRadius: 4 }]
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, title: { display: true, text: "Nombre de patients" } } }
    }
  });

  // Tableau de description
  const ages = liste.map(p => p.age);
  const durees = liste.map(p => p.duree_rea_h / 24);
  const nbFemmes = liste.filter(p => p.sexe === "F").length;
  const nbVanco = liste.filter(p => p.expositions["Vancomycine"]).length;
  const lignes = [
    ["Âge médian (années)", ages.length ? mediane(ages).toFixed(0) : "–"],
    ["Femmes", nbFemmes + " (" + pourcentage(nbFemmes, liste.length) + ")"],
    ["Durée médiane en réa (jours)", durees.length ? mediane(durees).toFixed(1) : "–"],
    ["IRA (stade ≥ 1)", nbIra + " (" + pourcentage(nbIra, liste.length) + ")"],
    ["Stade 1 / 2 / 3", parStade[1] + " / " + parStade[2] + " / " + parStade[3]],
    ["Vancomycine IV dans la fenêtre", nbVanco + " (" + pourcentage(nbVanco, liste.length) + ")"]
  ];
  document.getElementById("tableau-population").innerHTML =
    lignes.map(l => "<tr><th>" + l[0] + "</th><td class='nombre'>" + l[1] + "</td></tr>").join("");
}

document.getElementById("filtre-sexe").addEventListener("change", toutMettreAJour);
document.querySelectorAll(".critere").forEach(c => c.addEventListener("change", toutMettreAJour));


/* =========================================================
   3. NÉPHROTOXIQUES
   ========================================================= */
// Créer une case à cocher par classe (les diurétiques ne sont pas cochés par défaut)
const zoneClasses = document.getElementById("liste-classes");
DONNEES.classes.forEach(function (classe) {
  const coche = classe.startsWith("Diurétiques") ? "" : "checked";
  zoneClasses.insertAdjacentHTML("beforeend",
    "<label><input type='checkbox' class='classe' value=\"" + classe + "\" " + coche + "> " + classe + "</label>");
});
document.querySelectorAll(".classe").forEach(c => c.addEventListener("change", majNephro));

function majNephro() {
  const criteres = criteresCoches();
  const classes = [...document.querySelectorAll(".classe:checked")].map(c => c.value);

  // Un patient est exposé s'il a reçu au moins une des classes cochées
  const exposes = [], nonExposes = [];
  PATIENTS.forEach(function (p) {
    const estExpose = classes.some(classe => p.expositions[classe]);
    (estExpose ? exposes : nonExposes).push(stadeKdigo(p, criteres).stade);
  });

  // Pourcentage de chaque stade dans chaque groupe (barres empilées à 100 %)
  const jeux = NOMS_STADES.map(function (nom, s) {
    return {
      label: nom,
      backgroundColor: COULEURS_STADES[s],
      data: [exposes, nonExposes].map(g => g.length ? 100 * g.filter(x => x === s).length / g.length : 0)
    };
  });
  dessiner("graph-nephro", {
    type: "bar",
    data: { labels: ["Exposés (n = " + exposes.length + ")", "Non exposés (n = " + nonExposes.length + ")"], datasets: jeux },
    options: {
      indexAxis: "y",
      scales: { x: { stacked: true, max: 100, title: { display: true, text: "% des patients du groupe" } }, y: { stacked: true } },
      plugins: { tooltip: { callbacks: { label: c => c.dataset.label + " : " + c.raw.toFixed(0) + " %" } } }
    }
  });

  // Tableau croisé exposition × IRA et test de Fisher
  const a = exposes.filter(s => s >= 1).length, b = exposes.length - a;
  const c = nonExposes.filter(s => s >= 1).length, d = nonExposes.length - c;
  document.getElementById("tableau-croise").innerHTML =
    "<tr><th></th><th>IRA</th><th>Pas d'IRA</th><th>% IRA</th></tr>" +
    "<tr><th>Exposés</th><td class='nombre'>" + a + "</td><td class='nombre'>" + b + "</td><td class='nombre'>" + pourcentage(a, a + b) + "</td></tr>" +
    "<tr><th>Non exposés</th><td class='nombre'>" + c + "</td><td class='nombre'>" + d + "</td><td class='nombre'>" + pourcentage(c, c + d) + "</td></tr>";

  const fisher = testFisher(a, b, c, d);
  const or = fisher.oddsRatio === null ? "non calculable" : fisher.oddsRatio.toFixed(2);
  document.getElementById("resultat-fisher").textContent =
    "Odds ratio = " + or + " ; p = " + fisher.p.toFixed(3) + (fisher.p < 0.05 ? " (significatif)" : " (non significatif)");
}


/* =========================================================
   4. DOSSIER PATIENT
   ========================================================= */
const choixPatient = document.getElementById("choix-patient");

function remplirListePatients() {
  const criteres = criteresCoches();
  const iraSeule = document.getElementById("filtre-ira-seule").checked;
  const actuel = choixPatient.value;
  choixPatient.innerHTML = "";
  PATIENTS.forEach(function (p) {
    const k = stadeKdigo(p, criteres);
    if (iraSeule && k.stade === 0) return;
    const texte = p.id + " – " + p.sexe + ", " + p.age + " ans – " + (k.stade ? "IRA stade " + k.stade : "pas d'IRA");
    choixPatient.insertAdjacentHTML("beforeend", "<option value='" + p.id + "'>" + texte + "</option>");
  });
  if ([...choixPatient.options].some(o => o.value === actuel)) choixPatient.value = actuel;
}

// Ligne verticale rouge pointillée à l'heure de l'IRA (deux points reliés)
function ligneIra(heure, yMin, yMax) {
  return {
    type: "line", label: "Première IRA", data: [{ x: heure, y: yMin }, { x: heure, y: yMax }],
    borderColor: "#c62828", borderDash: [6, 4], borderWidth: 2, pointRadius: 0
  };
}

function majPatient() {
  const p = PATIENTS.find(x => String(x.id) === choixPatient.value);
  if (!p) return;
  const k = stadeKdigo(p, criteresCoches());

  // Fiche résumée
  document.getElementById("fiche-patient").innerHTML =
    "<div><b>Patient</b>" + p.id + " (" + p.sexe + ", " + p.age + " ans)</div>" +
    "<div><b>Séjour en réanimation</b>" + (p.duree_rea_h / 24).toFixed(1) + " jours</div>" +
    "<div><b>IRA</b>" + (k.stade ? "Stade " + k.stade + " à H" + Math.round(k.debut_h) : "Pas d'IRA") + "</div>" +
    "<div><b>Dialyse</b>" + (p.dialyse_h !== null ? "Oui, à H" + Math.round(p.dialyse_h) : "Non") + "</div>";

  // Même échelle horizontale pour les trois graphiques
  const xMin = Math.min(0, ...p.creatinine.map(v => v[0]));
  const xMax = p.duree_rea_h;
  const axeX = { type: "linear", min: xMin, max: xMax, title: { display: true, text: "Heures depuis l'entrée en réanimation" } };

  // Créatinine
  const creat = p.creatinine.map(v => ({ x: v[0], y: v[1] }));
  const jeuxCreat = [{ type: "line", label: "Créatinine", data: creat, borderColor: "#2370cd", backgroundColor: "#2370cd", pointRadius: 4, tension: 0.2 }];
  const yMaxCreat = Math.max(1, ...creat.map(v => v.y)) * 1.1;
  if (k.debut_h !== null) jeuxCreat.push(ligneIra(k.debut_h, 0, yMaxCreat));
  dessiner("graph-creat", {
    data: { datasets: jeuxCreat },
    options: { scales: { x: axeX, y: { beginAtZero: true, max: yMaxCreat } } }
  });

  // Diurèse
  const urine = p.diurese.map(v => ({ x: v[0], y: v[1] }));
  const jeuxUrine = [{ type: "scatter", label: "Diurèse (mL)", data: urine, backgroundColor: "#0e3d7e", pointRadius: 3 }];
  const yMaxUrine = Math.max(100, ...urine.map(v => v.y)) * 1.1;
  if (k.debut_h !== null) jeuxUrine.push(ligneIra(k.debut_h, 0, yMaxUrine));
  dessiner("graph-urine", {
    data: { datasets: jeuxUrine },
    options: { scales: { x: axeX, y: { beginAtZero: true, max: yMaxUrine } } }
  });

  // Médicaments : une barre horizontale par prescription, de son début à sa fin
  const libelles = [...new Set(p.medicaments.map(m => m.classe))];
  dessiner("graph-medic", {
    type: "bar",
    data: {
      labels: libelles.length ? libelles : ["Aucun"],
      datasets: [{
        label: "Prescription",
        data: p.medicaments.map(m => ({ x: [m.debut_h, Math.max(m.fin_h, m.debut_h + 1)], y: m.classe, nom: m.nom, voie: m.voie })),
        backgroundColor: p.medicaments.map(m => m.classe.startsWith("Diurétiques") ? "#bdbdbd" : "#f47230"),
        borderSkipped: false, borderRadius: 4
      }]
    },
    options: {
      indexAxis: "y",
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: c => c.raw.nom + " (" + c.raw.voie + ") : H" + Math.round(c.raw.x[0]) + " → H" + Math.round(c.raw.x[1]) } }
      },
      scales: { x: axeX }
    }
  });
}

choixPatient.addEventListener("change", majPatient);
document.getElementById("filtre-ira-seule").addEventListener("change", function () { remplirListePatients(); majPatient(); });


/* =========================================================
   MISE À JOUR GÉNÉRALE
   Appelée au démarrage et à chaque changement de critère KDIGO
   ========================================================= */
function toutMettreAJour() {
  majVueEnsemble();
  majNephro();
  remplirListePatients();
  majPatient();
}
toutMettreAJour();
