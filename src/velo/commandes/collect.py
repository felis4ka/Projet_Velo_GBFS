import csv
import logging
import time
from datetime import datetime
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

url_status = "https://media.ilevia.fr/opendata/station_status.json"


def collect(interval=120, duration=None, until=None, once=False) -> None:
    if interval is None:
        interval = 120

    data_dir = Path.home() / ".local" / "share" / "velo" / "vlille"
    data_dir.mkdir(parents=True, exist_ok=True)

    if duration is not None:
        if duration.endswith("h"):
            duration = int(duration[:-1]) * 3600
        elif duration.endswith("m"):
            duration = int(duration[:-1]) * 60
        elif duration.endswith("s"):
            duration = int(duration[:-1])
        else:
            duration = int(duration)

    if until is not None:
        until = datetime.strptime(until, "%Y-%m-%d %H:%M")

    debut_collecte = datetime.now()
    nombre_releves = 0
    dernier_last_updated = None

    try:
        while True:
            maintenant = datetime.now()

            if (
                duration is not None
                and (maintenant - debut_collecte).total_seconds() >= duration
            ):
                break

            if until is not None and maintenant >= until:
                break

            try:
                reponse = requests.get(url_status, timeout=10)
                reponse.raise_for_status()
                data = reponse.json()

                last_updated = data["last_updated"]

                if last_updated != dernier_last_updated:
                    stations = data["data"]["stations"]

                    date_releve = datetime.fromtimestamp(last_updated).astimezone()
                    timestamp = date_releve.isoformat()

                    fichier = data_dir / f"{date_releve.strftime('%Y-%m-%d')}.csv"

                    nouveau_fichier = not fichier.exists()

                    with fichier.open("a", newline="", encoding="utf-8") as csvfile:
                        writer = csv.writer(csvfile)

                        if nouveau_fichier:
                            writer.writerow(
                                [
                                    "timestamp",
                                    "station_id",
                                    "bikes",
                                    "docks",
                                    "is_installed",
                                    "is_renting",
                                    "is_returning",
                                    "last_reported",
                                ]
                            )

                        for station in stations:
                            last_reported = (
                                datetime.fromtimestamp(station["last_reported"])
                                .astimezone()
                                .isoformat()
                            )

                            writer.writerow(
                                [
                                    timestamp,
                                    station["station_id"],
                                    station["num_bikes_available"],
                                    station["num_docks_available"],
                                    station["is_installed"],
                                    station["is_renting"],
                                    station["is_returning"],
                                    last_reported,
                                ]
                            )

                    dernier_last_updated = last_updated
                    nombre_releves += 1

            except Exception as erreur:
                logger.error("Erreur de réseau : %s", erreur)

            if once:
                break

            time.sleep(interval)

    except KeyboardInterrupt:
        pass

    fin_collecte = datetime.now()

    logger.info("Nombre de relevés : %d", nombre_releves)
    logger.info("Début : %s", debut_collecte.strftime("%d/%m/%Y %H:%M:%S"))
    logger.info("Fin : %s", fin_collecte.strftime("%d/%m/%Y %H:%M:%S"))
