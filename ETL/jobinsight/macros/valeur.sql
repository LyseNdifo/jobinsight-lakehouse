{#
    Pivot du format vertical (ID_OBJET ; COLONNE ; VALEUR) vers une colonne par metadonnee.
    Exemple : {{ valeur('libelle_emploi') }} as libelle_emploi
    Une metadonnee absente du CSV (valeur manquante) donne NULL.
#}
{% macro valeur(colonne) -%}
    max(case when colonne = '{{ colonne }}' then valeur end)
{%- endmacro %}
