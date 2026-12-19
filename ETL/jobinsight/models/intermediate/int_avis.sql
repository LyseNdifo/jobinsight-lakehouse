-- Avis dedoublonnes : un meme avis (meme entreprise, date, titre et avantages) present sur des pages
-- de plusieurs lots n'est garde qu'une fois, le premier rencontre
with numerotes as (
    select
        *,
        row_number() over (
            partition by identifiant_glassdoor, date_avis, titre, avantages
            order by id_objet_page, numero_avis
        ) as rang
    from {{ ref('stg_avis') }}
)
select * from numerotes where rang = 1
