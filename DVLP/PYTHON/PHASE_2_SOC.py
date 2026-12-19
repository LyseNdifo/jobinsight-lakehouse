"""
PHASE 2 - EXTRACTION DES METADONNEES DESCRIPTIVES : FICHES ENTREPRISES (SOC)
Lit le fichier des metadonnees techniques pour retrouver les fiches entreprises en Landing Zone, extrait leurs informations, les nettoie et les ecrit dans la Curated Zone,
avec le meme ID_OBJET que dans les metadonnees techniques.
"""

import re
import html
import time

from bs4 import BeautifulSoup

import COMMUN


# PARAMETRES

TYPE_OBJET = "INFO-SOC"
CHEMIN_FICHIER_LOG = COMMUN.REPERTOIRE_LOG + "/phase2.log"

# Valeurs que Glassdoor affiche quand l'information n'est pas connue
VALEURS_INCONNUES = {"inconnu", "ne sait pas / non applicable", "ne sait pas / non applicable par an"}

# Libelle affiche dans la fiche Glassdoor -> nom de la metadonnee
LIBELLES_FICHE = {
    "Siège social": "siege_social",
    "Taille": "taille",
    "Fondé en": "annee_creation",
    "Type": "type_entreprise",
    "Secteur": "secteur",
    "Revenu": "revenu",
    "Site Web": "site_web",
}


# FONCTIONS UTILITAIRES

def Ecrire_Log(message):
    """Ajoute un message horodaté dans le journal de la phase 2."""
    COMMUN.Ecrire_Log(CHEMIN_FICHIER_LOG, "[SOC] " + message)


def Nettoyer_Valeur(texte):
    """Nettoie une valeur de la fiche et renvoie une chaîne vide si Glassdoor l'indique comme inconnue."""
    texte = COMMUN.Nettoyer_Texte(html.unescape(texte or ""))
    if texte.lower() in VALEURS_INCONNUES:
        return ""
    return texte


def Lister_Fiches_A_Traiter():
    """Renvoie les fiches entreprises du fichier des métadonnées techniques, triées par ID_OBJET."""
    fiches = COMMUN.Lire_CSV_Metadonnees(COMMUN.CHEMIN_METADONNEES_TECHNIQUES)
    a_traiter = [(id_objet, fiche) for id_objet, fiche in fiches.items()
                 if fiche.get("type_objet") == TYPE_OBJET]
    return sorted(a_traiter, key=lambda element: int(element[0]))


# FONCTIONS D'EXTRACTION

def Extraire_Nom_Entreprise_SOC(objet_html):
    """Renvoie le nom de l'entreprise (attribut data-company du titre de la fiche)."""
    titre = objet_html.find("h1", attrs={"class": "strong tightAll"})
    if titre is None:
        return ""
    return Nettoyer_Valeur(titre.get("data-company", ""))


def Extraire_Informations_Entreprise_SOC(objet_html):
    """Renvoie les informations de la fiche (siège, taille, création...) en les cherchant par leur libellé."""
    # Amelioration du code fourni : recherche par libelle et non par position,
    # car la position change quand une fiche n'a pas de site web ou de siege social
    informations = {}
    for bloc in objet_html.find_all("div", attrs={"class": "infoEntity"}):
        libelle = bloc.find("label")
        valeur = bloc.find("span", attrs={"class": "value"}) or bloc.find("span")
        if libelle is None or valeur is None:
            continue
        nom_metadonnee = LIBELLES_FICHE.get(COMMUN.Nettoyer_Texte(libelle.get_text()))
        if nom_metadonnee is not None:
            informations[nom_metadonnee] = Nettoyer_Valeur(valeur.get_text(" "))
    return informations


def Extraire_Description_Entreprise_SOC(objet_html):
    """Renvoie la présentation de l'entreprise, quand la fiche en contient une."""
    bloc = objet_html.find("div", attrs={"id": "EmpBasicInfo"})
    if bloc is None:
        return ""
    description = bloc.find(attrs={"data-full": True})
    if description is None:
        return ""
    texte_html = html.unescape(description.get("data-full", ""))
    texte = BeautifulSoup(texte_html, "lxml").get_text(" ")   # retire les balises (<br/>...)
    return COMMUN.Nettoyer_Texte(texte)


# FONCTIONS DE TYPAGE DES VALEURS

