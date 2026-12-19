-- Rapprochement LinkedIn - Glassdoor (Linked Data) : pour chaque entreprise des offres,
-- l'entreprise Glassdoor correspondante, et la methode qui a permis de la trouver.
-- Regles, dans l'ordre :
--   1. Exact : meme nom normalise, une seule entreprise Glassdoor
--   2. Ambigu : meme nom normalise, plusieurs entreprises Glassdoor -> on retient celle qui a le plus d'avis
--   3. Validation manuelle : cas proches reperes par le controle qualite de la phase 2,
--      valides a la main dans le referentiel correspondances_entreprises (decision = Oui)
--   4. Sinon : non trouve (l'entreprise n'existe pas dans les donnees Glassdoor)
with noms_offres as (
    select distinct nom_entreprise_normalise
    from {{ ref('int_offres') }}
),

candidats_exacts as (
    select
        noms_offres.nom_entreprise_normalise,
        glassdoor.identifiant_glassdoor,
        count(*) over (partition by noms_offres.nom_entreprise_normalise) as nb_candidats,
        row_number() over (
            partition by noms_offres.nom_entreprise_normalise
            order by glassdoor.nb_avis desc, glassdoor.identifiant_glassdoor
        ) as rang
    from noms_offres
    join {{ ref('int_entreprises_glassdoor') }} as glassdoor
        on glassdoor.nom_entreprise_normalise = noms_offres.nom_entreprise_normalise
),

validations as (
    select nom_entreprise_normalise_offre as nom_entreprise_normalise, identifiant_glassdoor
    from {{ ref('correspondances_entreprises') }}
    where decision = 'Oui'
)

select
    noms_offres.nom_entreprise_normalise,
    coalesce(candidats_exacts.identifiant_glassdoor, validations.identifiant_glassdoor) as identifiant_glassdoor,
    case
        when candidats_exacts.nb_candidats = 1 then 'Exact'
        when candidats_exacts.nb_candidats > 1 then 'Ambigu'
        when validations.identifiant_glassdoor is not null then 'Validation manuelle'
        else 'Non trouve'
    end as methode_rapprochement
from noms_offres
left join candidats_exacts
    on candidats_exacts.nom_entreprise_normalise = noms_offres.nom_entreprise_normalise
    and candidats_exacts.rang = 1
left join validations
    on validations.nom_entreprise_normalise = noms_offres.nom_entreprise_normalise
