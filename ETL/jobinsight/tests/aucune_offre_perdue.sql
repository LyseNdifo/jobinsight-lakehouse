-- Chaque offre distincte de la Curated Zone (identifiant LinkedIn) est dans l'entrepot, une seule fois
select 'offres perdues ou en trop' as anomalie
where (select count(*) from {{ ref('fait_offre') }})
   <> (select count(distinct identifiant_offre_linkedin) from {{ ref('stg_offres') }})
