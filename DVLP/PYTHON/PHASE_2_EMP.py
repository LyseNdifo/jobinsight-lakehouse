"""
PHASE 2 - EXTRACTION DES METADONNEES DESCRIPTIVES : OFFRES D'EMPLOI (EMP)
Lit le fichier des metadonnees techniques pour retrouver les offres LinkedIn en Landing Zone,
extrait leurs informations, les nettoie et les ecrit dans la Curated Zone,
avec le meme ID_OBJET que dans les metadonnees techniques.
"""

import re
import json
import time

from bs4 import BeautifulSoup

import COMMUN


# PARAMETRES

TYPE_OBJET = "INFO-EMP"
CHEMIN_FICHIER_LOG = COMMUN.REPERTOIRE_LOG + "/phase2.log"

# Criteres affiches sous l'offre -> nom de la metadonnee
LIBELLES_CRITERES = {
    "Niveau hiérarchique": "niveau_hierarchique",
    "Type d’emploi": "type_contrat",
    "Type d'emploi": "type_contrat",
    "Fonction": "fonction",
    "Secteurs": "secteurs",
}

# Competences recherchees dans le texte de l'offre : nom affiche -> motif de recherche
COMPETENCES = {
    "Python": r"\bpython\b", "SQL": r"\bsql\b", "Java": r"\bjava\b(?!\s*script)",
    "JavaScript": r"\bjavascript\b", "Scala": r"\bscala\b", "C++": r"\bc\+\+",
    "C#": r"\bc#", "PHP": r"\bphp\b", "SAS": r"\bsas\b", "VBA": r"\bvba\b",
    "Excel": r"\bexcel\b", "Power BI": r"\bpower\s?bi\b", "Tableau": r"\btableau software\b|\btableau\b(?= ?[,/)])",
    "Qlik": r"\bqlik", "Talend": r"\btalend\b", "Informatica": r"\binformatica\b",
    "SSIS": r"\bssis\b", "Spark": r"\bspark\b", "Hadoop": r"\bhadoop\b", "Hive": r"\bhive\b",
    "Kafka": r"\bkafka\b", "Airflow": r"\bairflow\b", "NoSQL": r"\bnosql\b",
    "MongoDB": r"\bmongo\s?db\b", "PostgreSQL": r"\bpostgre\s?sql\b", "MySQL": r"\bmysql\b",
    "Oracle": r"\boracle\b", "SQL Server": r"\bsql\s?server\b", "Teradata": r"\bteradata\b",
    "Snowflake": r"\bsnowflake\b", "AWS": r"\baws\b", "Azure": r"\bazure\b",
    "GCP": r"\bgcp\b|\bgoogle cloud\b", "Docker": r"\bdocker\b", "Kubernetes": r"\bkubernetes\b",
    "Git": r"\bgit\b", "Linux": r"\blinux\b", "Machine Learning": r"\bmachine learning\b",
    "Deep Learning": r"\bdeep learning\b", "TensorFlow": r"\btensorflow\b",
    "Elasticsearch": r"\belasticsearch\b", "SAP": r"\bsap\b", "Agile / Scrum": r"\bagile\b|\bscrum\b",
}

# Montant de salaire : fourchette ou montant en k€ (ex. "40K€ - 50K€", "45-60KEUR", "30/45 K€")
# ou montant mensuel (ex. "2000€ mensuels"), precede ou non du mot salaire / remuneration
MOTIF_SALAIRE_K = re.compile(r"(\d{2,3})\s*(?:k\s?€|keur|k)?\s*(?:-|à|/|et)\s*(\d{2,3})\s*(?:k\s?€|keur)"
                             r"|(\d{2,3})\s*(?:k\s?€|keur)", re.IGNORECASE)
MOTIF_SALAIRE_MENSUEL = re.compile(r"(\d[\d\s]{2,5})\s*€\s*(?:bruts?\s*)?(?:mensuels?|/\s*mois|par mois)",
                                   re.IGNORECASE)

