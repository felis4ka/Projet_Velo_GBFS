import time
import os
from pathlib import Path
from datetime import datetime
import yaml
import requests

from velo.commandes.status import status
from velo.commandes.favorites import favorites
from velo.commandes.alerts import alerts


config_fichier = Path.home() / ".config" / "velo" / "config.yaml"

def dashboard(refresh=None):

    with open(config_fichier, "r", encoding="utf-8") as fichier:
        config = yaml.safe_load(fichier)

    if refresh_seconds is None:
        refresh_seconds = config.get("refresh_seconds", 60)

    dernieres_donnees = "Aucune donnée disponible."
    derniere_date = None
    erreur = None


    try:
        
        while True:

            os.system("cls")

            date = datetime.now()

            print("V'Lille - Tableau de bord")
            print(f"Actualisation du {date:%d/%m/%Y à %H:%M:%S}")

            try:

                print("Status de la station V'Lille :")
                status()

                print("Stations favorites")
                #load_favorites

            except requests.exceptions.RequestException as e :
                print(f"Erreur du réseau : {e}")

            for secondes in range(refresh, 0, -1):
                print(
                    f"\rProchaine actualisation dans {secondes:2d} s",
                    end="",
                    flush=True
                )
                time.sleep(1)

    except KeyboardInterrupt:
        print("\nFermeture du dashboard.")

