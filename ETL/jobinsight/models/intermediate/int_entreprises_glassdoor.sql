-- Entreprises Glassdoor dedoublonnees (une ligne par identifiant Glassdoor),
-- completees par la note affichee par Glassdoor et par les statistiques de leurs avis
with fiches as (
    select
        *,
        row_number() over (partition by identifiant_glassdoor order by id_objet) as rang
    from {{ ref('stg_entreprises') }}
),

notes_glassdoor as (
    -- Meme note sur toutes les pages d'une entreprise ; NULL quand Glassdoor n'en affiche pas
    select identifiant_glassdoor, max(note_moyenne) as note_glassdoor
    from {{ ref('stg_pages_avis') }}
    group by identifiant_glassdoor
),

statistiques_avis as (
    select
        identifiant_glassdoor,
        count(*)                    as nb_avis,
        round(avg(note), 2)         as note_moyenne_avis
    from {{ ref('int_avis') }}
    group by identifiant_glassdoor
)

select
    fiches.identifiant_glassdoor,
    fiches.nom_entreprise,
    fiches.nom_entreprise_normalise,
    fiches.ville_siege,
    fiches.pays_siege,
    fiches.taille,
    fiches.effectif_min,
    fiches.effectif_max,
    fiches.annee_creation,
    fiches.type_entreprise,
    fiches.secteur,
    fiches.revenu,
    fiches.site_web,
    fiches.description,
    notes_glassdoor.note_glassdoor,
    coalesce(statistiques_avis.nb_avis, 0)  as nb_avis,
    statistiques_avis.note_moyenne_avis
from fiches
left join notes_glassdoor using (identifiant_glassdoor)
left join statistiques_avis using (identifiant_glassdoor)
where fiches.rang = 1
