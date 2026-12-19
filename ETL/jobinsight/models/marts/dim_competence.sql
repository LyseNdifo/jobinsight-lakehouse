{{ config(post_hook = after_commit("{{ cle_primaire('competence') }}")) }}

-- Dimension competence : les competences reperees dans les offres et leur categorie
select
    competence,
    categorie
from {{ ref('competences') }}
