{{ config(post_hook = after_commit("{{ cle_primaire('date_cle') }}")) }}

-- Dimension date (calendrier) : tous les jours entre la plus ancienne et la plus recente date
-- des offres et des avis, pour analyser par annee, trimestre, mois
with bornes as (
    select min(d) as debut, max(d) as fin
    from (
        select date_publication as d from {{ ref('int_offres') }}
        union all
        select date_avis from {{ ref('int_avis') }}
    ) as toutes_les_dates
)

select
    jour::date  as date_cle,
    extract(year from jour)::int as annee,
    extract(quarter from jour)::int as trimestre,
    extract(month from jour)::int as mois,
    (array['Janvier', 'Fevrier', 'Mars', 'Avril', 'Mai', 'Juin', 'Juillet', 'Aout',
           'Septembre', 'Octobre', 'Novembre', 'Decembre'])[extract(month from jour)::int] as nom_mois,
    to_char(jour, 'YYYY-MM') as annee_mois
from bornes, generate_series(bornes.debut, bornes.fin, interval '1 day') as jour
