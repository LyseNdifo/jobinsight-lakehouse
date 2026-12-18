""" 
PHASE 1 - CONTROLE QUALITE DE LA LANDING ZONE
Verifie que la Landing Zone correspond exactement aux donnees sources et que le fichier des metadonnees techniques est coherent.
"""


import os
import csv
import sys
import hashlib
import fnmatch
from datetime import datetime


# PARAMETRES

RACINE = "C:/TD_DATALAKE"

REPERTOIRE_SOURCE = RACINE + "/DATALAKE/0_SOURCE_WEB"
REPERTOIRE_LANDING = RACINE + "/DATALAKE/1_LANDING_ZONE"
CHEMIN_FICHIER_CSV = REPERTOIRE_LANDING + "/METADONNEES/metadonnee_technique.csv"

REPERTOIRE_LOG = RACINE + "/LOGFILES"

# Dossier attendu pour chaque type (defini ici, independamment du script de la phase 1)
TYPES_DE_FICHIERS = {
    "INFO-EMP": {"filtre": "*INFO-EMP*.html", "dossier": REPERTOIRE_LANDING + "/LINKEDIN/EMP"},
    "INFO-SOC": {"filtre": "*INFO-SOC*.html", "dossier": REPERTOIRE_LANDING + "/GLASSDOOR/SOC"},
    "AVIS-SOC": {"filtre": "*AVIS-SOC*.html", "dossier": REPERTOIRE_LANDING + "/GLASSDOOR/AVI"},
}

# Metadonnees attendues pour chaque fichier (numero_page : fichiers Glassdoor seulement)
METADONNEES_OBLIGATOIRES = [
    "nom_fichier", "type_objet", "categorie_objet", "site_source", "format_fichier",
    "numero_lot", "identifiant_externe", "chemin_source", "chemin_cible",
    "date_ingestion", "taille_octets", "empreinte_sha256",
]


# FONCTIONS UTILITAIRES

def Get_datetime():
    """Renvoie la date et l'heure actuelles au format AAAA-MM-JJ HH:MM:SS."""
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def Determiner_Type(nom_du_fichier_html):
    """Renvoie le type du fichier (INFO-EMP, INFO-SOC ou AVIS-SOC), ou None s'il n'est pas a controler."""
    for type_objet, parametres in TYPES_DE_FICHIERS.items():
        if fnmatch.fnmatch(nom_du_fichier_html, parametres["filtre"]):
            return type_objet
    return None


def Calculer_SHA256(chemin_fichier):
    """Calcule l'empreinte SHA-256 d'un fichier."""
    empreinte = hashlib.sha256()
    with open(chemin_fichier, "rb") as fichier:
        for bloc in iter(lambda: fichier.read(65536), b""):
            empreinte.update(bloc)
    return empreinte.hexdigest()


def Lister_HTML(repertoire):
    """Renvoie l'ensemble des fichiers HTML d'un repertoire (vide si le repertoire n'existe pas)."""
    if not os.path.isdir(repertoire):
        return set()
    return {nom for nom in os.listdir(repertoire) if nom.endswith(".html")}


# CONTROLE 1 : COMPLETUDE (meme nombre de fichiers par type)

def Controler_Completude(source_par_type, landing_par_type):
    """Compare, pour chaque type, le nombre de fichiers en source et en Landing Zone."""
    anomalies = []
    for type_objet in TYPES_DE_FICHIERS:
        nb_source = len(source_par_type[type_objet])
        nb_landing = len(landing_par_type[type_objet])
        print("   ", type_objet, ": source =", nb_source, "| landing =", nb_landing)
        if nb_source != nb_landing:
            anomalies.append(type_objet + " : " + str(nb_source) + " en source, "
                             + str(nb_landing) + " en Landing Zone")
    return anomalies


# CONTROLE 2 : PLACEMENT (aucun fichier manquant, en trop ou dans le mauvais dossier)

def Controler_Placement(source_par_type, landing_par_type):
    """Verifie que chaque fichier source est dans son dossier, et qu'aucun fichier n'est en trop."""
    anomalies = []
    for type_objet in TYPES_DE_FICHIERS:
        source = source_par_type[type_objet]
        landing = landing_par_type[type_objet]
        for nom in sorted(source - landing):
            anomalies.append("Manquant dans " + type_objet + " : " + nom)
        for nom in sorted(landing - source):
            if Determiner_Type(nom) != type_objet:
                anomalies.append("Mauvais dossier (" + type_objet + ") : " + nom)
            else:
                anomalies.append("En trop dans " + type_objet + " (absent de la source) : " + nom)
    return anomalies


