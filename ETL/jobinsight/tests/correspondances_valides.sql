-- Chaque correspondance validee a la main designe une entreprise Glassdoor qui existe
select correspondances.nom_entreprise_normalise_offre, correspondances.identifiant_glassdoor
from {{ ref('correspondances_entreprises') }} as correspondances
left join {{ ref('int_entreprises_glassdoor') }} as glassdoor
    on glassdoor.identifiant_glassdoor = correspondances.identifiant_glassdoor
where glassdoor.identifiant_glassdoor is null
