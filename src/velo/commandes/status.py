from pathlib import Path
import requests
from datetime import datetime


url_status = "https://media.ilevia.fr/opendata/station_status.json"
url_info = "https://media.ilevia.fr/opendata/station_information.json"

date = datetime.now()

def status():
    reponse = requests.get(url_status)
    reponse.raise_for_status()
    data = reponse.json()
    stations = data["data"]["stations"]

    reponse_info = requests.get(url_info)
    reponse_info.raise_for_status()
    data_info = reponse_info.json()
    stations_info = data_info["data"]["stations"]

    hors_service = []
    vides = []
    pleines = []

    total_velos = 0
    total_places = 0

    for station in stations:

        identifiant = station["station_id"]
        velos = station["num_bikes_available"]
        places = station["num_docks_available"]

        total_velos += velos
        total_places += places

        # Stations hors service
        if (not station["is_installed"]
            or not station["is_renting"]
            or not station["is_returning"]):

            hors_service.append(f"{identifiant} ")

        else:

            if velos == 0:
                vides.append(identifiant)

            if places == 0:
                pleines.append(identifiant)


    nb_stations = len(stations)
    nb_hors_service = len(hors_service)
    nb_en_service = nb_stations - nb_hors_service
    taux = total_velos / (total_velos + total_places) * 100
               

    print(f"V'Lille - alertes du {date.strftime('%d/%m/%Y à %H:%M')}")

    print(f"Stations en service {nb_en_service} / {nb_stations} "
          f"        hors service {nb_hors_service}")

    print(f"vides {len(vides)}          pleines {len(pleines)}")

    print(f"Vélos disponibles {total_velos}      places libres {total_places}")

    print(f"      taux de remplissage {taux:.0f} %")



if __name__ == "__main__":
    status()