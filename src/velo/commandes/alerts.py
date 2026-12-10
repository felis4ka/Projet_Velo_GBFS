import json
import logging
from datetime import datetime
from pathlib import Path

import requests
import yaml

logger = logging.getLogger(__name__)

data = "https://media.ilevia.fr/opendata/station_status.json"


def _extraire_feeds(gbfs: dict) -> list[dict]:
    data_gbfs = gbfs.get("data", {})
    if isinstance(data_gbfs.get("feeds"), list):
        return data_gbfs["feeds"]
    premier = next(
        (
            v
            for v in data_gbfs.values()
            if isinstance(v, dict) and isinstance(v.get("feeds"), list)
        ),
        {},
    )
    return premier.get("feeds", [])


def alerts(low_bikes=None, low_docks=None) -> None:
    """Affiche les alertes actuelles du réseau."""
    config = yaml.safe_load(
        (Path.home() / ".config/velo/config.yaml").read_text(encoding="utf-8")
    )
    seuils = config.get("alerts", {})
    nom_reseau = config.get("network", {}).get("name", "V'Lille")

    if low_bikes is None:
        low_bikes = seuils.get("low_bikes", 2)
    if low_docks is None:
        low_docks = seuils.get("low_docks", 2)

    dossier = Path(
        config.get("data", {}).get("folder", Path.home() / ".local/share/velo")
    ).expanduser()
    fichier_infos = dossier / "station_information.json"

    feeds = []
    url = data
    gbfs_url = config.get("network", {}).get("gbfs_url")
    if gbfs_url:
        try:
            gbfs = requests.get(gbfs_url, timeout=10).json()
            feeds = _extraire_feeds(gbfs)
            url = next(
                (
                    f["url"]
                    for f in feeds
                    if f.get("name") == "station_status" and f.get("url")
                ),
                data,
            )
        except Exception:
            url = data

    if fichier_infos.exists():
        infos = json.loads(fichier_infos.read_text(encoding="utf-8"))
    else:
        url_infos = next(
            (
                f["url"]
                for f in feeds
                if f.get("name") == "station_information" and f.get("url")
            ),
            None,
        )
        if url_infos:
            try:
                infos = requests.get(url_infos, timeout=10).json()
            except Exception:
                infos = {}
        else:
            infos = {}

    noms = {
        str(s["station_id"]): s["name"]
        for s in infos.get("data", {}).get("stations", [])
    }

    reponse = requests.get(url, timeout=10)
    reponse.raise_for_status()
    statuts = reponse.json()

    hors_service = []
    vides = []
    pleines = []

    for s in statuts["data"]["stations"]:
        id_station = str(s["station_id"])
        nom = f"{id_station} {noms.get(id_station, id_station)}"
        velos = s["num_bikes_available"]
        places = s["num_docks_available"]

        if not (s["is_installed"] and s["is_renting"] and s["is_returning"]):
            hors_service.append(nom)
            continue

        if velos <= low_bikes:
            vides.append(f"{nom} ({velos})")
        if places <= low_docks:
            accord = "place" if places <= 1 else "places"
            pleines.append(f"{nom} ({places} {accord})")

    date_maj = datetime.fromtimestamp(statuts["last_updated"])
    logger.info("%s - alertes du %s", nom_reseau, date_maj.strftime("%d/%m/%Y à %H:%M"))

    if not hors_service and not vides and not pleines:
        logger.info("Aucune alerte.")
        return

    logger.info(
        "Hors service (%d)  %s",
        len(hors_service),
        ", ".join(hors_service) if hors_service else "aucune",
    )
    logger.info(
        "Vide ou presque (%d)  %s", len(vides), ", ".join(vides) if vides else "aucune"
    )
    logger.info(
        "Pleine ou presque (%d)  %s",
        len(pleines),
        ", ".join(pleines) if pleines else "aucune",
    )
