"""
PHASE 1 - DATA LAKEHOUSE : INGESTION EN LANDING ZONE + METADONNEES TECHNIQUES
Copie chaque fichier HTML source dans son dossier de Landing Zone, sans le modifier,
puis enregistre ses metadonnees techniques dans un fichier CSV.
"""

import os
import re
import shutil
import fnmatch
import time

import COMMUN


# PARAMETRES

CHEMIN_FICHIER_LOG = COMMUN.REPERTOIRE_LOG + "/phase1.log"

# Decoupage du nom de fichier, ex. : 13546-INFO-EMP-LINKEDIN-FR-1599984246.html
#                                   13546-AVIS-SOC-GLASSDOOR-E12966_P1.html
MOTIF_NOM_FICHIER = re.compile(r"^(\d+)-(INFO-EMP|INFO-SOC|AVIS-SOC)-([A-Z]+)-(.+)\.html$")


# FONCTIONS UTILITAIRES

def Ecrire_Log(message):
    """Ajoute un message horodaté dans le fichier journal de la phase 1."""
    COMMUN.Ecrire_Log(CHEMIN_FICHIER_LOG, message)


def Determiner_Type(nom_du_fichier_html):
    """Renvoie le type du fichier (INFO-EMP, INFO-SOC ou AVIS-SOC), ou None s'il n'est pas à traiter."""
    # Fonction parametrable : elle s'appuie sur COMMUN.TYPES_DE_FICHIERS
    for type_objet, parametres in COMMUN.TYPES_DE_FICHIERS.items():
        if fnmatch.fnmatch(nom_du_fichier_html, parametres["filtre"]):
            return type_objet
    return None


def Decouper_Nom_Fichier(nom_du_fichier_html):
    """Extrait du nom du fichier le numéro de lot, l'identifiant externe et le numéro de page."""
    infos = {"numero_lot": "", "identifiant_externe": "", "numero_page": ""}
    correspondance = MOTIF_NOM_FICHIER.match(nom_du_fichier_html)
    if correspondance is None:
        return infos
    infos["numero_lot"] = correspondance.group(1)
    fin_du_nom = correspondance.group(4)          # "FR-1599984246" ou "E12966_P1"
    if correspondance.group(2) == "INFO-EMP":
        infos["identifiant_externe"] = fin_du_nom.split("-")[-1]
    else:
        morceaux = fin_du_nom.split("_")
        infos["identifiant_externe"] = morceaux[0]
        if len(morceaux) > 1:
            infos["numero_page"] = morceaux[1]
    return infos


# TRAITEMENT 1 : SELECTION DES FICHIERS HTML (triee => ID_OBJET stable)

def Lister_Fichiers_HTML(types_a_traiter):
    """Renvoie la liste triée des fichiers HTML de la source à traiter."""
    liste = []
    for nom in os.listdir(COMMUN.REPERTOIRE_SOURCE):
        if Determiner_Type(nom) in types_a_traiter:
            liste.append(nom)
    return sorted(liste)


# TRAITEMENT 2 : COPIE PUIS METADONNEES (seulement si la copie a reussi)

def Copier_Et_Preparer_Metadonnees(liste_des_fichiers_html):
    """Copie chaque fichier en Landing Zone, puis prépare ses métadonnées techniques si la copie a réussi."""

    lignes = []
    nb_copies = 0
    nb_erreurs = 0

    for id_objet, nom in enumerate(liste_des_fichiers_html, start=1):

        type_objet = Determiner_Type(nom)
        parametres = COMMUN.TYPES_DE_FICHIERS[type_objet]
        os.makedirs(parametres["cible"], exist_ok=True)

        chemin_source = COMMUN.REPERTOIRE_SOURCE + "/" + nom
        chemin_cible = parametres["cible"] + "/" + nom

        # 1) Copie (copy2 conserve aussi la date de modification d'origine)
        try:
            shutil.copy2(chemin_source, chemin_cible)
        except Exception as erreur:
            Ecrire_Log("ERREUR de copie : " + nom + " - " + str(erreur))
            nb_erreurs += 1
            continue   # copie ratee => pas de metadonnees

        # 2) Metadonnees, calculees sur la copie, apres la copie
        infos_nom = Decouper_Nom_Fichier(nom)
        metadonnees = {
            "nom_fichier": nom,
            "type_objet": type_objet,
            "categorie_objet": parametres["categorie"],
            "site_source": parametres["site"],
            "format_fichier": "html",
            "numero_lot": infos_nom["numero_lot"],
            "identifiant_externe": infos_nom["identifiant_externe"],
            "numero_page": infos_nom["numero_page"],
            "chemin_source": chemin_source,
            "chemin_cible": chemin_cible,
            "date_ingestion": COMMUN.Get_datetime(),
            "taille_octets": str(os.path.getsize(chemin_cible)),
            "empreinte_sha256": COMMUN.Calculer_SHA256(chemin_cible),
        }

        for colonne, valeur in metadonnees.items():
            if valeur != "":                       # pas de ligne vide
                lignes.append([str(id_objet), colonne, valeur])

        nb_copies += 1

    Ecrire_Log("Copies reussies : " + str(nb_copies) + " - Erreurs : " + str(nb_erreurs))
    return lignes, nb_copies, nb_erreurs


# PROGRAMME PRINCIPAL

def Lancer_Phase_1(types_a_traiter=("INFO-EMP", "INFO-SOC", "AVIS-SOC")):
    """Lance la phase 1 complète : sélection, copie, métadonnées et journal."""

    debut = time.time()
    Ecrire_Log("===== DEBUT DU PROGRAMME PHASE 1 =====")

    liste = Lister_Fichiers_HTML(types_a_traiter)
    Ecrire_Log("Nombre de fichiers selectionnes : " + str(len(liste)))

    lignes, nb_copies, nb_erreurs = Copier_Et_Preparer_Metadonnees(liste)

    # Traitement 3 : ecriture du fichier CSV des metadonnees techniques
    COMMUN.Ecrire_CSV_Metadonnees(COMMUN.CHEMIN_METADONNEES_TECHNIQUES, lignes)

    duree = round(time.time() - debut, 2)
    print("Fichiers selectionnes :", len(liste))
    print("Copies reussies       :", nb_copies)
    print("Erreurs de copie      :", nb_erreurs)
    print("Duree du traitement   :", duree, "secondes")
    Ecrire_Log("Duree totale du traitement : " + str(duree) + " secondes")
    Ecrire_Log("===== FIN DU PROGRAMME PHASE 1 =====")


if __name__ == "__main__":
    Lancer_Phase_1()