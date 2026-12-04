import argparse

from velo.commandes.init import init
from velo.commandes.refresh import refresh
from velo.commandes.status import status
from velo.commandes.station import station_list
from velo.commandes.station import station_search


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

    args = parser.parse_args()

    if args.commande == "init":
        init()
    elif args.commande == "refresh":
        refresh()
    elif args.commande == "status":
        status()
    elif args.commande == "station":
        if args.action == "list":
            station_list()

        elif args.action == "search":
            station_search(args.texte)

if __name__ == "__main__":
    main()