# jobinsight-lakehouse

Il est question ici d'une plateforme data qui centralise offres d'emploi, informations sur les entreprises et avis de salariés issus de LinkedIn et Glassdoor, pour aider les candidats à choisir où postuler. Elle va de la collecte brute au dashboard : pipeline Python, catalogue de métadonnées, qualité de la donnée, entrepôt dbt/PostgreSQL, Power BI.

Ce projet s'inscrit dans le cadre du cours de Gestion des données massives, à l'Université Lumière Lyon 2.

## Données utilisées

603 pages web enregistrées au format HTML (non suivies par Git) :

| Source | Contenu | Nombre |
|---|---|---|
| LinkedIn | Offres d'emploi dans la data et l'informatique (intitulé, entreprise, lieu, texte de l'offre, critères) | 254 |
| Glassdoor | Fiches entreprises (siège, taille, secteur, année de création, revenu) | 140 |
| Glassdoor | Pages d'avis de salariés (note, avantages, inconvénients, recommandation), soit 1 537 avis | 209 |

## Architecture

| Zone | Contenu |
|---|---|
| `0_SOURCE_WEB` | Pages HTML brutes |
| `1_LANDING_ZONE` | Copie des sources et métadonnées techniques |
| `2_CURATED_ZONE` | Métadonnées descriptives extraites et nettoyées |
| `3_PRODUCTION_ZONE` | Entrepôt de données en constellation, exporté en CSV |
| `DATAVIZ` | Tableau de bord |

Chaque étape vérifie la qualité de ses données et arrête le pipeline en cas d'anomalie.

## Arborescence

```
TD_DATALAKE/
├── DATALAKE/       zones du datalake
├── DVLP/
│   ├── PYTHON/     scripts Python
│   └── BATCH/      scripts .bat d'automatisation
├── ETL/jobinsight/ projet dbt (modèles, tests, référentiels, documentation)
├── DATAVIZ/        tableau de bord (export PDF)
├── DOCS/           catalogue de l'entrepôt (généré)
├── LOGFILES/       journaux et rapports de contrôle qualité
└── RAPPORT/        rapport de synthèse
```

## Installation

Prérequis : Windows, Python 3, Git, PostgreSQL, Power BI Desktop. dbt est installé avec les autres dépendances Python (`requirements.txt`). Le projet doit être placé dans `C:\TD_DATALAKE`.

```
cd C:\
git clone <url-du-depot> TD_DATALAKE
cd C:\TD_DATALAKE
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Créer ensuite la base PostgreSQL `jobinsight` et son utilisateur `dbt_jobinsight`, puis décrire la connexion dans `C:\Users\<nom>\.dbt\profiles.yml` (profil `jobinsight`, hors du dépôt).

## Exécution

Depuis `C:\TD_DATALAKE`, après avoir copié les sources dans `DATALAKE\0_SOURCE_WEB` :

```
DVLP\BATCH\00_PIPELINE_COMPLET.bat
```

| Script | Ce qu'il fait |
|---|---|
| `01_PHASE_1.bat` | Copie les sources en Landing Zone, décrit chaque fichier et vérifie que les copies sont identiques aux originaux |
| `02_PHASE_2.bat` | Extrait et nettoie les offres, les entreprises et les avis, puis contrôle leur qualité |
| `03_PHASE_3.bat` | Construit et teste l'entrepôt avec dbt, génère son catalogue et l'exporte en CSV |

Les scripts Python se lancent aussi un par un : `python DVLP\PYTHON\<script>.py`, environnement virtuel activé.

Commandes dbt, depuis `ETL\jobinsight` :

```
dbt debug  # vérifie la connexion à PostgreSQL
dbt seed   # charge les métadonnées et les référentiels dans la base
dbt run    # construit l'entrepôt
dbt test   # lance les tests de qualité
dbt build  # enchaîne seed, run et test
dbt docs generate # génère la documentation et le lignage
dbt docs serve  # ouvre la documentation dans le navigateur
```

## Résultats

- **Entrepôt** : base PostgreSQL `jobinsight` (schéma `entrepot`), ou les tables en CSV dans `DATALAKE\3_PRODUCTION_ZONE`.
- **Catalogue** : `DOCS\catalogue_entrepot.html`, à ouvrir dans un navigateur (tables, colonnes, règles, tests, lignage).
- **Contrôles qualité** : rapports dans `LOGFILES`.
- **Tableau de bord** : export PDF dans `DATAVIZ`.
- **Rapport** : rapport de synthèse du projet dans `RAPPORT`.