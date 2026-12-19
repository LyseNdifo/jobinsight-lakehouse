"""
PHASE 2 - EXTRACTION DES METADONNEES DESCRIPTIVES : AVIS SUR LES ENTREPRISES (AVI)
Lit le fichier des metadonnees techniques pour retrouver les pages d'avis en Landing Zone,
extrait les informations de chaque page et de chaque avis, les nettoie et les ecrit dans la Curated Zone.
Une page contient plusieurs avis : deux fichiers sont produits,
un pour les pages (meme ID_OBJET que les metadonnees techniques) et un pour le detail des avis.
"""

import re
import time

from bs4 import BeautifulSoup

import COMMUN


# PARAMETRES

TYPE_OBJET = "AVIS-SOC"
CHEMIN_FICHIER_LOG = COMMUN.REPERTOIRE_LOG + "/phase2.log"

# Libelle affiche au-dessus de chaque texte de l'avis -> nom de la metadonnee
LIBELLES_AVIS = {
    "Avantages": "avantages",
    "Inconvénients": "inconvenients",
    "Conseils à la direction": "conseils_direction",
}

# Mentions affichees sous l'avis -> (metadonnee, valeur enregistree)
MENTIONS_AVIS = {
    "Recommande": ("recommande", "Oui"),
    "Ne recommande pas": ("recommande", "Non"),
    "Point de vue positif": ("point_de_vue", "Positif"),
    "Point de vue neutre": ("point_de_vue", "Neutre"),
    "Point de vue négatif": ("point_de_vue", "Négatif"),
    "Approuve le PDG": ("avis_pdg", "Approuve"),
    "N'approuve pas le PDG": ("avis_pdg", "N'approuve pas"),
    "Pas d'avis sur le PDG": ("avis_pdg", "Sans avis"),
}

MOIS_ANGLAIS = {"Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "May": "05", "Jun": "06",
                "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"}


# FONCTIONS UTILITAIRES

def Ecrire_Log(message):
    """Ajoute un message horodaté dans le journal de la phase 2."""
    COMMUN.Ecrire_Log(CHEMIN_FICHIER_LOG, "[AVI] " + message)


def Lister_Pages_A_Traiter():
    """Renvoie les pages d'avis du fichier des métadonnées techniques, triées par ID_OBJET."""
    fiches = COMMUN.Lire_CSV_Metadonnees(COMMUN.CHEMIN_METADONNEES_TECHNIQUES)
    a_traiter = [(id_objet, fiche) for id_objet, fiche in fiches.items()
                 if fiche.get("type_objet") == TYPE_OBJET]
    return sorted(a_traiter, key=lambda element: int(element[0]))


def Convertir_Note(texte):
    """Convertit une note de 1 à 5 en nombre écrit avec un point, ex. '3,9' -> '3.9' ; vide si hors de 1 à 5."""
    texte = COMMUN.Nettoyer_Texte(texte).replace(",", ".")
    try:
        note = float(texte)
    except ValueError:
        return ""
    # Glassdoor affiche 0.0 quand il n'a pas calcule de note : ce n'est pas une vraie note
    if note < 1 or note > 5:
        return ""
    return str(note)


def Convertir_Date(texte):
    """Convertit une date Glassdoor au format AAAA-MM-JJ, ex. 'Thu Dec 12 2019 15:39:27 ...' -> '2019-12-12'."""
    correspondance = re.search(r"([A-Z][a-z]{2}) (\d{1,2}),? (\d{4})", texte or "")
    if correspondance is None or correspondance.group(1) not in MOIS_ANGLAIS:
        return ""
    mois = MOIS_ANGLAIS[correspondance.group(1)]
    return correspondance.group(3) + "-" + mois + "-" + correspondance.group(2).zfill(2)


# FONCTIONS D'EXTRACTION : PAGE

