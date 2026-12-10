import logging
import time
from datetime import datetime
from pathlib import Path

import requests
import yaml
from rich.console import Console
from rich.live import Live
from rich.panel import Panel

from velo.commandes.alerts import alerts
from velo.commandes.favorites import favorites
from velo.commandes.status import status

config_fichier = Path.home() / ".config" / "velo" / "config.yaml"
favorites_fichier = (
    Path.home() / ".local" / "share" / "velo" / "ville" / "favorites.json"
)

logger = logging.getLogger(__name__)
console = Console()


def dashboard(refresh=None):

    with open(config_fichier, "r", encoding="utf-8") as fichier:
        config = yaml.safe_load(fichier)

    if refresh is None:
        refresh = config["dashboard"].get("refresh_seconds", 60)

    try:
        while True:
            console.clear()

            date = datetime.now()

            console.print(
                Panel(
                    f"Actualisation du {date:%d/%m/%Y à %H:%M:%S}",
                    title="V'Lille - Tableau de bord",
                    style="bold cyan",
                )
            )

            try:
                console.rule("[bold green]Status de la station V'Lille")
                status()

                console.rule("[bold yellow]Stations favorites")
                favorites()

                console.rule("[bold red]Alertes")
                alerts()

            except requests.exceptions.RequestException as e:
                console.print(f"[bold red]Erreur du réseau :[/bold red] {e}")

            with Live(console=console, transient=True) as live:
                for secondes in range(refresh, 0, -1):
                    live.update(
                        f"[dim]Prochaine actualisation dans {secondes:2d} s[/dim]"
                    )
                    time.sleep(1)

    except KeyboardInterrupt:
        console.print("\n[bold]Fermeture du dashboard.[/bold]")
