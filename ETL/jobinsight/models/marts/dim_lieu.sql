{{ config(post_hook = after_commit("{{ cle_primaire('lieu_cle') }}")) }}

-- Dimension lieu des offres : ville, code postal, departement et region (calculee en phase 2)
select distinct
    md5(code_postal || '|' || ville) as lieu_cle,
    ville,
    code_postal,
    departement,
    region
from {{ ref('int_offres') }}
