-- Avis de salaries Glassdoor (detail des pages d'avis) : une ligne par avis, valeurs typees
select
    id_objet  as id_avis,
    {{ valeur('id_objet_page') }}::int as id_objet_page,
    {{ valeur('identifiant_glassdoor') }} as identifiant_glassdoor,
    {{ valeur('numero_avis') }}::int as numero_avis,
    {{ valeur('titre') }}  as titre,
    {{ valeur('date_avis') }}::date as date_avis,
    {{ valeur('note') }}::numeric(2, 1) as note,
    {{ valeur('statut_auteur') }} as statut_auteur,
    {{ valeur('poste_auteur') }} as poste_auteur,
    {{ valeur('lieu_auteur') }} as lieu_auteur,
    {{ valeur('situation_auteur') }} as situation_auteur,
    {{ valeur('avantages') }}  as avantages,
    {{ valeur('inconvenients') }}  as inconvenients,
    {{ valeur('conseils_direction') }} as conseils_direction,
    {{ valeur('recommande') }} as recommande,
    {{ valeur('point_de_vue') }} as point_de_vue,
    {{ valeur('avis_pdg') }} as avis_pdg
from {{ ref('metadonnee_descriptive_AVI_detail') }}
group by id_objet
