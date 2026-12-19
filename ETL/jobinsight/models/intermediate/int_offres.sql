-- Offres dedoublonnees : une offre presente dans plusieurs fichiers (meme identifiant LinkedIn)
-- n'est gardee qu'une fois, celle du premier fichier (plus petit ID_OBJET)
with numerotees as (
    select
        *,
        row_number() over (partition by identifiant_offre_linkedin order by id_objet) as rang
    from {{ ref('stg_offres') }}
)
select * from numerotees where rang = 1
