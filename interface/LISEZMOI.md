# Explorateur IRA – Étape 5 du projet UE3

Interface web pour **interroger directement et visuellement l'entrepôt** : questions et requêtes SQL
exécutées en direct, requête libre, tableaux de bord et dossier patient.

## Organisation des fichiers

```
interface/
├── index.html              Structure de la page : onglets, filtres, emplacements
├── lancer.bat              Lance un petit serveur local et ouvre la page (Windows)
├── css/
│   └── style.css           Apparence : couleurs (variables en haut du fichier), cartes, boutons
├── js/
│   ├── base.js             Moteur SQL DuckDB dans le navigateur + chargement des tables
│   ├── questions.js        Liste des questions (titre, explication, requêtes SQL sources et OMOP)
│   ├── questionnaire.js    Onglets « Questions & requêtes » et « Requête libre »
│   ├── calculs.js          Calculs : stade KDIGO, pourcentages, médiane, test exact de Fisher
│   └── app.js              Onglets « Vue d'ensemble », « Néphrotoxiques », « Dossier patient »
└── data/                   Généré par le notebook (partie E) – ne pas modifier à la main
    ├── donnees.js          Données des tableaux de bord + liste des tables
    └── tables/             Tables interrogeables en SQL (fichiers CSV)
```

Le HTML dit **quoi afficher**, le CSS **comment l'afficher**, le JavaScript **comment ça réagit**.

## Utilisation

1. Dans `UE3_requetes.ipynb`, lancer **Run All**. La partie E remplit le dossier `data/`.
   (Adapter `DOSSIER_INTERFACE` dans la partie E si le dossier `interface` n'est pas dans `D:/Documents`.)
2. Double-cliquer sur **`lancer.bat`** : une fenêtre noire s'ouvre (le serveur) et la page s'affiche
   dans le navigateur à l'adresse `http://localhost:8000`. **Laisser la fenêtre noire ouverte** ;
   la fermer pour arrêter.
3. En haut à droite, le message vert « Entrepôt chargé » indique que les requêtes sont prêtes.

Une connexion Internet est nécessaire : DuckDB et Chart.js sont chargés depuis jsdelivr.
Les données, elles, restent sur l'ordinateur.

Pourquoi un serveur local ? Par sécurité, un navigateur refuse de lire des fichiers de données quand une page
est ouverte directement par double-clic (`file://`). Le serveur Python intégré (`python -m http.server`)
contourne ce blocage, sans rien installer (c'est l'équivalent léger de XAMPP).

## Les tables interrogeables (schémas)

| Schéma | Contenu |
|---|---|
| `mimic.*` | Tables sources MIMIC (patients, icustays, labevents, prescriptions…) |
| `etude.*` | `etude.patients` : table d'analyse, un patient par ligne (stade KDIGO, exposition, délais…) |
| `omop.*` | Entrepôt OMOP standardisé (apparaît automatiquement quand l'entrepôt est disponible) |

Dans l'onglet « Requête libre », le bouton « Voir les tables disponibles » liste toutes les tables.

## Modifier l'interface soi-même

- **Ajouter une question** : dans `js/questions.js`, copier un bloc `{ ... }` et modifier le titre,
  l'explication et la requête. La carte apparaît toute seule.
- **Changer les couleurs** : variables en haut de `css/style.css` (`--bleu-fonce`, `--bleu`…).
- **Ajouter un onglet** : (1) un bouton `<button class="onglet" data-onglet="nouveau">` dans `index.html` ;
  (2) une `<section id="nouveau" class="section">` ; (3) le code correspondant dans `js/app.js`.
- **Ajouter une classe de médicaments** : l'ajouter dans `CLASSES` (configuration du notebook) et relancer.

## En cas de problème

- **« Base non chargée »** : la page a été ouverte par double-clic sur `index.html` au lieu de `lancer.bat`,
  ou il n'y a pas de connexion Internet.
- **« Aucune table »** : la partie E du notebook n'a pas été lancée.
- **`python` n'est pas reconnu** dans la fenêtre noire : remplacer `python` par `py` dans `lancer.bat`.
- **Le port 8000 est déjà utilisé** : remplacer `8000` par `8001` aux deux endroits de `lancer.bat`.
