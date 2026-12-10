import logging
import re
import unicodedata

import requests

logger = logging.getLogger(__name__)

url = "https://media.ilevia.fr/opendata/station_information.json"


def _charger_stations() -> list[dict]:
    reponse = requests.get(url, timeout=10)
    reponse.raise_for_status()
    return reponse.json()["data"]["stations"]


def normaliser_search(texte: str) -> str:
    texte = texte.lower()
    texte = unicodedata.normalize("NFD", texte)
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte


def station_list() -> None:
    stations = _charger_stations()
    logger.info("ID   Station")
    for station in stations:
        logger.info("%s  %s", station["station_id"], station["name"])


def station_search(texte: str) -> None:
    stations = _charger_stations()
    recherche = normaliser_search(texte)
    logger.info("ID   Station")
    for station in stations:
        if recherche in normaliser_search(station["name"]):
            logger.info("%s  %s", station["station_id"], station["name"])