def Decouper_Siege_Social(siege):
    """Sépare la ville et le pays du siège social, ex. 'Nyon (Suisse)' -> ('Nyon', 'Suisse')."""
    correspondance = re.match(r"^(.*?)\s*\(([^)]+)\)$", siege)
    if correspondance:
        return correspondance.group(1), correspondance.group(2)
    return siege, ""


def Convertir_Taille(taille):
    """Renvoie l'effectif minimum et maximum d'une tranche, ex. 'De 51 à 200 employés' -> ('51', '200')."""
    nombres = [nombre.replace(" ", "") for nombre in re.findall(r"\d[\d ]*\d|\d", taille)]
    if taille.lower().startswith("plus de") and nombres:
        return str(int(nombres[0]) + 1), ""          # pas de maximum
    if len(nombres) == 2:
        return nombres[0], nombres[1]
    return "", ""


def Nettoyer_Type_Entreprise(type_entreprise):
    """Retire le symbole boursier entre parenthèses, ex. 'Entreprise cotée en bourse (ATO)'."""
    return re.sub(r"\s*\([^)]*\)$", "", type_entreprise)


# EXTRACTION D'UNE FICHE

def Extraire_Metadonnees_SOC(fiche_technique):
    """Lit une fiche entreprise en Landing Zone et renvoie ses métadonnées descriptives."""
    with open(fiche_technique["chemin_cible"], encoding="utf-8") as fichier_html:
        objet_html = BeautifulSoup(fichier_html.read(), "lxml")

    nom = Extraire_Nom_Entreprise_SOC(objet_html)
    informations = Extraire_Informations_Entreprise_SOC(objet_html)
    ville_siege, pays_siege = Decouper_Siege_Social(informations.get("siege_social", ""))
    taille = informations.get("taille", "")
    effectif_min, effectif_max = Convertir_Taille(taille)
    annee = informations.get("annee_creation", "")

    return {
        "identifiant_glassdoor": fiche_technique.get("identifiant_externe", ""),
        "nom_entreprise": nom,
        "nom_entreprise_normalise": COMMUN.Normaliser_Nom_Entreprise(nom),
        "ville_siege": ville_siege,
        "pays_siege": pays_siege,
        "taille": taille,
        "effectif_min": effectif_min,
        "effectif_max": effectif_max,
        "annee_creation": annee if annee.isdigit() else "",
        "type_entreprise": Nettoyer_Type_Entreprise(informations.get("type_entreprise", "")),
        "secteur": informations.get("secteur", ""),
        "revenu": informations.get("revenu", ""),
        "site_web": informations.get("site_web", ""),
        "description": Extraire_Description_Entreprise_SOC(objet_html),
    }


# PROGRAMME PRINCIPAL

def Lancer_Phase_2_SOC():
    """Extrait les métadonnées descriptives de toutes les fiches entreprises et les écrit en Curated Zone."""

    debut = time.time()
    Ecrire_Log("===== DEBUT EXTRACTION DES FICHES ENTREPRISES =====")

    fiches = Lister_Fiches_A_Traiter()
    Ecrire_Log("Nombre de fiches selectionnees : " + str(len(fiches)))

    lignes = []
    nb_extraites = 0
    nb_erreurs = 0

    for id_objet, fiche_technique in fiches:
        try:
            metadonnees = Extraire_Metadonnees_SOC(fiche_technique)
        except Exception as erreur:
            Ecrire_Log("ERREUR d'extraction : ID " + id_objet + " - " + str(erreur))
            nb_erreurs += 1
            continue
        for colonne, valeur in metadonnees.items():
            if valeur != "":                       # pas de ligne pour une valeur absente
                lignes.append([id_objet, colonne, valeur])
        nb_extraites += 1

    COMMUN.Ecrire_CSV_Metadonnees(COMMUN.CHEMINS_METADONNEES_DESCRIPTIVES[TYPE_OBJET], lignes)

    duree = round(time.time() - debut, 2)
    print("Fiches selectionnees :", len(fiches))
    print("Fiches extraites     :", nb_extraites)
    print("Erreurs d'extraction :", nb_erreurs)
    print("Duree du traitement  :", duree, "secondes")
    Ecrire_Log("Fiches extraites : " + str(nb_extraites) + " - Erreurs : " + str(nb_erreurs))
    Ecrire_Log("Duree totale du traitement : " + str(duree) + " secondes")
    Ecrire_Log("===== FIN EXTRACTION DES FICHES ENTREPRISES =====")


if __name__ == "__main__":
    Lancer_Phase_2_SOC()