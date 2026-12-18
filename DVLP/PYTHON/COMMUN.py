"""
COMMUN - PARAMETRES ET FONCTIONS COMMUNES A TOUT LE PROJET
Chemins des zones, types de fichiers et fonctions utilisees par plusieurs scripts.
Chaque script l'utilise avec : import COMMUN
"""

import os
import re
import csv
import hashlib
import unicodedata
from datetime import datetime


# PARAMETRES : CHEMINS

RACINE = "C:/TD_DATALAKE"

REPERTOIRE_SOURCE = RACINE + "/DATALAKE/0_SOURCE_WEB"
REPERTOIRE_LANDING = RACINE + "/DATALAKE/1_LANDING_ZONE"
REPERTOIRE_CURATED = RACINE + "/DATALAKE/2_CURATED_ZONE"
REPERTOIRE_PRODUCTION = RACINE + "/DATALAKE/3_PRODUCTION_ZONE"
REPERTOIRE_LOG = RACINE + "/LOGFILES"

# Metadonnees techniques (phase 1)
REPERTOIRE_METADONNEES_TECHNIQUES = REPERTOIRE_LANDING + "/METADONNEES"
CHEMIN_METADONNEES_TECHNIQUES = REPERTOIRE_METADONNEES_TECHNIQUES + "/metadonnee_technique.csv"

# Metadonnees descriptives (phase 2) : un fichier par type
REPERTOIRE_METADONNEES_DESCRIPTIVES = REPERTOIRE_CURATED + "/METADONNEES"
CHEMINS_METADONNEES_DESCRIPTIVES = {
    "INFO-EMP": REPERTOIRE_METADONNEES_DESCRIPTIVES + "/metadonnee_descriptive_EMP.csv",
    "INFO-SOC": REPERTOIRE_METADONNEES_DESCRIPTIVES + "/metadonnee_descriptive_SOC.csv",
    "AVIS-SOC": REPERTOIRE_METADONNEES_DESCRIPTIVES + "/metadonnee_descriptive_AVI.csv",
}
# Detail des avis : un fichier d'avis contient plusieurs avis, chacun a sa propre fiche
CHEMIN_METADONNEES_DESCRIPTIVES_AVIS_DETAIL = REPERTOIRE_METADONNEES_DESCRIPTIVES + "/metadonnee_descriptive_AVI_detail.csv"


# PARAMETRES : TYPES DE FICHIERS

# Un type de fichier = son filtre, son site, sa categorie et son dossier en Landing Zone.
# Pour ajouter un type un jour, il suffit d'ajouter une ligne ici.
TYPES_DE_FICHIERS = {
    "INFO-EMP": {"filtre": "*INFO-EMP*.html", "site": "LINKEDIN",
                 "categorie": "INFO_EMPLOI", "cible": REPERTOIRE_LANDING + "/LINKEDIN/EMP"},
    "INFO-SOC": {"filtre": "*INFO-SOC*.html", "site": "GLASSDOOR",
                 "categorie": "INFO_SOCIETE", "cible": REPERTOIRE_LANDING + "/GLASSDOOR/SOC"},
    "AVIS-SOC": {"filtre": "*AVIS-SOC*.html", "site": "GLASSDOOR",
                 "categorie": "AVIS_SOCIETE", "cible": REPERTOIRE_LANDING + "/GLASSDOOR/AVI"},
}

# Format des fichiers de metadonnees (vertical)
ENTETE_METADONNEES = ["ID_OBJET", "COLONNE", "VALEUR"]


# UTILITAIRES GENERAUX

def Get_datetime():
    """Renvoie la date et l'heure actuelles au format AAAA-MM-JJ HH:MM:SS."""
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def Ecrire_Log(chemin_fichier_log, message):
    """Ajoute un message horodaté dans un fichier journal."""
    os.makedirs(os.path.dirname(chemin_fichier_log), exist_ok=True)
    with open(chemin_fichier_log, "a", encoding="utf-8") as fichier_log:
        fichier_log.write(Get_datetime() + " - " + message + "\n")


def Calculer_SHA256(chemin_fichier):
    """Calcule l'empreinte SHA-256 d'un fichier."""
    # Lecture par blocs : fonctionne aussi sur de tres gros fichiers
    empreinte = hashlib.sha256()
    with open(chemin_fichier, "rb") as fichier:
        for bloc in iter(lambda: fichier.read(65536), b""):
            empreinte.update(bloc)
    return empreinte.hexdigest()


# FICHIERS DE METADONNEES (FORMAT VERTICAL ID_OBJET;COLONNE;VALEUR)

def Ecrire_CSV_Metadonnees(chemin_fichier_csv, lignes):
    """Écrit des lignes [ID_OBJET, COLONNE, VALEUR] dans un CSV de métadonnées, en-tête compris."""
    os.makedirs(os.path.dirname(chemin_fichier_csv), exist_ok=True)
    with open(chemin_fichier_csv, "w", newline="", encoding="utf-8") as fichier_csv:
        writer = csv.writer(fichier_csv, delimiter=";", quotechar='"',
                            quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(ENTETE_METADONNEES)
        writer.writerows(lignes)


def Lire_CSV_Metadonnees(chemin_fichier_csv):
    """Lit un CSV de métadonnées et renvoie un dictionnaire {ID_OBJET: {COLONNE: VALEUR}}."""
    fiches = {}
    with open(chemin_fichier_csv, encoding="utf-8", newline="") as fichier_csv:
        lecteur = csv.reader(fichier_csv, delimiter=";")
        next(lecteur, None)                    # on saute l'en-tete
        for ligne in lecteur:
            if len(ligne) == 3:
                id_objet, colonne, valeur = ligne
                fiches.setdefault(id_objet, {})[colonne] = valeur
    return fiches


# NETTOYAGE DES DONNEES

def Nettoyer_Texte(texte):
    """Supprime les espaces en trop et les retours à la ligne ; renvoie une chaîne vide si rien."""
    if texte is None:
        return ""
    texte = str(texte).replace("\xa0", " ")    # espace insecable -> espace normal
    return re.sub(r"\s+", " ", texte).strip()


# Formes juridiques et mots retires pour comparer les noms d'entreprise
MOTS_IGNORES_NOM_ENTREPRISE = {"sa", "sas", "sasu", "sarl", "eurl", "group", "groupe",
                               "inc", "ltd", "llc", "gmbh"}


def Normaliser_Nom_Entreprise(nom):
    """Renvoie le nom d'entreprise en minuscules, sans accents, ponctuation ni forme juridique."""
    nom = Nettoyer_Texte(nom).lower()
    nom = unicodedata.normalize("NFKD", nom)
    nom = "".join(caractere for caractere in nom if not unicodedata.combining(caractere))
    nom = re.sub(r"[^a-z0-9]+", " ", nom)
    mots = [mot for mot in nom.split() if mot not in MOTS_IGNORES_NOM_ENTREPRISE]
    return " ".join(mots)