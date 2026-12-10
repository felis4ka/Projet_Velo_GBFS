import csv
from datetime import datetime
import logging
from pathlib import Path
import time
import requests


# Permet d'afficher les erreurs et les informations de la collecte
logger = logging.getLogger(__name__)


# URL qui permet de récupérer l'état actuel des stations
url = "https://media.ilevia.fr/opendata/station_status.json"


def collect(interval=120, duration=None, until=None, once=False) -> None:

    # Si aucun intervalle n'est donné, on utilise 120 secondes
    if interval is None:
        interval = 120

    # Dossier dans lequel seront enregistrés les fichiers CSV
    data_dir = Path.home() / ".local" / "share" / "velo" / "vlille"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Transforme la durée donnée en secondes
    # Exemple : "2h" devient 7200 secondes
    if duration is not None:
        if duration.endswith("h"):
            duration = int(duration[:-1]) * 3600
        elif duration.endswith("m"):
            duration = int(duration[:-1]) * 60
        elif duration.endswith("s"):
            duration = int(duration[:-1])
        else:
            duration = int(duration)

    # Transforme la date de fin donnée en texte
    # en objet datetime pour pouvoir la comparer à l'heure actuelle
    if until is not None:
        until = datetime.strptime(until, "%Y-%m-%d %H:%M")

    # Enregistre l'heure à laquelle la collecte commence
    debut_collecte = datetime.now()

    # Compteur du nombre de relevés enregistrés
    nombre_releves = 0

    dernier_last_updated = None

    try:
        while True:

            maintenant = datetime.now()

            # Arrête la collecte lorsque la durée demandée est atteinte
            if duration is not None and (maintenant - debut_collecte).total_seconds() >= duration:
                break

            # Arrête la collecte lorsque la date de fin est atteinte
            if until is not None and maintenant >= until:
                break

            try:
                # Demande les données actuelles des stations à V'Lille
                reponse = requests.get(url, timeout=10)
                reponse.raise_for_status()
                data = reponse.json()

                last_updated = data["last_updated"]

                # Vérifie que ce relevé n'a pas déjà été enregistré
                if last_updated != dernier_last_updated:

                    # Récupère toutes les stations
                    stations = data["data"]["stations"]

                    date_releve = datetime.fromtimestamp(last_updated).astimezone()
                    timestamp = date_releve.isoformat()
                    fichier = data_dir / f"{date_releve.strftime('%Y-%m-%d')}.csv"
                    nouveau_fichier = not fichier.exists()

                    with fichier.open("a", newline="", encoding="utf-8") as csvfile:
                        writer = csv.writer(csvfile)

                        if nouveau_fichier:
                            writer.writerow([
                                "timestamp",
                                "station_id",
                                "bikes",
                                "docks",
                                "is_installed",
                                "is_renting",
                                "is_returning",
                                "last_reported",
                            ])

                        for station in stations:

                            # Transforme la date du dernier signal
                            # de la station en date lisible
                            last_reported = datetime.fromtimestamp(
                                station["last_reported"]
                            ).astimezone().isoformat()

                            # Ajoute les informations de la station
                            # dans le fichier CSV
                            writer.writerow([
                                timestamp,
                                station["station_id"],
                                station["num_bikes_available"],
                                station["num_docks_available"],
                                station["is_installed"],
                                station["is_renting"],
                                station["is_returning"],
                                last_reported,
                            ])

                    # Retient le relevé qui vient d'être enregistré
                    # pour éviter de l'enregistrer une deuxième fois
                    dernier_last_updated = last_updated

                    # Augmente le nombre de relevés enregistrés
                    nombre_releves += 1

            except Exception as erreur:
                # En cas de problème avec la récupération des données,
                # on enregistre l'erreur dans les logs
                logger.error("Erreur de réseau : %s", erreur)

            if once:
                break

            # Attend l'intervalle demandé avant de refaire un relevé
            time.sleep(interval)

    except KeyboardInterrupt:
        # Permet d'arrêter la collecte avec Ctrl+C
        pass

    # Enregistre l'heure à laquelle la collecte se termine
    fin_collecte = datetime.now()

    logger.info("Nombre de relevés : %d", nombre_releves)
    logger.info("Début : %s", debut_collecte.strftime("%d/%m/%Y %H:%M:%S"))
    logger.info("Fin : %s", fin_collecte.strftime("%d/%m/%Y %H:%M:%S"))