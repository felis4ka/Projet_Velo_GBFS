import logging
from pathlib import Path
import requests
import yaml

logger = logging.getLogger(__name__)


def init(force: bool = False) -> None:
    """Initialise la configuration, les dossiers de données et télécharge les fichiers GBFS initiaux."""
    config_dir = Path.home() / ".config" / "velo"
    config_fichier = config_dir / "config.yaml"
    data_dir = Path.home() / ".local" / "share" / "velo"
    network_dir = data_dir / "vlille"

    config_dir.mkdir(parents=True, exist_ok=True)
    network_dir.mkdir(parents=True, exist_ok=True)

    url = "https://media.ilevia.fr/opendata/gbfs.json"

    config_defaut = {
        "network": {
            "name": "V'Lille",
            "gbfs_url": url,
        },
        "data": {
            "folder": str(data_dir),
        },
        "refresh": {
            "max_age_days": 7,
        },
        "collect": {
            "interval_seconds": 120,
        },
        "alerts": {
            "low_bikes": 2,
            "low_docks": 2,
        },
        "dashboard": {
            "refresh_seconds": 60,
        },
        "logging": {
            "level": "INFO",
        },
    }

    if config_fichier.exists() and not force:
        logger.info("La configuration existe déjà : %s", config_fichier)
    else:
        config_fichier.write_text(
            yaml.safe_dump(config_defaut, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        logger.info("Configuration créée : %s", config_fichier)

    logger.info("Dossier de données créé : %s/", data_dir)

    data = [
        "system_information",
        "station_information",
        "vehicle_types",
    ]

    nb_stations = 0
    connexion_ok = True

    try:
        reponse_gbfs = requests.get(url, timeout=10)
        reponse_gbfs.raise_for_status()
        donnees_gbfs = reponse_gbfs.json()

        data_gbfs = donnees_gbfs.get("data", {})
        if "feeds" in data_gbfs:
            feeds = data_gbfs["feeds"]
        else:
            langue = "fr" if "fr" in data_gbfs else next(iter(data_gbfs))
            feeds = data_gbfs[langue]["feeds"]

        urls_feeds = {feed["name"]: feed["url"] for feed in feeds}

        for donnees in data:
            if donnees not in urls_feeds:
                raise KeyError(f"Flux '{donnees}' absent de gbfs.json")

            reponse = requests.get(urls_feeds[donnees], timeout=10)
            reponse.raise_for_status()

            (network_dir / f"{donnees}.json").write_text(
                reponse.text, encoding="utf-8"
            )
            if donnees == "station_information":
                donnees_json = reponse.json()
                nb_stations = len(donnees_json["data"]["stations"])

    except (requests.RequestException, KeyError, ValueError, StopIteration) as err:
        connexion_ok = False
        logger.warning("Avertissement : échec de la connexion à V'Lille (%s)", err)

    if connexion_ok:
        logger.info("Connexion à V'Lille : OK (%d stations)", nb_stations)