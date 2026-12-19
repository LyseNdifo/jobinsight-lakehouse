{% docs __overview__ %}
# Catalogue de l'entrepôt JobInsight

Ce catalogue décrit l'entrepôt de données de la plateforme JobInsight, qui centralise des offres d'emploi (LinkedIn), des fiches entreprises et des avis de salariés (Glassdoor) pour aider les candidats à choisir où postuler. Il est produit automatiquement par dbt à chaque exécution de la phase 3 : il est donc toujours à jour.

## D'où viennent les données

| Phase | Zone du datalake | Contenu |
|---|---|---|
| 1 | Landing Zone | Copie des 603 pages HTML et métadonnées techniques (fichier, taille, empreinte SHA-256, date d'ingestion) |
| 2 | Curated Zone | Métadonnées descriptives extraites des pages : offres, entreprises, pages d'avis, avis |
| 3 | Production Zone | Cet entrepôt (PostgreSQL) et sa copie en fichiers CSV |

## Les quatre couches de la base

| Schéma | Rôle |
|---|---|
| `datalake` | Copie brute des fichiers de métadonnées, au format vertical (ID_OBJET ; COLONNE ; VALEUR) |
| `referentiel` | Deux tables écrites à la main : catégories des compétences, correspondances d'entreprises validées |
| `staging` | Vues de préparation : une colonne par métadonnée, valeurs typées, dédoublonnage, rapprochement LinkedIn - Glassdoor |
| `entrepot` | Le modèle décisionnel, source unique du tableau de bord Power BI |

## Le modèle décisionnel : un schéma en constellation

Deux tables de faits partagent les mêmes dimensions :

- `fait_offre` (une ligne par offre d'emploi) est reliée à `dim_entreprise`, `dim_lieu`, `dim_date`,
  et à `dim_competence` par la table de pont `pont_offre_competence` (une offre demande plusieurs compétences).
- `fait_avis` (une ligne par avis de salarié) est reliée à `dim_entreprise` et `dim_date`.

Les sources sont reliées par le nom de l'entreprise (Linked Data) : voir `int_rapprochement_entreprises`.

## Comment lire ce catalogue

- Menu de gauche, onglet **Project** : les tables par dossier (`marts` = entrepôt). Chaque fiche donne la description,
  les colonnes avec leur type et leur signification, les tests qui la vérifient et le code SQL qui la construit.
- Bouton bleu en bas à droite : le **graphe de lignage**, des fichiers de métadonnées jusqu'au tableau de bord.
- Qualité : 39 tests automatiques (clés uniques et renseignées, liens entre faits et dimensions, valeurs autorisées,
  bornes, aucune offre ni aucun avis perdu) sont exécutés à chaque construction.
{% enddocs %}