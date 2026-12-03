import json 
from pathlib import Path
from datetime import datetime
import yaml

def alerts():
    config_fichier = Path.home() / ".config" / "velo" / "config.yaml"
    data_dir = Path.home() / ".local" / "share" / "velo"
