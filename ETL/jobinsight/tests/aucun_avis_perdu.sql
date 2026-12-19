-- Chaque avis distinct de la Curated Zone est dans l'entrepot, une seule fois
select 'avis perdus ou en trop' as anomalie
where (select count(*) from {{ ref('fait_avis') }})
   <> (select count(*) from (
           select distinct identifiant_glassdoor, date_avis, titre, avantages
           from {{ ref('stg_avis') }}
       ) as avis_distincts)
