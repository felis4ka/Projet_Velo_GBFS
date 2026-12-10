import json
import logging
import sys
from datetime import datetime
from pathlib import Path

import requests
import yaml

from velo.commandes.models import Station, StationStatus

logger = logging.getLogger(__name__)

MAX_FAVORITES = 10


def load_favorites(favorites_path: Path) -> list[str]:
    if not favorites_path.exists():
        return []
    try:
        data = json.loads(favorites_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as erreur:
        raise ValueError(
            f"Erreur de lecture du fichier des favoris : {erreur}"
        ) from erreur
    if not isinstance(data, list):
        raise TypeError("Le format du fichier des favoris est invalide.")
    return [str(item) for item in data]


def save_favorites(favorites_path: Path, favorite_ids: list[str]) -> None:
    favorites_path.parent.mkdir(parents=True, exist_ok=True)
    favorites_path.write_text(
        json.dumps(favorite_ids, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def add_favorites(
    favorites_path: Path, station_id: str, stations: list[Station]
) -> list[str]:
    ids_valides = {station.station_id for station in stations}
    if station_id not in ids_valides:
        raise ValueError(f"Identifiant de station inconnu : {station_id}")
    favoris = load_favorites(favorites_path)
    if station_id in favoris:
        raise ValueError(f"La station {station_id} est déjà dans vos favoris.")
    if len(favoris) >= MAX_FAVORITES:
        raise ValueError(
            f"Limite de {MAX_FAVORITES} favoris atteinte. "
            "Retirez un favori avec 'velo favorites remove <id>' avant d'en ajouter."
        )
    favoris.append(station_id)
    save_favorites(favorites_path, favoris)
    return favoris


def remove_favorite(favorites_path: Path, station_id: str) -> list[str]:
    favoris = load_favorites(favorites_path)
    if station_id not in favoris:
        raise ValueError(f"La station {station_id} n'est pas dans vos favoris.")
    favoris.remove(station_id)
    save_favorites(favorites_path, favoris)
    return favoris


def get_favorite_details(
    favorites_path: Path,
    stations: list[Station],
    statuses: list[StationStatus],
) -> list[tuple[Station, StationStatus | None]]:
    favorite_ids = load_favorites(favorites_path)
    stations_par_id = {s.station_id: s for s in stations}
    statuts_par_id = {st.station_id: st for st in statuses}
    return [
        (stations_par_id[fav_id], statuts_par_id.get(fav_id))
        for fav_id in favorite_ids
        if fav_id in stations_par_id
    ]


def etat_station(status: StationStatus | None) -> str:
    if status is None:
        return "indisponible"
    if not status.is_installed or not status.is_renting or not status.is_returning:
        return "hors service"
    if status.bikes == 0:
        return "vide"
    if status.docks == 0:
        return "pleine"
    return ""


def charger_config() -> dict:
    config_path = Path.home() / ".config" / "velo" / "config.yaml"
    if not config_path.exists():
        raise ValueError(
            f"Configuration introuvable ({config_path}). Lancez d'abord 'velo init'."
        )
    try:
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erreur:
        raise ValueError(f"Erreur de lecture de config.yaml : {erreur}") from erreur
    if not isinstance(config, dict):
        raise TypeError("Le fichier config.yaml est vide ou invalide.")
    return config


def trouver_url_flux(gbfs_url: str, nom_flux: str) -> str:
    try:
        reponse = requests.get(gbfs_url, timeout=10)
        reponse.raise_for_status()
        donnees_gbfs = reponse.json()
    except (requests.RequestException, ValueError) as erreur:
        raise ValueError(f"Impossible de récupérer gbfs.json : {erreur}") from erreur

    data_gbfs = donnees_gbfs.get("data", {})
    feeds = (
        data_gbfs.get("feeds")
        if isinstance(data_gbfs.get("feeds"), list)
        else data_gbfs.get("fr", {}).get("feeds")
        or next(
            (
                v["feeds"]
                for v in data_gbfs.values()
                if isinstance(v, dict) and "feeds" in v
            ),
            [],
        )
    )
    for feed in feeds:
        if feed.get("name") == nom_flux and feed.get("url"):
            return str(feed["url"])
    raise ValueError(f"Flux '{nom_flux}' introuvable dans gbfs.json.")


def charger_stations(network_dir: Path) -> list[Station]:
    fichier = network_dir / "station_information.json"
    if not fichier.exists():
        fichier = network_dir.parent / "station_information.json"
    if not fichier.exists():
        raise ValueError(
            f"Fichier {fichier} introuvable. Lancez d'abord 'velo init' ou 'velo refresh'."
        )
    try:
        liste_stations = json.loads(fichier.read_text(encoding="utf-8"))["data"][
            "stations"
        ]
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        raise ValueError(
            f"Erreur de lecture de station_information.json : {erreur}"
        ) from erreur
    return [
        Station(
            station_id=str(s["station_id"]),
            name=str(s["name"]),
            capacity=int(s["capacity"]),
        )
        for s in liste_stations
    ]


def charger_status(gbfs_url: str) -> list[StationStatus]:
    url_status = trouver_url_flux(gbfs_url, "station_status")
    try:
        reponse = requests.get(url_status, timeout=10)
        reponse.raise_for_status()
        liste_stations = reponse.json()["data"]["stations"]
    except (requests.RequestException, ValueError, KeyError, TypeError) as erreur:
        raise ValueError(
            f"Impossible de récupérer l'état des stations : {erreur}"
        ) from erreur
    return [
        StationStatus(
            station_id=str(s["station_id"]),
            bikes=int(s["num_bikes_available"]),
            docks=int(s["num_docks_available"]),
            is_installed=bool(s["is_installed"]),
            is_renting=bool(s["is_renting"]),
            is_returning=bool(s["is_returning"]),
            last_reported=datetime.fromtimestamp(s["last_reported"]),
        )
        for s in liste_stations
    ]


def favorites(action: str | None = None, station_id: str | None = None) -> None:
    try:
        config = charger_config()
        dossier_defaut = Path.home() / ".local" / "share" / "velo"
        dossier_base = Path(
            config.get("data", {}).get("folder", dossier_defaut)
        ).expanduser()
        network_dir = dossier_base / "vlille"
        favorites_path = network_dir / "favorites.json"
        action = action or "list"

        if action == "add":
            if not station_id:
                raise ValueError("Identifiant de station manquant.")
            stations = charger_stations(network_dir)
            add_favorites(favorites_path, station_id, stations)
            logger.info("La station %s a été ajoutée aux favoris.", station_id)

        elif action == "remove":
            if not station_id:
                raise ValueError("Identifiant de station manquant.")
            remove_favorite(favorites_path, station_id)
            logger.info("La station %s a été retirée des favoris.", station_id)

        elif action == "list":
            gbfs_url = config.get("network", {}).get("gbfs_url")
            if not gbfs_url:
                raise ValueError(
                    "Réglage 'network.gbfs_url' manquant dans config.yaml."
                )
            stations = charger_stations(network_dir)
            statuses = charger_status(str(gbfs_url))
            result = get_favorite_details(favorites_path, stations, statuses)
            if not result:
                logger.info(
                    "Aucun favori. Ajoutez une station avec 'velo favorites add <id>'."
                )
                return
            logger.info("%-5s %-30s %6s %7s", "ID", "Station", "Vélos", "Places")
            for station, status in result:
                etat = etat_station(status)
                if status is not None:
                    ligne = f"{station.station_id:<5} {station.name:<30} {status.bikes:>6} {status.docks:>7}"
                    logger.info("%s", f"{ligne}  {etat}" if etat else ligne)
                else:
                    logger.info("%-5s %-30s %s", station.station_id, station.name, etat)

    except (ValueError, TypeError) as erreur:
        logger.error("Erreur : %s", erreur)
        sys.exit(1)
