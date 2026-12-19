-- Offres d'emploi LinkedIn (metadonnees descriptives EMP) : une ligne par fichier, valeurs typees
select
    id_objet::int as id_objet,
    {{ valeur('identifiant_offre_linkedin') }} as identifiant_offre_linkedin,
    {{ valeur('libelle_emploi') }} as libelle_emploi,
    {{ valeur('nom_entreprise') }} as nom_entreprise,
    {{ valeur('nom_entreprise_normalise') }} as nom_entreprise_normalise,
    {{ valeur('lieu_affiche') }} as lieu_affiche,
    {{ valeur('ville') }} as ville,
    {{ valeur('code_postal') }} as code_postal,
    {{ valeur('departement') }} as departement,
    {{ valeur('region') }} as region,
    {{ valeur('date_publication') }}::date as date_publication,
    {{ valeur('niveau_hierarchique') }} as niveau_hierarchique,
    {{ valeur('type_contrat') }} as type_contrat,
    {{ valeur('fonction') }} as fonction,
    {{ valeur('secteurs') }} as secteurs,
    {{ valeur('competences') }} as competences,
    {{ valeur('nb_competences') }}::int as nb_competences,
    {{ valeur('salaire_publie') }} as salaire_publie,
    {{ valeur('salaire_texte') }} as salaire_texte,
    {{ valeur('salaire_min_k_euros') }}::numeric(6, 1)  as salaire_min_k_euros,
    {{ valeur('salaire_max_k_euros') }}::numeric(6, 1)  as salaire_max_k_euros,
    {{ valeur('nb_candidats') }}::int as nb_candidats,
    {{ valeur('tranche_candidats') }}  as tranche_candidats,
    {{ valeur('texte_offre') }}  as texte_offre
from {{ ref('metadonnee_descriptive_EMP') }}
group by id_objet
