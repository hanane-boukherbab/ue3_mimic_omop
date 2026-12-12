/* =========================================================
   calculs.js – fonctions de calcul utilisées par l'interface
   Aucune fonction ici ne touche à la page : elles prennent des
   données en entrée et renvoient un résultat.
   ========================================================= */

/* Stade KDIGO d'un patient selon les critères cochés.
   criteres = { diurese: true/false, creatinine: true/false, dialyse: true/false }
   Renvoie { stade: 0 à 3, debut_h: heure de la 1re IRA ou null } */
function stadeKdigo(patient, criteres) {
  let stade = 0;
  let heures = [];   // heures possibles de début de l'IRA

  if (criteres.diurese && patient.stade_uo !== null) {
    stade = Math.max(stade, patient.stade_uo);
    if (patient.ira_uo_h !== null) heures.push(patient.ira_uo_h);
  }
  if (criteres.creatinine && patient.stade_creat !== null) {
    stade = Math.max(stade, patient.stade_creat);
    if (patient.ira_creat_h !== null) heures.push(patient.ira_creat_h);
  }
  if (criteres.dialyse && patient.dialyse_h !== null) {
    stade = 3;                         // KDIGO : dialyse = stade 3
    heures.push(patient.dialyse_h);
  }
  // La première IRA est la plus précoce des dates trouvées
  const debut = heures.length > 0 ? Math.min(...heures) : null;
  return { stade: stade, debut_h: debut };
}

/* Pourcentage arrondi (renvoie "–" si le total vaut 0) */
function pourcentage(nombre, total) {
  if (total === 0) return "–";
  return Math.round(100 * nombre / total) + " %";
}

/* Médiane d'une liste de nombres */
function mediane(liste) {
  if (liste.length === 0) return null;
  const triee = [...liste].sort((a, b) => a - b);
  const milieu = Math.floor(triee.length / 2);
  return triee.length % 2 ? triee[milieu] : (triee[milieu - 1] + triee[milieu]) / 2;
}

/* ---------- Test exact de Fisher (bilatéral) pour un tableau 2 × 2 ----------
       | IRA | pas d'IRA
   ----+-----+----------
   exp |  a  |    b
   non |  c  |    d
   Principe : on calcule la probabilité de chaque tableau possible ayant les
   mêmes totaux de lignes et de colonnes, et on additionne celles qui sont
   inférieures ou égales à la probabilité du tableau observé. */
function logFactorielle(n) {
  let s = 0;
  for (let i = 2; i <= n; i++) s += Math.log(i);
  return s;
}

function probaTableau(a, b, c, d) {
  const n = a + b + c + d;
  return Math.exp(
    logFactorielle(a + b) + logFactorielle(c + d) + logFactorielle(a + c) + logFactorielle(b + d)
    - logFactorielle(n) - logFactorielle(a) - logFactorielle(b) - logFactorielle(c) - logFactorielle(d)
  );
}

function testFisher(a, b, c, d) {
  const ligne1 = a + b, colonne1 = a + c, n = a + b + c + d;
  const pObserve = probaTableau(a, b, c, d);
  let p = 0;
  // a peut varier entre ces deux bornes sans changer les totaux
  const min = Math.max(0, colonne1 - (n - ligne1));
  const max = Math.min(ligne1, colonne1);
  for (let x = min; x <= max; x++) {
    const px = probaTableau(x, ligne1 - x, colonne1 - x, n - ligne1 - colonne1 + x);
    if (px <= pObserve * (1 + 1e-7)) p += px;
  }
  const oddsRatio = (b * c === 0) ? null : (a * d) / (b * c);
  return { p: Math.min(p, 1), oddsRatio: oddsRatio };
}
