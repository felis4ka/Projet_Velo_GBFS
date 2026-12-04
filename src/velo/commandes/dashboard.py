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

    if refresh is None:
        refresh = config.get("refresh", 60)

    dernieres_donnees = "Aucune donnée disponible."
    derniere_date = None
    erreur = None


    try:
        
        while True:

            for secondes in range(60, 0, -1):
                print(
                    f"\rProchaine actualisation dans {secondes:2d} s",
                    end="",
                    flush=True
                )

            
    except requests.exceptions.RequestException as e :
        erreur = str(e)

    os.system("cls")

    except KeyboardInterrupt:
        print("\nFermeture du dashboard.")