# Departement (2 premiers chiffres du code postal, 3 pour l'outre-mer) -> region
REGIONS = {
    "Auvergne-Rhône-Alpes": ["01", "03", "07", "15", "26", "38", "42", "43", "63", "69", "73", "74"],
    "Bourgogne-Franche-Comté": ["21", "25", "39", "58", "70", "71", "89", "90"],
    "Bretagne": ["22", "29", "35", "56"],
    "Centre-Val de Loire": ["18", "28", "36", "37", "41", "45"],
    "Corse": ["20"],
    "Grand Est": ["08", "10", "51", "52", "54", "55", "57", "67", "68", "88"],
    "Hauts-de-France": ["02", "59", "60", "62", "80"],
    "Île-de-France": ["75", "77", "78", "91", "92", "93", "94", "95"],
    "Normandie": ["14", "27", "50", "61", "76"],
    "Nouvelle-Aquitaine": ["16", "17", "19", "23", "24", "33", "40", "47", "64", "79", "86", "87"],
    "Occitanie": ["09", "11", "12", "30", "31", "32", "34", "46", "48", "65", "66", "81", "82"],
    "Pays de la Loire": ["44", "49", "53", "72", "85"],
    "Provence-Alpes-Côte d'Azur": ["04", "05", "06", "13", "83", "84"],
    "Guadeloupe": ["971"], "Martinique": ["972"], "Guyane": ["973"],
    "La Réunion": ["974"], "Mayotte": ["976"],
}
REGION_PAR_DEPARTEMENT = {departement: region for region, liste in REGIONS.items() for departement in liste}


# FONCTIONS UTILITAIRES

def Ecrire_Log(message):
    """Ajoute un message horodaté dans le journal de la phase 2."""
    COMMUN.Ecrire_Log(CHEMIN_FICHIER_LOG, "[EMP] " + message)


def Lister_Offres_A_Traiter():
    """Renvoie les offres du fichier des métadonnées techniques, triées par ID_OBJET."""
    fiches = COMMUN.Lire_CSV_Metadonnees(COMMUN.CHEMIN_METADONNEES_TECHNIQUES)
    a_traiter = [(id_objet, fiche) for id_objet, fiche in fiches.items()
                 if fiche.get("type_objet") == TYPE_OBJET]
    return sorted(a_traiter, key=lambda element: int(element[0]))


def Texte_Balise(objet_html, balise, classe):
    """Renvoie le texte nettoyé de la première balise ayant cette classe, ou une chaîne vide."""
    element = objet_html.find(balise, attrs={"class": classe})
    return COMMUN.Nettoyer_Texte(element.get_text(" ")) if element else ""


# FONCTIONS D'EXTRACTION (FOURNIES PAR LE PROF, REECRITES)

def Extraire_Libelle_Emploi_EMP(objet_html):
    """Renvoie l'intitulé du poste."""
    return Texte_Balise(objet_html, "h1", "topcard__title")


def Extraire_Nom_Entreprise_EMP(objet_html):
    """Renvoie le nom de l'entreprise qui publie l'offre."""
    return Texte_Balise(objet_html, "span", "topcard__flavor")


def Extraire_Ville_Emploi_EMP(objet_html):
    """Renvoie le lieu tel qu'affiché sur l'offre, ex. 'Lyon, FR'."""
    return Texte_Balise(objet_html, "span", "topcard__flavor topcard__flavor--bullet")


def Extraire_Texte_Emploi_EMP(objet_html):
    """Renvoie le texte complet de l'offre."""
    return Texte_Balise(objet_html, "div", "description__text description__text--rich")


# NOUVELLES FONCTIONS D'EXTRACTION

def Extraire_Donnees_Structurees_EMP(objet_html):
    """Renvoie le bloc de données structurées de l'offre (JobPosting), invisible à l'écran."""
    for script in objet_html.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            donnees = json.loads(script.string or "")
        except ValueError:
            continue
        if isinstance(donnees, dict) and donnees.get("@type") == "JobPosting":
            return donnees
    return {}


