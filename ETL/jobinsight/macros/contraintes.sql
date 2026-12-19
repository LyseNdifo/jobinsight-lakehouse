{#
    Ajoutent des cles primaires et etrangeres aux tables de l'entrepot apres leur creation.
    Elles rendent le modele visible dans DBeaver (diagramme) et permettent a Power BI de detecter
    seul les relations entre les tables. Appelees avec after_commit : elles s'executent une fois l'ancienne version de la table supprimee,
    ce qui evite un conflit de nom de cle lors d'une nouvelle execution.
#}
{% macro cle_primaire(colonne) -%}
    alter table {{ this }} add primary key ({{ colonne }})
{%- endmacro %}

{% macro cle_etrangere(colonne, table_cible, colonne_cible) -%}
    alter table {{ this }} add constraint fk_{{ this.identifier }}_{{ colonne }}
    foreign key ({{ colonne }}) references {{ ref(table_cible) }} ({{ colonne_cible }})
{%- endmacro %}
