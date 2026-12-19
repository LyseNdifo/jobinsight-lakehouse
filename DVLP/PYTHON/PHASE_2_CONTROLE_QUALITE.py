"""
PHASE 2 - CONTROLE QUALITE DES METADONNEES DESCRIPTIVES
Verifie que les metadonnees descriptives couvrent tous les fichiers de la Landing Zone, que leurs valeurs sont valides et leurs fichiers bien formes.
Mesure aussi le taux de remplissage, les doublons et le rapprochement LinkedIn - Glassdoor.
"""

import re
import csv
import sys
import collections
from datetime import datetime

import COMMUN


# PARAMETRES

REPERTOIRE_LOG = COMMUN.REPERTOIRE_LOG

# Fichier descriptif attendu pour chaque type : regles definies ici, independamment des scripts d'extraction
FICHIERS_A_CONTROLER = {
    "INFO-EMP": COMMUN.REPERTOIRE_METADONNEES_DESCRIPTIVES + "/metadonnee_descriptive_EMP.csv",
    "INFO-SOC": COMMUN.REPERTOIRE_METADONNEES_DESCRIPTIVES + "/metadonnee_descriptive_SOC.csv",
    "AVIS-SOC": COMMUN.REPERTOIRE_METADONNEES_DESCRIPTIVES + "/metadonnee_descriptive_AVI.csv",
}
FICHIER_AVIS_DETAIL = COMMUN.REPERTOIRE_METADONNEES_DESCRIPTIVES + "/metadonnee_descriptive_AVI_detail.csv"

NOMS_TYPES = {"INFO-EMP": "Offres", "INFO-SOC": "Fiches entreprises", "AVIS-SOC": "Pages d'avis",
              "AVIS-DETAIL": "Avis"}

ANNEE_MAXIMUM = datetime.now().year


# FONCTIONS UTILITAIRES

def Lire_Fichier(chemin_fichier_csv, anomalies):
    """Lit un CSV de métadonnées en contrôlant son format ; renvoie {ID: {COLONNE: VALEUR}}."""
    fiches = {}
    nom_fichier = chemin_fichier_csv.split("/")[-1]
    try:
        with open(chemin_fichier_csv, encoding="utf-8", newline="") as fichier_csv:
            lignes = list(csv.reader(fichier_csv, delimiter=";"))
    except FileNotFoundError:
        anomalies.append("Fichier introuvable : " + nom_fichier)
        return fiches
    if not lignes or lignes[0] != COMMUN.ENTETE_METADONNEES:
        anomalies.append("En-tete incorrect : " + nom_fichier)
    for numero, ligne in enumerate(lignes[1:], start=2):
        if len(ligne) != 3:
            anomalies.append(nom_fichier + " : ligne " + str(numero) + " mal formee")
            continue
        identifiant, colonne, valeur = ligne
        if valeur.strip() == "":
            anomalies.append(nom_fichier + " : valeur vide (ID " + identifiant + ", " + colonne + ")")
        if colonne in fiches.setdefault(identifiant, {}):
            anomalies.append(nom_fichier + " : metadonnee en double (ID " + identifiant + ", " + colonne + ")")
        fiches[identifiant][colonne] = valeur
    return fiches