def Extraire_Criteres_EMP(objet_html):
    """Renvoie les critères de l'offre : niveau hiérarchique, type de contrat, fonction, secteurs."""
    criteres = {}
    for critere in objet_html.find_all("li", attrs={"class": "job-criteria__item"}):
        libelle = critere.find("h3")
        valeur = critere.find("span")
        if libelle is None or valeur is None:
            continue
        nom_metadonnee = LIBELLES_CRITERES.get(COMMUN.Nettoyer_Texte(libelle.get_text()))
        texte_valeur = COMMUN.Nettoyer_Texte(valeur.get_text(" "))
        # "Non pertinent" = information non renseignee : traitee comme une valeur manquante
        if nom_metadonnee is not None and texte_valeur.lower() != "non pertinent":
            criteres[nom_metadonnee] = texte_valeur
    return criteres


def Extraire_Competences_EMP(texte_offre):
    """Renvoie la liste des compétences techniques citées dans le texte de l'offre."""
    texte = texte_offre.lower()
    return [competence for competence, motif in COMPETENCES.items() if re.search(motif, texte)]


def Extraire_Salaire_EMP(texte_offre):
    """Renvoie la mention de salaire de l'offre et le salaire annuel minimum et maximum en k€."""
    correspondance = MOTIF_SALAIRE_K.search(texte_offre)
    if correspondance:
        if correspondance.group(1):
            minimum, maximum = int(correspondance.group(1)), int(correspondance.group(2))
        else:
            minimum = maximum = int(correspondance.group(3))
        return COMMUN.Nettoyer_Texte(correspondance.group(0)), str(minimum), str(maximum)
    correspondance = MOTIF_SALAIRE_MENSUEL.search(texte_offre)
    if correspondance:
        mensuel = int(correspondance.group(1).replace(" ", ""))
        annuel = str(round(mensuel * 12 / 1000, 1))     # converti en annuel, en k€
        return COMMUN.Nettoyer_Texte(correspondance.group(0)), annuel, annuel
    return "", "", ""


def Extraire_Candidats_EMP(objet_html):
    """Renvoie le nombre exact de candidats (s'il est affiché) et la tranche correspondante."""
    # La balise change selon les offres (span ou figcaption) : on cherche par la classe seule
    element = objet_html.find(attrs={"class": "num-applicants__caption"})
    texte = COMMUN.Nettoyer_Texte(element.get_text(" ")) if element else ""
    nombres = re.findall(r"\d+", texte)
    if not nombres:
        return "", ""
    nombre = int(nombres[0])
    if "premiers" in texte.lower():
        return "", "Moins de " + str(nombre)
    if texte.lower().startswith("plus de"):
        return "", "Plus de " + str(nombre)
    tranche = "Moins de 25" if nombre < 25 else ("Plus de 200" if nombre > 200 else "25 à 200")
    return str(nombre), tranche


def Calculer_Lieu_EMP(donnees_structurees, lieu_affiche):
    """Renvoie la ville, le code postal, le département et la région de l'offre."""
    adresse = (donnees_structurees.get("jobLocation") or {}).get("address") or {}
    code_postal = COMMUN.Nettoyer_Texte(adresse.get("postalCode"))
    code_postal = re.match(r"\d{5}", code_postal).group(0) if re.match(r"\d{5}", code_postal) else ""

    # Ville : celle des donnees structurees, sans numero d'arrondissement (ex. 'Paris 04' -> 'Paris') ;
    # a defaut, la premiere partie du lieu affiche (ex. 'Région de Paris, France' -> 'Paris')
    ville = re.sub(r"\s+\d+$", "", COMMUN.Nettoyer_Texte(adresse.get("addressLocality")))
    if ville == "" or ville.isdigit():
        ville = re.sub(r"^Région de ", "", lieu_affiche.split(",")[0]).strip()
    ville = re.sub(r"\s+(Area|et périphérie)$", "", ville)      # ex. 'Paris Area' -> 'Paris'

    departement = ""
    if code_postal:
        departement = code_postal[:3] if code_postal.startswith("97") else code_postal[:2]
    return ville, code_postal, departement, REGION_PAR_DEPARTEMENT.get(departement, "")