def Extraire_Nom_Entreprise_AVI(objet_html):
    """Renvoie le nom de l'entreprise affiché en tête de la page d'avis."""
    entete = objet_html.find("div", attrs={"class": "header cell info"})
    if entete is None or entete.span is None:
        return ""
    return COMMUN.Nettoyer_Texte(entete.span.get_text())


def Extraire_Note_Moy_Entreprise_AVI(objet_html):
    """Renvoie la note moyenne de l'entreprise sur Glassdoor."""
    note = objet_html.find("div", attrs={"class": "v2__EIReviewsRatingsStylesV2__ratingNum "
                                                   "v2__EIReviewsRatingsStylesV2__large"})
    if note is None:
        return ""
    return Convertir_Note(note.get_text())


# FONCTIONS D'EXTRACTION : AVIS

def Extraire_Textes_Avis(avis_html):
    """Renvoie les avantages, inconvénients et conseils d'un avis, cherchés par leur libellé."""
    # Amelioration du code fourni : recherche par libelle et non par position,
    # car 224 avis sur 1 537 utilisent une autre structure de page
    textes = {}
    for libelle in avis_html.find_all("p", attrs={"class": "strong"}):
        nom_metadonnee = LIBELLES_AVIS.get(COMMUN.Nettoyer_Texte(libelle.get_text()))
        bloc_texte = libelle.find_next_sibling()
        if nom_metadonnee is not None and bloc_texte is not None:
            textes[nom_metadonnee] = COMMUN.Nettoyer_Texte(bloc_texte.get_text(" "))
    return textes


def Extraire_Mentions_Avis(avis_html):
    """Renvoie les mentions de l'avis : recommande ou non, point de vue, avis sur le PDG."""
    mentions = {}
    bloc = avis_html.find("div", attrs={"class": "recommends"})
    if bloc is None:
        return mentions
    for element in bloc.find_all("span"):
        mention = MENTIONS_AVIS.get(COMMUN.Nettoyer_Texte(element.get_text()))
        if mention is not None:
            mentions[mention[0]] = mention[1]
    return mentions


def Extraire_Auteur_Avis(avis_html):
    """Renvoie le statut de l'auteur (employé actuel, ancien employé...) et son poste."""
    auteur = avis_html.find("span", attrs={"class": "authorJobTitle"})
    texte = COMMUN.Nettoyer_Texte(auteur.get_text(" ")) if auteur else ""
    if " - " in texte:
        statut, poste = texte.split(" - ", 1)
        return statut, poste
    return "", texte


def Extraire_Detail_Avis(avis_html):
    """Renvoie toutes les métadonnées descriptives d'un avis."""
    titre = avis_html.find("a", attrs={"class": "reviewLink"})
    date = avis_html.find("time")
    note = avis_html.find("span", attrs={"class": "rating"})
    note = note.find("span", attrs={"class": "value-title"}) if note else None
    lieu = avis_html.find("span", attrs={"class": "authorLocation"})
    situation = avis_html.find("p", attrs={"class": "mainText"})
    statut, poste = Extraire_Auteur_Avis(avis_html)
    textes = Extraire_Textes_Avis(avis_html)
    mentions = Extraire_Mentions_Avis(avis_html)

    return {
        "titre": COMMUN.Nettoyer_Texte(titre.get_text()).strip("«» ") if titre else "",
        "date_avis": Convertir_Date(date.get("datetime") or date.get_text()) if date else "",
        "note": Convertir_Note(note.get("title", "")) if note else "",
        "statut_auteur": statut,
        "poste_auteur": poste,
        "lieu_auteur": COMMUN.Nettoyer_Texte(lieu.get_text()) if lieu else "",
        "situation_auteur": COMMUN.Nettoyer_Texte(situation.get_text(" ")) if situation else "",
        "avantages": textes.get("avantages", ""),
        "inconvenients": textes.get("inconvenients", ""),
        "conseils_direction": textes.get("conseils_direction", ""),
        "recommande": mentions.get("recommande", ""),
        "point_de_vue": mentions.get("point_de_vue", ""),
        "avis_pdg": mentions.get("avis_pdg", ""),
    }