def Est_Date_Valide(texte):
    """Indique si le texte est une date réelle au format AAAA-MM-JJ."""
    try:
        datetime.strptime(texte, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def Est_Note_Valide(texte):
    """Indique si le texte est une note comprise entre 1 et 5."""
    try:
        return 1 <= float(texte) <= 5
    except ValueError:
        return False


# CONTROLE 1 : COMPLETUDE (chaque fichier de la Landing Zone a sa fiche descriptive)

def Controler_Completude(techniques, descriptives, detail_avis):
    """Vérifie que chaque fichier de la Landing Zone a une fiche descriptive, et qu'il n'y en a pas en trop."""
    anomalies = []
    for type_objet, fiches in descriptives.items():
        attendus = {i for i, fiche in techniques.items() if fiche.get("type_objet") == type_objet}
        print("   ", type_objet, ": attendu =", len(attendus), "| extrait =", len(fiches))
        for identifiant in sorted(attendus - set(fiches), key=int):
            anomalies.append(NOMS_TYPES[type_objet] + " : ID " + identifiant + " sans metadonnees descriptives")
        for identifiant in sorted(set(fiches) - attendus, key=int):
            anomalies.append(NOMS_TYPES[type_objet] + " : ID " + identifiant + " absent des metadonnees techniques")

    # Chaque avis appartient a une page existante, et chaque page a le bon nombre d'avis
    pages = descriptives["AVIS-SOC"]
    avis_par_page = collections.Counter(avis.get("id_objet_page", "") for avis in detail_avis.values())
    print("    AVIS-DETAIL : avis =", len(detail_avis))
    for id_page in sorted(set(avis_par_page) - set(pages)):
        anomalies.append("Avis rattaches a une page inexistante : " + id_page)
    for id_page, page in pages.items():
        if page.get("nb_avis", "0") != str(avis_par_page.get(id_page, 0)):
            anomalies.append("Page " + id_page + " : nb_avis different du nombre d'avis extraits")
    return anomalies


# CONTROLE 2 : VALIDITE DES VALEURS

def Controler_Validite(descriptives, detail_avis):
    """Vérifie que les notes, dates, années, codes postaux et montants ont des valeurs possibles."""
    anomalies = []

    for identifiant, offre in descriptives["INFO-EMP"].items():
        if not Est_Date_Valide(offre.get("date_publication", "")):
            anomalies.append("Offre " + identifiant + " : date de publication invalide")
        if not re.fullmatch(r"\d{5}", offre.get("code_postal", "")) or not offre.get("region"):
            anomalies.append("Offre " + identifiant + " : code postal ou region invalide")
        competences = [c for c in offre.get("competences", "").split(", ") if c]
        if offre.get("nb_competences") != str(len(competences)):
            anomalies.append("Offre " + identifiant + " : nb_competences incoherent")
        if (offre.get("salaire_publie") == "Oui") != ("salaire_texte" in offre):
            anomalies.append("Offre " + identifiant + " : salaire_publie incoherent")
        if "salaire_min_k_euros" in offre and \
                float(offre["salaire_min_k_euros"]) > float(offre.get("salaire_max_k_euros", 0)):
            anomalies.append("Offre " + identifiant + " : salaire minimum superieur au maximum")

    for identifiant, entreprise in descriptives["INFO-SOC"].items():
        annee = entreprise.get("annee_creation")
        if annee and not (annee.isdigit() and 1800 <= int(annee) <= ANNEE_MAXIMUM):
            anomalies.append("Entreprise " + identifiant + " : annee de creation invalide")
        minimum, maximum = entreprise.get("effectif_min"), entreprise.get("effectif_max")
        if minimum and maximum and int(minimum) > int(maximum):
            anomalies.append("Entreprise " + identifiant + " : effectif minimum superieur au maximum")

    for identifiant, page in descriptives["AVIS-SOC"].items():
        if "note_moyenne" in page and not Est_Note_Valide(page["note_moyenne"]):
            anomalies.append("Page d'avis " + identifiant + " : note moyenne hors de 1 a 5")

    for identifiant, avis in detail_avis.items():
        if "note" in avis and not Est_Note_Valide(avis["note"]):
            anomalies.append("Avis " + identifiant + " : note hors de 1 a 5")
        if "date_avis" in avis and not Est_Date_Valide(avis["date_avis"]):
            anomalies.append("Avis " + identifiant + " : date invalide")
    return anomalies


# MESURE 4 : TAUX DE REMPLISSAGE (informatif)

def Mesurer_Remplissage(descriptives, detail_avis):
    """Renvoie, pour chaque type et chaque métadonnée, le nombre de fiches renseignées et le total."""
    resultats = []
    ensembles = dict(descriptives)
    ensembles["AVIS-DETAIL"] = detail_avis
    for type_objet, fiches in ensembles.items():
        comptage = collections.Counter(colonne for fiche in fiches.values() for colonne in fiche)
        for colonne, nombre in comptage.most_common():
            resultats.append([NOMS_TYPES[type_objet], colonne, nombre, len(fiches),
                              round(100 * nombre / len(fiches), 1) if fiches else 0])
    return resultats


# MESURE 5 : DOUBLONS (informatif, elimines en phase 3)

def Mesurer_Doublons(descriptives, detail_avis):
    """Compte les fiches en double selon leur clé naturelle (identifiant LinkedIn ou Glassdoor)."""
    cles = {
        "Offres": [f.get("identifiant_offre_linkedin") for f in descriptives["INFO-EMP"].values()],
        "Fiches entreprises": [f.get("identifiant_glassdoor") for f in descriptives["INFO-SOC"].values()],
        "Pages d'avis": [(f.get("identifiant_glassdoor"), f.get("numero_page"))
                         for f in descriptives["AVIS-SOC"].values()],
        "Avis": [(f.get("identifiant_glassdoor"), f.get("date_avis"), f.get("titre"), f.get("avantages"))
                 for f in detail_avis.values()],
    }
    return {nom: sum(nombre - 1 for nombre in collections.Counter(liste).values() if nombre > 1)
            for nom, liste in cles.items()}


# MESURE 6 : RAPPROCHEMENT LINKEDIN - GLASSDOOR (informatif)

def Rapprocher_Entreprises(descriptives):
    """Cherche, pour chaque entreprise des offres, la ou les entreprises Glassdoor correspondantes."""
    glassdoor = collections.defaultdict(set)
    for fiche in list(descriptives["INFO-SOC"].values()) + list(descriptives["AVIS-SOC"].values()):
        glassdoor[fiche.get("nom_entreprise_normalise", "")].add(fiche.get("identifiant_glassdoor", ""))
    sans_espaces = collections.defaultdict(set)
    for nom, identifiants in glassdoor.items():
        sans_espaces[nom.replace(" ", "")] |= identifiants

    offres_par_nom = collections.Counter(f.get("nom_entreprise_normalise", "")
                                         for f in descriptives["INFO-EMP"].values())
    resultats = []
    for nom, nb_offres in sorted(offres_par_nom.items()):
        mots = nom.split()
        if nom in glassdoor:
            methode, identifiants = "Exact", glassdoor[nom]
        elif nom.replace(" ", "") in sans_espaces:
            methode, identifiants = "Sans espaces (a verifier)", sans_espaces[nom.replace(" ", "")]
        else:
            # Un nom inclus dans l'autre, avec le meme premier mot (ex. 'manpower' / 'manpower france')
            inclus = set()
            for nom_glassdoor, ids in glassdoor.items():
                mots_glassdoor = nom_glassdoor.split()
                if mots and mots_glassdoor and mots[0] == mots_glassdoor[0] and len(mots[0]) >= 4 \
                        and (set(mots) <= set(mots_glassdoor) or set(mots_glassdoor) <= set(mots)):
                    inclus |= ids
            methode, identifiants = ("Inclusion (a verifier)", inclus) if inclus else ("Non trouve", set())
        if len(identifiants) > 1:
            methode = "Ambigu"
        resultats.append([nom, nb_offres, methode, " ".join(sorted(identifiants))])
    return resultats


# ECRITURE DES RAPPORTS

def Ecrire_Rapports(bilan, remplissage, doublons, rapprochement, horodatage):
    """Écrit la synthèse (texte), le taux de remplissage et le rapprochement (CSV) dans LOGFILES."""
    chemin_synthese = REPERTOIRE_LOG + "/controle_qualite_phase2_" + horodatage + ".txt"
    chemin_remplissage = REPERTOIRE_LOG + "/controle_qualite_phase2_remplissage_" + horodatage + ".csv"
    chemin_rapprochement = REPERTOIRE_LOG + "/controle_qualite_phase2_rapprochement_" + horodatage + ".csv"

    for chemin, entete, lignes in [
            (chemin_remplissage, ["TYPE", "METADONNEE", "NB_RENSEIGNES", "NB_FICHES", "TAUX_POURCENT"], remplissage),
            (chemin_rapprochement, ["NOM_NORMALISE_OFFRE", "NB_OFFRES", "METHODE", "IDENTIFIANTS_GLASSDOOR"],
             rapprochement)]:
        with open(chemin, "w", newline="", encoding="utf-8") as fichier_csv:
            writer = csv.writer(fichier_csv, delimiter=";", quotechar='"',
                                quoting=csv.QUOTE_ALL, lineterminator="\n")
            writer.writerow(entete)
            writer.writerows(lignes)

    with open(chemin_synthese, "w", encoding="utf-8") as fichier_txt:
        fichier_txt.write("CONTROLE QUALITE DES METADONNEES DESCRIPTIVES - " + COMMUN.Get_datetime() + "\n\n")
        for nom_controle, anomalies in bilan:
            statut = "OK" if not anomalies else "KO (" + str(len(anomalies)) + " anomalie(s))"
            fichier_txt.write(nom_controle + " : " + statut + "\n")
            for anomalie in anomalies:
                fichier_txt.write("    - " + anomalie + "\n")
        fichier_txt.write("\nDOUBLONS (elimines en phase 3)\n")
        for nom, nombre in doublons.items():
            fichier_txt.write("    " + nom + " : " + str(nombre) + "\n")
        fichier_txt.write("\nRAPPROCHEMENT LINKEDIN - GLASSDOOR\n")
        for methode, nb_entreprises, nb_offres in Resumer_Rapprochement(rapprochement):
            fichier_txt.write("    " + methode + " : " + str(nb_entreprises) + " entreprises, "
                              + str(nb_offres) + " offres\n")
        total = sum(len(anomalies) for _, anomalies in bilan)
        fichier_txt.write("\nRESULTAT GLOBAL : " + ("CONFORME" if total == 0 else "NON CONFORME") + "\n")

    return chemin_synthese, chemin_remplissage, chemin_rapprochement


def Resumer_Rapprochement(rapprochement):
    """Renvoie, pour chaque méthode de rapprochement, le nombre d'entreprises et d'offres concernées."""
    entreprises = collections.Counter(ligne[2] for ligne in rapprochement)
    offres = collections.Counter()
    for ligne in rapprochement:
        offres[ligne[2]] += ligne[1]
    ordre = ["Exact", "Sans espaces (a verifier)", "Inclusion (a verifier)", "Ambigu", "Non trouve"]
    return [(methode, entreprises[methode], offres[methode]) for methode in ordre]


# PROGRAMME PRINCIPAL

def Lancer_Controle_Qualite():
    """Lance les contrôles et les mesures, affiche le bilan et écrit les rapports. Renvoie True si tout est conforme."""
    print("CONTROLE QUALITE DES METADONNEES DESCRIPTIVES")
    horodatage = datetime.now().strftime('%Y%m%d_%H%M%S')

    anomalies_format = []
    techniques = COMMUN.Lire_CSV_Metadonnees(COMMUN.CHEMIN_METADONNEES_TECHNIQUES)
    descriptives = {type_objet: Lire_Fichier(chemin, anomalies_format)
                    for type_objet, chemin in FICHIERS_A_CONTROLER.items()}
    detail_avis = Lire_Fichier(FICHIER_AVIS_DETAIL, anomalies_format)

    print("1. Completude")
    anomalies_completude = Controler_Completude(techniques, descriptives, detail_avis)
    print("2. Validite des valeurs")
    anomalies_validite = Controler_Validite(descriptives, detail_avis)
    print("3. Format des fichiers")
    print("4. Remplissage (informatif)")
    remplissage = Mesurer_Remplissage(descriptives, detail_avis)
    print("5. Doublons (informatif)")
    doublons = Mesurer_Doublons(descriptives, detail_avis)
    for nom, nombre in doublons.items():
        print("   ", nom, ":", nombre)
    print("6. Rapprochement LinkedIn - Glassdoor (informatif)")
    rapprochement = Rapprocher_Entreprises(descriptives)
    for methode, nb_entreprises, nb_offres in Resumer_Rapprochement(rapprochement):
        print("   ", methode, ":", nb_entreprises, "entreprises,", nb_offres, "offres")

    bilan = [
        ("1. Completude", anomalies_completude),
        ("2. Validite des valeurs", anomalies_validite),
        ("3. Format des fichiers", anomalies_format),
    ]

    print()
    for nom_controle, anomalies in bilan:
        print(nom_controle, ":", "OK" if not anomalies else "KO (" + str(len(anomalies)) + " anomalie(s))")

    chemins = Ecrire_Rapports(bilan, remplissage, doublons, rapprochement, horodatage)
    conforme = all(not anomalies for _, anomalies in bilan)
    print("RESULTAT GLOBAL :", "CONFORME" if conforme else "NON CONFORME")
    print("Rapport de synthese     :", chemins[0])
    print("Taux de remplissage     :", chemins[1])
    print("Rapprochement           :", chemins[2])
    return conforme


if __name__ == "__main__":
    # Code de sortie 0 si conforme, 1 sinon (utile pour le script .bat)
    sys.exit(0 if Lancer_Controle_Qualite() else 1)