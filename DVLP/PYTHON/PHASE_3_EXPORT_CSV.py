"""
PHASE 3 - EXPORT DE L'ENTREPOT DE DONNEES EN CSV (PRODUCTION ZONE)
Lit les tables du schema "entrepot" de PostgreSQL, construites par dbt,
et les ecrit en fichiers CSV dans la Production Zone : c'est la base CSV de l'entrepot.
Les parametres de connexion sont lus dans le fichier profiles.yml de dbt (jamais dans le code).
"""

import os
import sys
import time

import yaml
import psycopg2

import COMMUN


# PARAMETRES

CHEMIN_FICHIER_LOG = COMMUN.REPERTOIRE_LOG + "/phase3.log"
NOM_PROFIL_DBT = "jobinsight"
SCHEMA_ENTREPOT = "entrepot"

# Fichier de connexion de dbt : dans le dossier .dbt de l'utilisateur, hors du depot Git
CHEMIN_PROFILS_DBT = os.path.join(os.environ.get("DBT_PROFILES_DIR", os.path.expanduser("~/.dbt")),
                                  "profiles.yml")


# FONCTIONS

def Ecrire_Log(message):
    """Ajoute un message horodaté dans le journal de la phase 3."""
    COMMUN.Ecrire_Log(CHEMIN_FICHIER_LOG, message)


def Lire_Parametres_Connexion():
    """Renvoie les paramètres de connexion à PostgreSQL lus dans le profil dbt du projet."""
    with open(CHEMIN_PROFILS_DBT, encoding="utf-8") as fichier:
        profils = yaml.safe_load(fichier)
    profil = profils[NOM_PROFIL_DBT]
    sortie = profil["outputs"][profil.get("target", "dev")]
    return {
        "host": sortie["host"],
        "port": sortie.get("port", 5432),
        "user": sortie["user"],
        "password": sortie.get("password", ""),
        "dbname": sortie["dbname"],
    }


def Lister_Tables(curseur):
    """Renvoie les tables du schéma de l'entrepôt, triées par nom."""
    curseur.execute("select table_name from information_schema.tables "
                    "where table_schema = %s and table_type = 'BASE TABLE' order by table_name",
                    (SCHEMA_ENTREPOT,))
    return [ligne[0] for ligne in curseur.fetchall()]


def Exporter_Table(curseur, table):
    """Écrit une table de l'entrepôt dans un fichier CSV de la Production Zone ; renvoie son nombre de lignes."""
    chemin_fichier_csv = COMMUN.REPERTOIRE_PRODUCTION + "/" + table + ".csv"
    requete = ("copy (select * from " + SCHEMA_ENTREPOT + "." + table + " order by 1) to stdout "
               "with (format csv, header true, delimiter ';', force_quote *, encoding 'UTF8')")
    with open(chemin_fichier_csv, "w", encoding="utf-8", newline="") as fichier_csv:
        curseur.copy_expert(requete, fichier_csv)
    curseur.execute("select count(*) from " + SCHEMA_ENTREPOT + "." + table)
    return curseur.fetchone()[0]


# PROGRAMME PRINCIPAL

def Lancer_Export():
    """Exporte toutes les tables de l'entrepôt en CSV. Renvoie True si tout s'est bien passé."""
    debut = time.time()
    Ecrire_Log("===== DEBUT EXPORT DE L'ENTREPOT EN CSV =====")
    os.makedirs(COMMUN.REPERTOIRE_PRODUCTION, exist_ok=True)

    try:
        connexion = psycopg2.connect(**Lire_Parametres_Connexion())
    except Exception as erreur:
        print("ERREUR de connexion a PostgreSQL :", erreur)
        Ecrire_Log("ERREUR de connexion a PostgreSQL : " + str(erreur))
        return False

    nb_lignes = 0
    nb_erreurs = 0
    with connexion, connexion.cursor() as curseur:
        tables = Lister_Tables(curseur)
        for table in tables:
            try:
                lignes = Exporter_Table(curseur, table)
            except Exception as erreur:
                Ecrire_Log("ERREUR d'export : " + table + " - " + str(erreur))
                nb_erreurs += 1
                continue
            print("   ", table, ":", lignes, "lignes")
            Ecrire_Log("Table exportee : " + table + " (" + str(lignes) + " lignes)")
            nb_lignes += lignes
    connexion.close()

    duree = round(time.time() - debut, 2)
    print("Tables exportees     :", len(tables) - nb_erreurs)
    print("Lignes exportees     :", nb_lignes)
    print("Erreurs d'export     :", nb_erreurs)
    print("Duree du traitement  :", duree, "secondes")
    Ecrire_Log("Tables exportees : " + str(len(tables) - nb_erreurs) + " - Erreurs : " + str(nb_erreurs))
    Ecrire_Log("Duree totale du traitement : " + str(duree) + " secondes")
    Ecrire_Log("===== FIN EXPORT DE L'ENTREPOT EN CSV =====")
    return nb_erreurs == 0 and len(tables) > 0


if __name__ == "__main__":
    # Code de sortie 0 si l'export a reussi, 1 sinon (utile pour le script .bat)
    sys.exit(0 if Lancer_Export() else 1)
