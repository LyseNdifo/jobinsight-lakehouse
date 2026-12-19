{{ config(post_hook = [
    after_commit("{{ cle_primaire('avis_cle') }}"),
    after_commit("{{ cle_etrangere('entreprise_cle', 'dim_entreprise', 'entreprise_cle') }}"),
    after_commit("{{ cle_etrangere('date_avis', 'dim_date', 'date_cle') }}")
]) }}

-- Fait avis : une ligne par avis de salarie (dedoublonne), relie a son entreprise et a sa date
select
    avis.id_avis as avis_cle,
    avis.identifiant_glassdoor as entreprise_cle,
    avis.date_avis,
    avis.note,
    avis.titre,
    avis.statut_auteur,
    avis.poste_auteur,
    avis.lieu_auteur,
    avis.situation_auteur,
    avis.avantages,
    avis.inconvenients,
    avis.conseils_direction,
    avis.recommande,
    avis.point_de_vue,
    avis.avis_pdg,
    -- Lignage : page d'avis source dans la Landing Zone
    avis.id_objet_page,
    fichiers.nom_fichier as fichier_source,
    fichiers.date_ingestion
from {{ ref('int_avis') }} as avis
left join {{ ref('stg_fichiers') }} as fichiers
    on fichiers.id_objet = avis.id_objet_page
