-- Fichiers de la Landing Zone (metadonnees techniques de la phase 1) : une ligne par fichier
select
    id_objet::int as id_objet,
    {{ valeur('nom_fichier') }} as nom_fichier,
    {{ valeur('type_objet') }} as type_objet,
    {{ valeur('site_source') }} as site_source,
    {{ valeur('numero_lot') }} as numero_lot,
    {{ valeur('identifiant_externe') }} as identifiant_externe,
    {{ valeur('chemin_cible') }} as chemin_cible,
    {{ valeur('date_ingestion') }}::timestamp   as date_ingestion,
    {{ valeur('taille_octets') }}::bigint as taille_octets,
    {{ valeur('empreinte_sha256') }} as empreinte_sha256
from {{ ref('metadonnee_technique') }}
group by id_objet
