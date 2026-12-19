{#
    Test generique : la valeur de la colonne, quand elle existe, est comprise entre deux bornes.
    Renvoie les lignes en erreur (le test reussit s'il n'y en a aucune).
#}
{% test entre_bornes(model, column_name, minimum, maximum) %}
select *
from {{ model }}
where {{ column_name }} is not null
  and ({{ column_name }} < {{ minimum }} or {{ column_name }} > {{ maximum }})
{% endtest %}
