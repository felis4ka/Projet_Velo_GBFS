from pathlib import Path
import requests
from datetime import datetime
import csv
import time


url_status = "https://media.ilevia.fr/opendata/station_status.json"


def collect(interval=60, duration=None, until=None, once=False):

    data_dir = Path.home() / ".local" / "share" / "velo"

    if duration is not None:
        if duration.endswith("h"):
            duration = int(duration[:-1]) * 3600
        elif duration.endswith("m"):
            duration = int(duration[:-1]) * 60

    if until is not None:
        until = datetime.strptime(until, "%Y-%m-%d %H:%M")

    debut_collecte = datetime.now() 
    nombre_releves = 0
    dernier_last_updated = None # Retient la date du dernier relever pour éviter les doublons

    try: 
        while True: # Permet de faire la collecte en continue
            maintenant = datetime.now()

            if duration is not None and (maintenant - debut_collecte).total_seconds() >= duration: # On compare le temps écoulé depuis le début et on sort de la collecte quand la durée est atteinte
                break 

            if until is not None and maintenant >= until: # On fait la même chose avec until, mais on compare l'heure actuelle avec la date et l'heure de fin qui est demandé
                break

            try: # On récupère les données avec requests, on télécharge station_status et on transforme la réponse en données python
                reponse = requests.get(url_status)
                reponse.raise_for_status()
                data = reponse.json()

                last_updated = data["last_updated"]

                if last_updated != dernier_last_updated: # On évite les doublons
                    stations = data["data"]["stations"]
                    date_releve = datetime.fromtimestamp(last_updated) # Permet de transformer le timestamp en date
                    fichier = data_dir / date_releve.strftime("%Y-%m-%d.csv")

                    nouveau_fichier = not fichier.exists()

                    with fichier.open("a", newline="", encoding="utf-8") as csvfile:
                        writer = csv.writer(csvfile)

                        if nouveau_fichier:
                            writer.writerow([
                                "num_bikes_available",
                                "num_docks_available",
                                "is_installed",
                                "is_renting", 
                                "is_returning"
                            ])

                        for station in stations: # On parcourt les stations du réseau et on y met nos données
                            writer.writerow([
                                station["station_id"],
                                station["num_bikes_available"], 
                                station["num_docks_available"],
                                station["is_installed"], 
                                station["is_renting"],
                                station["is_returning"]
                            ])

                        dernier_last_updated = last_updated
                        nombre_releves += 1

            except Exception as erreur:
                print(f"Erreur de réseau : {erreur}")

            if once: 
                break

            time.sleep(interval)

    except KeyboardInterrupt:
        pass

    fin_collecte = datetime.now()

    print(f"Nombre de relevés : {nombre_releves}")
    print(f"Début : {debut_collecte.strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"Fin : {fin_collecte.strftime('%d/%m/%Y %H:%M:%S')}")
