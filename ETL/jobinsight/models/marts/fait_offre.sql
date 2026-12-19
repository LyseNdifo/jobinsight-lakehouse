{{ config(post_hook = [
    after_commit("{{ cle_primaire('offre_cle') }}"),
    after_commit("{{ cle_etrangere('entreprise_cle', 'dim_entreprise', 'entreprise_cle') }}"),
    after_commit("{{ cle_etrangere('lieu_cle', 'dim_lieu', 'lieu_cle') }}"),
    after_commit("{{ cle_etrangere('date_publication', 'dim_date', 'date_cle') }}")
]) }}

-- Fait offre d'emploi : une ligne par offre (dedoublonnee), reliee a son entreprise, son lieu et sa date
select
    offres.identifiant_offre_linkedin as offre_cle,
    coalesce(rapprochement.identifiant_glassdoor,
             'LI-' || offres.nom_entreprise_normalise) as entreprise_cle,
    md5(offres.code_postal || '|' || offres.ville) as lieu_cle,
    offres.date_publication,
    rapprochement.methode_rapprochement,
    offres.libelle_emploi,
    offres.niveau_hierarchique,
    offres.type_contrat,
    offres.fonction,
    offres.secteurs,
    offres.salaire_publie,
    offres.salaire_texte,
    offres.salaire_min_k_euros,
    offres.salaire_max_k_euros,
    offres.nb_competences,
    offres.nb_candidats,
    offres.tranche_candidats,
    offres.texte_offre,
    -- Lignage : fichier source de l'offre dans la Landing Zone
    offres.id_objet,
    fichiers.nom_fichier as fichier_source,
    fichiers.date_ingestion
from {{ ref('int_offres') }} as offres
left join {{ ref('int_rapprochement_entreprises') }} as rapprochement
    using (nom_entreprise_normalise)
left join {{ ref('stg_fichiers') }} as fichiers
    using (id_objet)
