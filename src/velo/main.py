import argparse
import logging
from datetime import datetime
from pathlib import Path

import yaml

from velo.commandes.alerts import alerts
from velo.commandes.collect import collect
from velo.commandes.dashboard import dashboard
from velo.commandes.favorites import favorites
from velo.commandes.history import history
from velo.commandes.init import init
from velo.commandes.query import query
from velo.commandes.refresh import refresh
from velo.commandes.stations import station_list, station_search
from velo.commandes.status import status


def configurer_logging() -> None:
    """Configure les logs vers la console et vers un fichier."""
    config_fichier = Path.home() / ".config" / "velo" / "config.yaml"
    niveau_texte = "INFO"
    if config_fichier.exists():
        config = yaml.safe_load(config_fichier.read_text(encoding="utf-8")) or {}
        niveau_texte = str(config.get("logging", {}).get("level", "INFO")).upper()

    niveau = getattr(logging, niveau_texte, logging.INFO)

    log_dir = Path.home() / ".local" / "share" / "velo" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_fichier = log_dir / "velo.log"

    logging.basicConfig(
        level=niveau,
        format="%(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_fichier, encoding="utf-8"),
        ],
        force=True,
    )


def main() -> None:
    """Point d'entrée de la commande velo."""
    configurer_logging()

    parser = argparse.ArgumentParser(prog="velo")
    sous_commandes = parser.add_subparsers(dest="commande")

    parser_init = sous_commandes.add_parser("init")
    parser_init.add_argument("--force", action="store_true")

    sous_commandes.add_parser("status")
    sous_commandes.add_parser("refresh")

    parser_station = sous_commandes.add_parser("station")
    sous_commandes_station = parser_station.add_subparsers(dest="action", required=True)
    sous_commandes_station.add_parser("list")

    parser_station_search = sous_commandes_station.add_parser("search")
    parser_station_search.add_argument("texte", type=str)

    parser_collect = sous_commandes.add_parser("collect")
    parser_collect.add_argument("-p", "--interval", type=int, default=None)
    parser_collect.add_argument("--duration")
    parser_collect.add_argument("--until")
    parser_collect.add_argument("--once", action="store_true")

    parser_alerts = sous_commandes.add_parser("alerts")
    parser_alerts.add_argument("--low-bikes", type=int, default=None)
    parser_alerts.add_argument("--low-docks", type=int, default=None)

    parser_favorites = sous_commandes.add_parser("favorites")
    sous_commandes_favorites = parser_favorites.add_subparsers(
        dest="action", required=False
    )
    sous_commandes_favorites.add_parser("list")

    parser_favorites_add = sous_commandes_favorites.add_parser("add")
    parser_favorites_add.add_argument("station_id", type=str)

    parser_favorites_remove = sous_commandes_favorites.add_parser("remove")
    parser_favorites_remove.add_argument("station_id", type=str)

    parser_history = sous_commandes.add_parser("history")
    parser_history.add_argument(
        "--from", dest="date_from", type=datetime.fromisoformat, default=None
    )
    parser_history.add_argument(
        "--to", dest="date_to", type=datetime.fromisoformat, default=None
    )

    parser_dashboard = sous_commandes.add_parser("dashboard")
    parser_dashboard.add_argument("--refresh", type=int, default=None)

    parser_query = sous_commandes.add_parser("query")
    parser_query.add_argument(
        "--metric",
        nargs="+",
        required=True,
        choices=["avg_bikes", "avg_docks", "empty_rate", "full_rate"],
    )
    parser_query.add_argument("--date", dest="date_str", type=str, default=None)
    parser_query.add_argument("--from", dest="date_from", type=str, default=None)
    parser_query.add_argument("--to", dest="date_to", type=str, default=None)
    parser_query.add_argument("--period", nargs="+", type=int, default=None)
    parser_query.add_argument("--days", nargs="+", type=str, default=None)
    parser_query.add_argument("--hours", type=str, default=None)
    parser_query.add_argument("--station", type=str, default=None)
    parser_query.add_argument(
        "--by",
        dest="group_by",
        choices=["station", "hour", "weekday", "day"],
        default=None,
    )
    parser_query.add_argument("--top", type=int, default=None)

    args = parser.parse_args()

    if args.commande == "init":
        init(force=args.force)
    elif args.commande == "refresh":
        refresh()
    elif args.commande == "status":
        status()
    elif args.commande == "station":
        if args.action == "list":
            station_list()
        elif args.action == "search":
            station_search(args.texte)
    elif args.commande == "collect":
        collect(args.interval, args.duration, args.until, args.once)
    elif args.commande == "alerts":
        alerts(args.low_bikes, args.low_docks)
    elif args.commande == "favorites":
        action = args.action or "list"
        station_id = getattr(args, "station_id", None)
        favorites(action, station_id)
    elif args.commande == "history":
        history(args.date_from, args.date_to)
    elif args.commande == "dashboard":
        dashboard(args.refresh)
    elif args.commande == "query":
        query(
            metrics=args.metric,
            date_str=args.date_str,
            date_from=args.date_from,
            date_to=args.date_to,
            periods=args.period,
            days=args.days,
            hours=args.hours,
            station=args.station,
            group_by=args.group_by,
            top=args.top,
        )


if __name__ == "__main__":
    main()