# CONTROLE 3 : INTEGRITE (copie strictement identique a l'original)

def Controler_Integrite(source_par_type, landing_par_type):
    """Compare la taille et l'empreinte SHA-256 de chaque copie avec celles de l'original."""
    anomalies = []
    resultats = []
    for type_objet, parametres in TYPES_DE_FICHIERS.items():
        for nom in sorted(source_par_type[type_objet] & landing_par_type[type_objet]):
            chemin_source = REPERTOIRE_SOURCE + "/" + nom
            chemin_copie = parametres["dossier"] + "/" + nom
            sha_source = Calculer_SHA256(chemin_source)
            sha_copie = Calculer_SHA256(chemin_copie)
            taille_ok = os.path.getsize(chemin_source) == os.path.getsize(chemin_copie)
            identique = taille_ok and sha_source == sha_copie
            resultats.append([nom, type_objet, sha_source, sha_copie,
                              "OK" if identique else "DIFFERENT"])
            if not identique:
                anomalies.append("Copie differente de l'original : " + nom)
    return anomalies, resultats


# CONTROLE 4 : COHERENCE DU FICHIER DES METADONNEES TECHNIQUES

def Controler_Metadonnees(source_par_type):
    """Verifie le format du CSV, les ID_OBJET, les valeurs, et que chaque fiche decrit bien sa copie."""
    anomalies = []

    if not os.path.isfile(CHEMIN_FICHIER_CSV):
        return ["Fichier des metadonnees introuvable : " + CHEMIN_FICHIER_CSV]

    with open(CHEMIN_FICHIER_CSV, encoding="utf-8", newline="") as fichier_csv:
        lignes = list(csv.reader(fichier_csv, delimiter=";"))

    # Format general
    if not lignes or lignes[0] != ["ID_OBJET", "COLONNE", "VALEUR"]:
        anomalies.append("En-tete du CSV incorrect")
    fiches = {}
    for numero, ligne in enumerate(lignes[1:], start=2):
        if len(ligne) != 3:
            anomalies.append("Ligne " + str(numero) + " mal formee")
            continue
        id_objet, colonne, valeur = ligne
        if valeur.strip() == "":
            anomalies.append("Valeur vide : ID " + id_objet + ", " + colonne)
        if colonne in fiches.setdefault(id_objet, {}):
            anomalies.append("Metadonnee en double : ID " + id_objet + ", " + colonne)
        fiches[id_objet][colonne] = valeur

    # ID_OBJET : de 1 a N, sans trou ni doublon
    try:
        ids = sorted(int(i) for i in fiches)
        if ids != list(range(1, len(ids) + 1)):
            anomalies.append("Les ID_OBJET ne vont pas de 1 a N sans trou")
    except ValueError:
        anomalies.append("Un ID_OBJET n'est pas un nombre")

    # Un fichier source = une fiche, et une seule
    noms_decrits = [fiche.get("nom_fichier", "") for fiche in fiches.values()]
    tous_les_noms = set().union(*source_par_type.values())
    for nom in sorted(tous_les_noms - set(noms_decrits)):
        anomalies.append("Fichier source sans metadonnees : " + nom)
    for nom in sorted({n for n in noms_decrits if noms_decrits.count(n) > 1}):
        anomalies.append("Fichier decrit plusieurs fois : " + nom)

    # Contenu de chaque fiche
    for id_objet, fiche in fiches.items():
        for colonne in METADONNEES_OBLIGATOIRES:
            if colonne not in fiche:
                anomalies.append("Metadonnee manquante : ID " + id_objet + ", " + colonne)
        nom = fiche.get("nom_fichier", "")
        type_objet = fiche.get("type_objet", "")
        if type_objet != Determiner_Type(nom):
            anomalies.append("Type incoherent : ID " + id_objet + " (" + nom + ")")
            continue
        chemin_attendu = TYPES_DE_FICHIERS[type_objet]["dossier"] + "/" + nom
        if fiche.get("chemin_cible", "") != chemin_attendu:
            anomalies.append("Chemin cible incorrect : ID " + id_objet + " (" + nom + ")")
        if not os.path.isfile(chemin_attendu):
            anomalies.append("Fichier decrit mais absent de la Landing Zone : ID " + id_objet)
            continue
        if fiche.get("taille_octets", "") != str(os.path.getsize(chemin_attendu)):
            anomalies.append("Taille enregistree differente de la copie : ID " + id_objet)
        if fiche.get("empreinte_sha256", "") != Calculer_SHA256(chemin_attendu):
            anomalies.append("Empreinte enregistree differente de la copie : ID " + id_objet)

    print("    Fiches dans le CSV :", len(fiches))
    return anomalies


