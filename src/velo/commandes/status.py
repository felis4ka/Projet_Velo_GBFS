from datetime import datetime
import logging
from pathlib import Path
import requests

logger = logging.getLogger(__name__)

url_status = "https://media.ilevia.fr/opendata/station_status.json"
url_info = "https://media.ilevia.fr/opendata/station_information.json"


def status() -> None:
    """Affiche l'état global du réseau V'Lille."""
    date = datetime.now()
    network_dir = Path.home() / ".local" / "share" / "velo" / "vlille"
    fichier_info = network_dir / "station_information.json"

    reponse = requests.get(url_status, timeout=10)
    reponse.raise_for_status()
    data = reponse.json()
    stations = data["data"]["stations"]

    if fichier_info.exists():
        import json
        data_info = json.loads(fichier_info.read_text(encoding="utf-8"))
    else:
        reponse_info = requests.get(url_info, timeout=10)
        reponse_info.raise_for_status()
        data_info = reponse_info.json()

    stations_info = data_info["data"]["stations"]
    noms_stations = {
        s["station_id"]: s.get("name", s["station_id"])
        for s in stations_info
    }

    hors_service = []
    vides = []
    pleines = []

    total_velos = 0
    total_places = 0

    for station in stations:
        identifiant = station["station_id"]
        nom = noms_stations.get(identifiant, identifiant)
        velos = station["num_bikes_available"]
        places = station["num_docks_available"]

        total_velos += velos
        total_places += places

        if (
            not station["is_installed"]
            or not station["is_renting"]
            or not station["is_returning"]
        ):
            hors_service.append(nom)
        else:
            if velos == 0:
                vides.append(nom)
            if places == 0:
                pleines.append(nom)

    nb_stations = len(stations)
    nb_hors_service = len(hors_service)
    nb_en_service = nb_stations - nb_hors_service
    total_capacite = total_velos + total_places
    taux = (total_velos / total_capacite * 100) if total_capacite > 0 else 0.0

    logger.info("V'Lille - état du %s", date.strftime("%d/%m/%Y à %H:%M"))
    logger.info(
        "Stations en service %d / %d        hors service %d",
        nb_en_service,
        nb_stations,
        nb_hors_service,
    )
    logger.info("vides %d          pleines %d", len(vides), len(pleines))
    logger.info(
        "Vélos disponibles %d      places libres %d",
        total_velos,
        total_places,
    )
    logger.info("      taux de remplissage %.0f %%", taux)