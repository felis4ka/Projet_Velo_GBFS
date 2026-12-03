from pathlib import Path
import requests
from datetime import datetime
import re
import unicodedata


url = "https://media.ilevia.fr/opendata/station_information.json"


date = datetime.now()


def station_list():
    reponse = requests.get(url)
    reponse.raise_for_status()
    data = reponse.json()
    stations = data["data"]["stations"]


    print("ID   Station")


    for station in stations:
        identifiant = station["station_id"]
        nom = station["name"]


        print(f"{identifiant}  {nom}")


############### search ##########  


def normaliser_search(texte):
    texte= texte.lower()
    texte = unicodedata.normalize("NFD", texte)


    texte = "".join(
        caractere for caractere in texte
        if not unicodedata.combining(caractere)
    )


    texte = re.sub(r"\s+", " ", texte)
    texte = texte.strip()


    return texte


def station_search(texte):
    reponse = requests.get(url)
    reponse.raise_for_status()
    data = reponse.json()
    stations = data["data"]["stations"]


    recherche = normaliser_search(texte)


    print("ID   Station")


    for station in stations:
        identifiant = station["station_id"]
        nom = station["name"]


        nom_normalise = normaliser_search(nom)


        if recherche in nom_normalise:
            print(f"{identifiant}  {nom}")


       




if __name__ == "__main__":
    station()
