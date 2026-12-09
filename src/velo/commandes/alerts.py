import json
from datetime import datetime
from pathlib import Path

import requests
import yaml


def alerts(low_bikes=None, low_docks=None):
    """Affiche les alertes actuelles du réseau."""
    config = yaml.safe_load((Path.home() / ".config/velo/config.yaml").read_text(encoding="utf-8"))
    seuils = config.get("alerts", {})
    nom_reseau = config["network"].get("name", "V'Lille")

    # Priorité : option CLI > config.yaml > 2 par défaut ("is not None" car 0 est un seuil valable)
    low_bikes = low_bikes if low_bikes is not None else seuils.get("low_bikes", 2)
    low_docks = low_docks if low_docks is not None else seuils.get("low_docks", 2)

    # Dictionnaire {id_station: nom}, ex. {"43": "Gare Lille Flandres"}
    dossier = Path(config.get("data", {}).get("folder", Path.home() / ".local/share/velo"))
    infos = json.loads((dossier / "station_information.json").read_text(encoding="utf-8"))
    noms = {str(s["station_id"]): s["name"] for s in infos["data"]["stations"]}

    # gbfs.json contient l'URL du flux station_status
    gbfs = requests.get(config["network"]["gbfs_url"], timeout=10).json()
    feeds = next(iter(gbfs["data"].values()))["feeds"]
    url = next(f["url"] for f in feeds if f["name"] == "station_status")
    statuts = requests.get(url, timeout=10).json()

    hors_service, vides, pleines = [], [], []
    for s in statuts["data"]["stations"]:
        id_station = str(s["station_id"])
        nom = f"{id_station} {noms.get(id_station, id_station)}"
        velos, places = s["num_bikes_available"], s["num_docks_available"]

        # Une station hors service n'est pas signalée une seconde fois
        if not (s["is_installed"] and s["is_renting"] and s["is_returning"]):
            hors_service.append(nom)
            continue
        if velos <= low_bikes:
            vides.append(f"{nom} ({velos})")
        if places <= low_docks:
            pleines.append(f"{nom} ({places} {'place' if places <= 1 else 'places'})")

    date_maj = datetime.fromtimestamp(statuts["last_updated"])
    print(f"{nom_reseau} - alertes du {date_maj:%d/%m/%Y à %H:%M}")
    if not (hors_service or vides or pleines):
        print("Aucune alerte.")
        return

    for titre, liste in [("Hors service", hors_service), ("Vide ou presque", vides), ("Pleine ou presque", pleines)]:
        print(f"{titre} ({len(liste)})".ljust(24) + (", ".join(liste) or "aucune"))


if __name__ == "__main__":
    alerts()