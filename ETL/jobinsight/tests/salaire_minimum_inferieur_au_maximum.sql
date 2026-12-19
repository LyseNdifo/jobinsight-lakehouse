-- Le salaire minimum d'une offre ne depasse jamais son salaire maximum
select offre_cle, salaire_min_k_euros, salaire_max_k_euros
from {{ ref('fait_offre') }}
where salaire_min_k_euros > salaire_max_k_euros
