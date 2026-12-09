from datetime import datetime
import logging
from pathlib import Path
import requests

logger = logging.getLogger(__name__)


def refresh() -> None:
    """Retélécharge les fichiers GBFS statiques et affiche la date et le nombre de stations."""
    data_dir = Path.home() / ".local" / "share" / "velo"
    network_dir = data_dir / "vlille"
    network_dir.mkdir(parents=True, exist_ok=True)

    url = "https://media.ilevia.fr/opendata/gbfs.json"
    data = [
        "system_information.json",
        "station_information.json",
        "vehicle_types.json",
    ]

    nb_stations = 0
    date_maj = "inconnue"

    try:
        reponse = requests.get(url, timeout=10)
        reponse.raise_for_status()
        donnees_json = reponse.json()

        if "last_updated" in donnees_json:
            date_maj = datetime.fromtimestamp(donnees_json["last_updated"]).strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        for donnees in data:
            nom_feed = donnees.replace(".json", "")
            for fichier in donnees_json["data"]["en"]["feeds"]:
                if fichier["name"] == nom_feed:
                    reponse_feed = requests.get(fichier["url"], timeout=10)
                    reponse_feed.raise_for_status()

                    (network_dir / donnees).write_text(
                        reponse_feed.text,
                        encoding="utf-8",
                    )

                    if donnees == "station_information.json":
                        donnees_station = reponse_feed.json()
                        nb_stations = len(donnees_station["data"]["stations"])

        logger.info("Les fichiers ont été de nouveau téléchargé.")

    except (requests.RequestException, KeyError, ValueError, TypeError) as err:
        logger.error("Erreur lors de l'actualisation des données : %s", err)