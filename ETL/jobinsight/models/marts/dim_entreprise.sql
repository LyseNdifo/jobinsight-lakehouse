{{ config(post_hook = after_commit("{{ cle_primaire('entreprise_cle') }}")) }}

-- Dimension entreprise : les entreprises Glassdoor (avec fiche, note et avis)
-- + les entreprises des offres LinkedIn qui n'ont pas ete retrouvees sur Glassdoor (nom seulement).
-- Une seule dimension pour les deux faits : offres et avis.
with glassdoor as (
    select
        identifiant_glassdoor as entreprise_cle,
        'Glassdoor' as source,
        identifiant_glassdoor,
        nom_entreprise,
        nom_entreprise_normalise,
        ville_siege,
        pays_siege,
        taille,
        effectif_min,
        effectif_max,
        annee_creation,
        type_entreprise,
        secteur,
        revenu,
        site_web,
        description,
        note_glassdoor,
        nb_avis,
        note_moyenne_avis
    from {{ ref('int_entreprises_glassdoor') }}
),

linkedin_seulement as (
    select
        'LI-' || rapprochement.nom_entreprise_normalise     as entreprise_cle,
        'LinkedIn' as source,
        null as identifiant_glassdoor,
        min(offres.nom_entreprise) as nom_entreprise,
        rapprochement.nom_entreprise_normalise,
        null, null, null, null::int, null::int, null::int, null, null, null, null, null,
        null::numeric, 0, null::numeric
    from {{ ref('int_rapprochement_entreprises') }} as rapprochement
    join {{ ref('int_offres') }} as offres using (nom_entreprise_normalise)
    where rapprochement.identifiant_glassdoor is null
    group by rapprochement.nom_entreprise_normalise
)

select * from glassdoor
union all
select * from linkedin_seulement
