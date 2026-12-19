{{ config(post_hook = [
    after_commit("{{ cle_primaire('offre_cle, competence') }}"),
    after_commit("{{ cle_etrangere('offre_cle', 'fait_offre', 'offre_cle') }}"),
    after_commit("{{ cle_etrangere('competence', 'dim_competence', 'competence') }}")
]) }}

-- Table de pont offre - competence : une offre demande plusieurs competences, une competence
-- est demandee par plusieurs offres. Une ligne par couple (offre, competence).
select
    offres.identifiant_offre_linkedin as offre_cle,
    trim(competence) as competence
from {{ ref('int_offres') }} as offres,
     unnest(string_to_array(offres.competences, ', ')) as competence
where offres.competences is not null
