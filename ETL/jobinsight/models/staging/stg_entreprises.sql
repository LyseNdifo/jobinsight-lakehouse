-- Fiches entreprises Glassdoor (metadonnees descriptives SOC) : une ligne par fichier, valeurs typees
select
    id_objet::int  as id_objet,
    {{ valeur('identifiant_glassdoor') }}  as identifiant_glassdoor,
    {{ valeur('nom_entreprise') }} as nom_entreprise,
    {{ valeur('nom_entreprise_normalise') }} as nom_entreprise_normalise,
    {{ valeur('ville_siege') }} as ville_siege,
    {{ valeur('pays_siege') }} as pays_siege,
    {{ valeur('taille') }} as taille,
    {{ valeur('effectif_min') }}::int as effectif_min,
    {{ valeur('effectif_max') }}::int as effectif_max,
    {{ valeur('annee_creation') }}::int as annee_creation,
    {{ valeur('type_entreprise') }} as type_entreprise,
    {{ valeur('secteur') }} as secteur,
    {{ valeur('revenu') }} as revenu,
    {{ valeur('site_web') }} as site_web,
    {{ valeur('description') }} as description
from {{ ref('metadonnee_descriptive_SOC') }}
group by id_objet
