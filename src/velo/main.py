import argparse

from velo.commandes.init import init
from velo.commandes.refresh import refresh
from velo.commandes.status import status
from velo.commandes.favorites import favorites


def main():
    parser = argparse.ArgumentParser()
    sous_commandes = parser.add_subparsers(dest="commande")

    sous_commandes.add_parser("init")
    sous_commandes.add_parser("status")
    sous_commandes.add_parser("refresh")
    favorites_parser = sous_commandes.add_parser("favorites")
    favorites_parser.add_argument("action", nargs="?")
    favorites_parser.add_argument("station_id", nargs="?")


    args = parser.parse_args()

    if args.commande == "init":
        init()
    elif args.commande == "refresh":
        refresh()
    if args.commande == "status":
        status()
    elif args.commande == "favorites":
        favorites(args.action, args.station_id)


if __name__ == "__main__":
    main()