# EXTRACTION D'UNE PAGE

def Extraire_Metadonnees_AVI(id_objet, fiche_technique):
    """Lit une page d'avis et renvoie les lignes de la page et les lignes du détail de ses avis."""
    with open(fiche_technique["chemin_cible"], encoding="utf-8") as fichier_html:
        objet_html = BeautifulSoup(fichier_html.read(), "lxml")

    identifiant_glassdoor = fiche_technique.get("identifiant_externe", "")
    nom = Extraire_Nom_Entreprise_AVI(objet_html)
    liste_avis = objet_html.find_all("li", attrs={"class": "empReview"})

    page = {
        "identifiant_glassdoor": identifiant_glassdoor,
        "numero_page": fiche_technique.get("numero_page", ""),
        "nom_entreprise": nom,
        "nom_entreprise_normalise": COMMUN.Normaliser_Nom_Entreprise(nom),
        "note_moyenne": Extraire_Note_Moy_Entreprise_AVI(objet_html),
        "nb_avis": str(len(liste_avis)),
    }
    lignes_page = [[id_objet, colonne, valeur] for colonne, valeur in page.items() if valeur != ""]

    # Chaque avis a son propre identifiant : <ID_OBJET de la page>_<numero de l'avis>, ex. 1_03
    lignes_detail = []
    for numero, avis_html in enumerate(liste_avis, start=1):
        id_avis = id_objet + "_" + str(numero).zfill(2)
        detail = {"id_objet_page": id_objet, "identifiant_glassdoor": identifiant_glassdoor,
                  "numero_avis": str(numero)}
        detail.update(Extraire_Detail_Avis(avis_html))
        lignes_detail += [[id_avis, colonne, valeur] for colonne, valeur in detail.items() if valeur != ""]

    return lignes_page, lignes_detail, len(liste_avis)


# PROGRAMME PRINCIPAL

def Lancer_Phase_2_AVI():
    """Extrait les métadonnées descriptives de toutes les pages d'avis et les écrit en Curated Zone."""

    debut = time.time()
    Ecrire_Log("===== DEBUT EXTRACTION DES AVIS =====")

    pages = Lister_Pages_A_Traiter()
    Ecrire_Log("Nombre de pages selectionnees : " + str(len(pages)))

    lignes_pages = []
    lignes_detail = []
    nb_extraites = 0
    nb_avis = 0
    nb_erreurs = 0

    for id_objet, fiche_technique in pages:
        try:
            lignes_page, lignes_avis, nb = Extraire_Metadonnees_AVI(id_objet, fiche_technique)
        except Exception as erreur:
            Ecrire_Log("ERREUR d'extraction : ID " + id_objet + " - " + str(erreur))
            nb_erreurs += 1
            continue
        lignes_pages += lignes_page
        lignes_detail += lignes_avis
        nb_avis += nb
        nb_extraites += 1

    COMMUN.Ecrire_CSV_Metadonnees(COMMUN.CHEMINS_METADONNEES_DESCRIPTIVES[TYPE_OBJET], lignes_pages)
    COMMUN.Ecrire_CSV_Metadonnees(COMMUN.CHEMIN_METADONNEES_DESCRIPTIVES_AVIS_DETAIL, lignes_detail)

    duree = round(time.time() - debut, 2)
    print("Pages selectionnees  :", len(pages))
    print("Pages extraites      :", nb_extraites)
    print("Avis extraits        :", nb_avis)
    print("Erreurs d'extraction :", nb_erreurs)
    print("Duree du traitement  :", duree, "secondes")
    Ecrire_Log("Pages extraites : " + str(nb_extraites) + " - Avis : " + str(nb_avis)
               + " - Erreurs : " + str(nb_erreurs))
    Ecrire_Log("Duree totale du traitement : " + str(duree) + " secondes")
    Ecrire_Log("===== FIN EXTRACTION DES AVIS =====")


if __name__ == "__main__":
    Lancer_Phase_2_AVI()