# EXTRACTION D'UNE OFFRE

def Extraire_Metadonnees_EMP(fiche_technique):
    """Lit une offre en Landing Zone et renvoie ses métadonnées descriptives."""
    with open(fiche_technique["chemin_cible"], encoding="utf-8") as fichier_html:
        objet_html = BeautifulSoup(fichier_html.read(), "lxml")

    donnees = Extraire_Donnees_Structurees_EMP(objet_html)
    nom = Extraire_Nom_Entreprise_EMP(objet_html)
    lieu_affiche = Extraire_Ville_Emploi_EMP(objet_html)
    texte = Extraire_Texte_Emploi_EMP(objet_html)
    criteres = Extraire_Criteres_EMP(objet_html)
    competences = Extraire_Competences_EMP(texte)
    salaire_texte, salaire_min, salaire_max = Extraire_Salaire_EMP(texte)
    nb_candidats, tranche_candidats = Extraire_Candidats_EMP(objet_html)
    ville, code_postal, departement, region = Calculer_Lieu_EMP(donnees, lieu_affiche)

    return {
        "identifiant_offre_linkedin": fiche_technique.get("identifiant_externe", ""),
        "libelle_emploi": Extraire_Libelle_Emploi_EMP(objet_html),
        "nom_entreprise": nom,
        "nom_entreprise_normalise": COMMUN.Normaliser_Nom_Entreprise(nom),
        "lieu_affiche": lieu_affiche,
        "ville": ville,
        "code_postal": code_postal,
        "departement": departement,
        "region": region,
        "date_publication": (donnees.get("datePosted") or "")[:10],
        "niveau_hierarchique": criteres.get("niveau_hierarchique", ""),
        "type_contrat": criteres.get("type_contrat", ""),
        "fonction": criteres.get("fonction", ""),
        "secteurs": criteres.get("secteurs", ""),
        "competences": ", ".join(competences),
        "nb_competences": str(len(competences)),
        "salaire_publie": "Oui" if salaire_texte else "Non",
        "salaire_texte": salaire_texte,
        "salaire_min_k_euros": salaire_min,
        "salaire_max_k_euros": salaire_max,
        "nb_candidats": nb_candidats,
        "tranche_candidats": tranche_candidats,
        "texte_offre": texte,
    }


# PROGRAMME PRINCIPAL

def Lancer_Phase_2_EMP():
    """Extrait les métadonnées descriptives de toutes les offres et les écrit en Curated Zone."""

    debut = time.time()
    Ecrire_Log("===== DEBUT EXTRACTION DES OFFRES D'EMPLOI =====")

    offres = Lister_Offres_A_Traiter()
    Ecrire_Log("Nombre d'offres selectionnees : " + str(len(offres)))

    lignes = []
    nb_extraites = 0
    nb_erreurs = 0

    for id_objet, fiche_technique in offres:
        try:
            metadonnees = Extraire_Metadonnees_EMP(fiche_technique)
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
    print("Offres selectionnees :", len(offres))
    print("Offres extraites     :", nb_extraites)
    print("Erreurs d'extraction :", nb_erreurs)
    print("Duree du traitement  :", duree, "secondes")
    Ecrire_Log("Offres extraites : " + str(nb_extraites) + " - Erreurs : " + str(nb_erreurs))
    Ecrire_Log("Duree totale du traitement : " + str(duree) + " secondes")
    Ecrire_Log("===== FIN EXTRACTION DES OFFRES D'EMPLOI =====")


if __name__ == "__main__":
    Lancer_Phase_2_EMP()