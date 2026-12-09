import csv
from datetime import datetime
import logging
from pathlib import Path
import yaml

logger = logging.getLogger(__name__)


def history(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> None:
    """Affiche les périodes présentes dans l'historique."""
    history_dir = Path.home() / ".local" / "share" / "velo" / "vlille"

    if not history_dir.exists():
        logger.info("Aucun historique.")
        logger.info("Lancez d'abord la commande velo collect.")
        return

    releves = []

    for fichier in sorted(history_dir.glob("*.csv")):
        try:
            with fichier.open("r", encoding="utf-8", newline="") as csvfile:
                lignes = csv.DictReader(csvfile)

                timestamps = set()

                for ligne in lignes:
                    if ligne.get("timestamp"):
                        timestamp = datetime.fromisoformat(ligne["timestamp"])
                        timestamps.add(timestamp)

        except (OSError, ValueError) as erreur:
            logger.error("Impossible de lire le fichier %s : %s", fichier, erreur)
            continue

        for timestamp in timestamps:
            if date_from is not None and timestamp.date() < date_from.date():
                continue

            if date_to is not None and timestamp.date() > date_to.date():
                continue

            releves.append(timestamp)

    releves.sort()

    if not releves:
        logger.info("Aucun historique.")
        logger.info("Lancez d'abord la commande velo collect.")
        return

    seuil = 5 * 60
    periodes = []

    debut = precedent = releves[0]
    nombre_releves = 1

    for date_releve in releves[1:]:
        if (date_releve - precedent).total_seconds() <= seuil:
            precedent = date_releve
            nombre_releves += 1
        else:
            periodes.append((debut, precedent, nombre_releves))
            debut = precedent = date_releve
            nombre_releves = 1

    periodes.append((debut, precedent, nombre_releves))

    logger.info(
        "Historique V'Lille : %d périodes, %d relevés",
        len(periodes),
        len(releves),
    )

    logger.info("# Début              Fin                 Durée      Relevés")

    for numero, (debut, fin, nombre) in enumerate(periodes, start=1):
        duree = fin - debut
        heures = int(duree.total_seconds() // 3600)
        minutes = int((duree.total_seconds() % 3600) // 60)

        logger.info(
            "%d %s %s %d h %02d %d",
            numero,
            debut.strftime("%d/%m/%Y %H:%M"),
            fin.strftime("%d/%m/%Y %H:%M"),
            heures,
            minutes,
            nombre,
        )