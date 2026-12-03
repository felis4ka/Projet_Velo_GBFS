import json
from pathlib import Path
from velo.commandes.models import Station, StationStatus


MAX_FAVORITES = 10


def load_favorites(favorites_path: Path) -> list[str]:
    """Charge la liste des identifiants des stations favorites depuis le fichier JSON."""
    if not favorites_path.exists():
        return [] 


    try:
        content = favorites_path.read_text(encoding="utf-8")
        data = json.loads(content)


        if not isinstance(data, list):
            raise ValueError("Le format du fichier des favoris est invalide.")


        return [str(item) for item in data]


    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Erreur de lecture du fichier des favoris : {exc}"
        ) from exc


def save_favorites(
    favorites_path: Path,
    favorite_ids: list[str]
) -> None:
    """Enregistre la liste des identifiants favoris dans le fichier JSON."""
    favorites_path.parent.mkdir(parents=True, exist_ok=True)


    favorites_path.write_text(
        json.dumps(favorite_ids, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def add_favorites(
    favorite_path: Path,
    station_id: str,
    stations: list[Station]
) -> list[str]:
    """Ajoute une station aux favoris après vérification des règles métier."""
    valid_ids = {s.station_id for s in stations}


    if station_id not in valid_ids:
        raise ValueError(
            f"Identifiant de station inconnu : {station_id}"
        )


    favorites = load_favorites(favorite_path)


    if station_id in favorites:
        raise ValueError(
            f"La station {station_id} est déjà dans vos favoris."
        )


    if len(favorites) >= MAX_FAVORITES:
        raise ValueError(
            f"Limite de {MAX_FAVORITES} favoris atteinte. "
            "Retirez un favori avec "
            "'velo favorites remove <id>' avant d'en ajouter."
        )


    favorites.append(station_id)
    save_favorites(favorite_path, favorites)


    return favorites


def remove_favorite(
    favorites_path: Path,
    station_id: str
) -> list[str]:
    """Retire une station des favoris."""
    favorites = load_favorites(favorites_path)


    if station_id not in favorites:
        raise ValueError(
            f"La station {station_id} n'est pas dans les favoris."
        )


    favorites.remove(station_id)
    save_favorites(favorites_path, favorites)


    return favorites




def get_favorite_details(
    favorites_path: Path,
    stations: list[Station],
    statuses: list[StationStatus],
) -> list[tuple[Station, StationStatus | None]]:
    """Retourne les stations favorites avec leur statut."""
    favorite_ids = load_favorites(favorites_path)


    stations_by_id = {s.station_id: s for s in stations}
    statuses_by_id = {st.station_id: st for st in statuses}


    result = []


    for fav_id in favorite_ids:
        station = stations_by_id.get(fav_id)


        if station is not None:
            result.append(
                (station, statuses_by_id.get(fav_id))
            )


    return result




def charger_stations() -> list[Station]:
    """Charge les informations des stations."""
    data_dir = Path.home() / ".local" / "share" / "velo"
    fichier = data_dir / "station_information.json"


    donnees = json.loads(
        fichier.read_text(encoding="utf-8")
    )


    stations = []


    for station in donnees["data"]["stations"]:
        stations.append(
            Station(
                station_id=str(station["station_id"]),
                name=station["name"],
                capacity=station["capacity"],
            )
        )


    return stations




def charger_status() -> list[StationStatus]:
    """Charge les états des stations."""
    data_dir = Path.home() / ".local" / "share" / "velo"
    fichier = data_dir / "station_status.json"


    donnees = json.loads(
        fichier.read_text(encoding="utf-8")
    )


    statuses = []


    for station in donnees["data"]["stations"]:
        statuses.append(
            StationStatus(
                station_id=str(station["station_id"]),
                bikes=station["num_bikes_available"],
                docks=station["num_docks_available"],
                is_installed=station["is_installed"],
                is_renting=station["is_renting"],
                is_returning=station["is_returning"],
                last_reported=station["last_reported"],
            )
        )


    return statuses


def favorites(action, station_id):
    """Gère la commande velo favorites."""
    data_dir = Path.home() / ".local" / "share" / "velo"
    favorites_path = data_dir / "favorites.json"


    stations = charger_stations()


    if action == "add":
        try:
            add_favorites(
                favorites_path,
                station_id,
                stations
            )
            print(f"La station {station_id} a été ajoutée aux favoris.")


        except ValueError as exc:
            print(exc)


    elif action == "remove":
        try:
            remove_favorite(
                favorites_path,
                station_id
            )
            print(f"La station {station_id} a été retirée des favoris.")


        except ValueError as exc:
            print(exc)


    elif action is None:
        statuses = charger_status()


        result = get_favorite_details(
            favorites_path,
            stations,
            statuses
        )


        if not result:
            print(
                "Aucun favori. "
                "Ajoutez une station avec 'velo favorites add <id>'."
            )
        else:
            print("ID Station Vélos Places")


            for station, status in result:
                if status is not None:
                    print(
                        f"{station.station_id} "
                        f"{station.name} "
                        f"{status.bikes} "
                        f"{status.docks}"
                    )
                else:
                    print(
                        f"{station.station_id} "
                        f"{station.name} "
                        "vide"
                    )