# ECRITURE DES RAPPORTS

def Ecrire_Rapports(bilan, resultats_integrite, horodatage):
    """Ecrit le rapport detaille par fichier (CSV) et le rapport de synthese (texte) dans LOGFILES."""
    os.makedirs(REPERTOIRE_LOG, exist_ok=True)

    chemin_detail = REPERTOIRE_LOG + "/controle_qualite_phase1_detail_" + horodatage + ".csv"
    with open(chemin_detail, "w", newline="", encoding="utf-8") as fichier_csv:
        writer = csv.writer(fichier_csv, delimiter=";", quotechar='"',
                            quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(["NOM_FICHIER", "TYPE_OBJET", "SHA256_SOURCE", "SHA256_COPIE", "RESULTAT"])
        writer.writerows(resultats_integrite)

    chemin_synthese = REPERTOIRE_LOG + "/controle_qualite_phase1_" + horodatage + ".txt"
    with open(chemin_synthese, "w", encoding="utf-8") as fichier_txt:
        fichier_txt.write("CONTROLE QUALITE DE LA LANDING ZONE - " + Get_datetime() + "\n\n")
        for nom_controle, anomalies in bilan:
            statut = "OK" if not anomalies else "KO (" + str(len(anomalies)) + " anomalie(s))"
            fichier_txt.write(nom_controle + " : " + statut + "\n")
            for anomalie in anomalies:
                fichier_txt.write("    - " + anomalie + "\n")
        total = sum(len(anomalies) for _, anomalies in bilan)
        fichier_txt.write("\nRESULTAT GLOBAL : " + ("CONFORME" if total == 0 else "NON CONFORME") + "\n")

    return chemin_synthese, chemin_detail


# PROGRAMME PRINCIPAL

def Lancer_Controle_Qualite():
    """Lance les quatre controles, affiche le bilan et ecrit les rapports. Renvoie True si tout est conforme."""
    print("CONTROLE QUALITE DE LA LANDING ZONE")
    horodatage = datetime.now().strftime('%Y%m%d_%H%M%S')

    # Fichiers attendus (source) et fichiers presents (Landing Zone), par type
    source_par_type = {type_objet: set() for type_objet in TYPES_DE_FICHIERS}
    for nom in Lister_HTML(REPERTOIRE_SOURCE):
        type_objet = Determiner_Type(nom)
        if type_objet is not None:
            source_par_type[type_objet].add(nom)
    landing_par_type = {type_objet: Lister_HTML(parametres["dossier"])
                        for type_objet, parametres in TYPES_DE_FICHIERS.items()}

    print("1. Completude")
    anomalies_completude = Controler_Completude(source_par_type, landing_par_type)
    print("2. Placement")
    anomalies_placement = Controler_Placement(source_par_type, landing_par_type)
    print("3. Integrite (SHA-256)")
    anomalies_integrite, resultats_integrite = Controler_Integrite(source_par_type, landing_par_type)
    print("4. Metadonnees techniques")
    anomalies_metadonnees = Controler_Metadonnees(source_par_type)

    bilan = [
        ("1. Completude", anomalies_completude),
        ("2. Placement", anomalies_placement),
        ("3. Integrite (SHA-256)", anomalies_integrite),
        ("4. Metadonnees techniques", anomalies_metadonnees),
    ]

    print()
    for nom_controle, anomalies in bilan:
        print(nom_controle, ":", "OK" if not anomalies else "KO (" + str(len(anomalies)) + " anomalie(s))")
    nb_identiques = sum(1 for resultat in resultats_integrite if resultat[4] == "OK")
    print("Copies identiques aux originaux :", nb_identiques, "/", len(resultats_integrite))

    chemin_synthese, chemin_detail = Ecrire_Rapports(bilan, resultats_integrite, horodatage)
    conforme = all(not anomalies for _, anomalies in bilan)
    print("RESULTAT GLOBAL :", "CONFORME" if conforme else "NON CONFORME")
    print("Rapport de synthese :", chemin_synthese)
    print("Rapport detaille    :", chemin_detail)
    return conforme


if __name__ == "__main__":
    # Code de sortie 0 si conforme, 1 sinon
    sys.exit(0 if Lancer_Controle_Qualite() else 1)