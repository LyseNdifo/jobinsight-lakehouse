-- Pages d'avis Glassdoor (metadonnees descriptives AVI) : une ligne par fichier, valeurs typees
select
    id_objet::int as id_objet,
    {{ valeur('identifiant_glassdoor') }} as identifiant_glassdoor,
    {{ valeur('numero_page') }} as numero_page,
    {{ valeur('nom_entreprise') }} as nom_entreprise,
    {{ valeur('note_moyenne') }}::numeric(2, 1)  as note_moyenne,
    {{ valeur('nb_avis') }}::int  as nb_avis
from {{ ref('metadonnee_descriptive_AVI') }}
group by id_objet
