import argparse

from velo.commandes.init import init
from velo.commandes.refresh import refresh
from velo.commandes.status import status
from velo.commandes.stations import station_list
from velo.commandes.stations import station_search
from velo.commandes.collect import collect
from velo.commandes.dashboard import dashboard



def main():
    parser = argparse.ArgumentParser()
    sous_commandes = parser.add_subparsers(dest="commande")

    sous_commandes.add_parser("init")
    sous_commandes.add_parser("status")
    sous_commandes.add_parser("refresh")

    parser_station = sous_commandes.add_parser("station")

    sous_commandes_station = parser_station.add_subparsers(
        dest="action",
        required=True
    )

    sous_commandes_station.add_parser("list")

    parser_station_search = sous_commandes_station.add_parser("search")

    parser_station_search.add_argument(
        "texte",
        type=str,
    )

    parser_collect = sous_commandes.add_parser("collect")

    parser_collect.add_argument(
        '-p',
        "--interval", 
        type = int,
        default = 60
    )

    parser_collect.add_argument(
        "--duration"
    )

    parser_collect.add_argument(
        "--until"
    )

    parser_collect.add_argument(
        "--once",
        action="store_true"
    )


    parser_dashboard = sous_commandes.add_parser("dashboard")

    parser_dashboard.add_argument(
    "--refresh",
    type=int,
    default=None,
    help="Intervalle d'actualisation en secondes"
    )


    args = parser.parse_args()

    if args.commande == "init":
        init()
    elif args.commande == "refresh":
        refresh()
    elif args.commande == "status":
        status()
    elif args.commande == "dashboard":
        dashboard(args.refresh)
    elif args.commande == "station":
        if args.action == "list":
            station_list()

        elif args.action == "search":
            station_search(args.texte)

    elif args.commande == "collect":
        collect(
            args.interval, 
            args.duration,
            args.until,
            args.once
        )


if __name__ == "__main__":
    main()