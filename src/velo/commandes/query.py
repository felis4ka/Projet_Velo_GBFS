import csv
import json
import logging
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

METRIQUES_VALIDES = ("avg_bikes", "avg_docks", "empty_rate", "full_rate")
GROUPES_VALIDES = ("station", "hour", "weekday", "day")

JOURS_SEMAINE = [
    "Lundi",
    "Mardi",
    "Mercredi",
    "Jeudi",
    "Vendredi",
    "Samedi",
    "Dimanche",
]

CORRESPONDANCE_JOURS = {
    "lundi": 0,
    "lun": 0,
    "mon": 0,
    "monday": 0,
    "mardi": 1,
    "mar": 1,
    "tue": 1,
    "tuesday": 1,
    "mercredi": 2,
    "mer": 2,
    "wed": 2,
    "wednesday": 2,
    "jeudi": 3,
    "jeu": 3,
    "thu": 3,
    "thursday": 3,
    "vendredi": 4,
    "ven": 4,
    "fri": 4,
    "friday": 4,
    "samedi": 5,
    "sam": 5,
    "sat": 5,
    "saturday": 5,
    "dimanche": 6,
    "dim": 6,
    "sun": 6,
    "sunday": 6,
}


@dataclass
class LigneReleve:
    """Une ligne de relevé issue d'un fichier CSV d'historique."""

    timestamp: datetime
    station_id: str
    bikes: int
    docks: int
    is_installed: bool
    is_renting: bool
    is_returning: bool


@dataclass
class Periode:
    """Une suite continue de relevés sans interruption."""

    numero: int
    debut: datetime
    fin: datetime
    nb_releves: int


def _vers_booleen(valeur: str | None) -> bool:
    """Convertit un texte CSV en booléen."""
    if valeur is None:
        return False
    return str(valeur).strip().lower() in ("true", "1", "yes", "oui")


def _parse_date(texte: str, fin_journee: bool = False) -> datetime:
    """Convertit une date ou date+heure texte en datetime (sans fuseau)."""
    texte = texte.strip()
    try:
        date_obj = datetime.fromisoformat(texte)
    except ValueError as erreur:
        raise ValueError(f"Format de date invalide : '{texte}'") from erreur

    if date_obj.tzinfo is not None:
        date_obj = date_obj.replace(tzinfo=None)

    # si seule la date AAAA-MM-JJ est fournie pour --to, on inclut toute la journée
    if fin_journee and len(texte) == 10:
        date_obj = date_obj.replace(hour=23, minute=59, second=59)

    return date_obj


def _date_par_defaut_fichier(fichier: Path) -> datetime:
    """Retourne une date à partir du nom du fichier CSV si la colonne timestamp manque."""
    try:
        return datetime.strptime(fichier.stem, "%Y-%m-%d")
    except ValueError:
        return datetime.fromtimestamp(fichier.stat().st_mtime)


def charger_config() -> dict:
    """Charge config.yaml s'il existe, sinon renvoie un dictionnaire vide."""
    config_path = Path.home() / ".config" / "velo" / "config.yaml"
    if not config_path.exists():
        return {}

    try:
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erreur:
        raise ValueError(f"Erreur de lecture de config.yaml : {erreur}") from erreur

    if config is None:
        return {}
    if not isinstance(config, dict):
        raise TypeError("Le fichier config.yaml est invalide.")

    return config


def charger_noms_stations(network_dir: Path) -> dict[str, str]:
    """Charge la correspondance station_id -> nom depuis station_information.json."""
    fichier = network_dir / "station_information.json"
    if not fichier.exists():
        return {}

    try:
        donnees = json.loads(fichier.read_text(encoding="utf-8"))
        stations = donnees.get("data", {}).get("stations", [])
    except OSError, ValueError, TypeError:
        return {}

    noms: dict[str, str] = {}
    for station in stations:
        if "station_id" in station and "name" in station:
            noms[str(station["station_id"])] = str(station["name"])
    return noms


def lister_fichiers_csv(network_dir: Path) -> list[Path]:
    """Retourne tous les fichiers CSV d'historique (dossier history/ et racine réseau)."""
    fichiers: list[Path] = []
    history_dir = network_dir / "history"

    if history_dir.exists():
        fichiers.extend(sorted(history_dir.glob("*.csv")))

    if network_dir.exists():
        fichiers.extend(sorted(network_dir.glob("*.csv")))

    return fichiers


def charger_historique(network_dir: Path) -> list[LigneReleve]:
    """Lit les fichiers CSV d'historique en ignorant proprement les lignes invalides."""
    fichiers = lister_fichiers_csv(network_dir)
    lignes: list[LigneReleve] = []

    for fichier in fichiers:
        date_fichier = _date_par_defaut_fichier(fichier)
        try:
            with fichier.open("r", encoding="utf-8", newline="") as csvfile:
                lecteur = csv.DictReader(csvfile)
                for numero_ligne, row in enumerate(lecteur, start=2):
                    try:
                        # compatibilité avec le format officiel (timestamp, bikes, docks)
                        # et le format actuel de collect.py (num_bikes_available, num_docks_available)
                        brut_ts = row.get("timestamp")
                        if brut_ts:
                            ts = _parse_date(brut_ts)
                        else:
                            ts = date_fichier

                        brut_bikes = row.get("bikes")
                        if brut_bikes is None:
                            brut_bikes = row.get("num_bikes_available")

                        brut_docks = row.get("docks")
                        if brut_docks is None:
                            brut_docks = row.get("num_docks_available")

                        station_id = row.get("station_id")
                        if not station_id or brut_bikes is None or brut_docks is None:
                            raise ValueError("colonnes obligatoires manquantes")

                        lignes.append(
                            LigneReleve(
                                timestamp=ts,
                                station_id=str(station_id).strip(),
                                bikes=int(brut_bikes),
                                docks=int(brut_docks),
                                is_installed=_vers_booleen(row.get("is_installed")),
                                is_renting=_vers_booleen(row.get("is_renting")),
                                is_returning=_vers_booleen(row.get("is_returning")),
                            )
                        )
                    except (ValueError, TypeError) as erreur:
                        logger.warning(
                            "Ligne ignorée dans %s (ligne %d) : %s",
                            fichier.name,
                            numero_ligne,
                            erreur,
                        )
        except OSError as erreur:
            logger.warning("Impossible de lire %s : %s", fichier.name, erreur)

    return lignes


def detecter_periodes(
    lignes: list[LigneReleve],
    seuil_secondes: int,
) -> tuple[list[Periode], dict[datetime, int]]:
    """Regroupe les timestamps en périodes continues selon le seuil d'interruption."""
    timestamps = sorted({ligne.timestamp for ligne in lignes})
    if not timestamps:
        return [], {}

    periodes: list[Periode] = []
    ts_vers_periode: dict[datetime, int] = {}

    numero = 1
    debut = timestamps[0]
    precedent = timestamps[0]
    nb_releves = 1
    ts_vers_periode[timestamps[0]] = numero

    for ts in timestamps[1:]:
        ecart = (ts - precedent).total_seconds()
        if ecart <= seuil_secondes:
            precedent = ts
            nb_releves += 1
        else:
            periodes.append(Periode(numero, debut, precedent, nb_releves))
            numero += 1
            debut = ts
            precedent = ts
            nb_releves = 1
        ts_vers_periode[ts] = numero

    periodes.append(Periode(numero, debut, precedent, nb_releves))
    return periodes, ts_vers_periode


def _parser_jours(days: list[str]) -> set[int]:
    """Convertit l'option --days en ensemble d'indices de jours (0=lundi .. 6=dimanche)."""
    jours_choisis: set[int] = set()

    for element in days:
        for morceau in element.split(","):
            mot = morceau.strip().lower()
            if not mot:
                continue
            if mot == "weekdays":
                jours_choisis.update({0, 1, 2, 3, 4})
            elif mot == "weekend":
                jours_choisis.update({5, 6})
            elif mot in CORRESPONDANCE_JOURS:
                jours_choisis.add(CORRESPONDANCE_JOURS[mot])
            else:
                raise ValueError(f"Jour inconnu dans --days : '{morceau}'")

    return jours_choisis


def _parser_heures(hours: str) -> tuple[int, int]:
    """Parse une plage horaire du type '7-9' en (debut, fin)."""
    morceaux = hours.strip().split("-")
    if len(morceaux) != 2:
        raise ValueError(f"Format d'heures invalide : '{hours}' (attendu ex: 7-9)")

    try:
        debut = int(morceaux[0])
        fin = int(morceaux[1])
    except ValueError as erreur:
        raise ValueError(
            f"Format d'heures invalide : '{hours}' (attendu ex: 7-9)"
        ) from erreur

    if debut < 0 or debut > 23 or fin < 0 or fin > 24 or debut > fin:
        raise ValueError(f"Plage horaire invalide : '{hours}'")

    return debut, fin


def filtrer_lignes(
    lignes: list[LigneReleve],
    ts_vers_periode: dict[datetime, int],
    date_str: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    periods: list[int] | None = None,
    days: list[str] | None = None,
    hours: str | None = None,
    station: str | None = None,
) -> list[LigneReleve]:
    """Applique tous les filtres de sélection sur les lignes de relevés."""
    date_cible = _parse_date(date_str).date() if date_str else None
    borne_debut = _parse_date(date_from) if date_from else None
    borne_fin = _parse_date(date_to, fin_journee=True) if date_to else None
    periodes_autorisees = set(periods) if periods else None
    jours_autorises = _parser_jours(days) if days else None
    plage_heures = _parser_heures(hours) if hours else None

    resultat: list[LigneReleve] = []
    for ligne in lignes:
        if date_cible is not None and ligne.timestamp.date() != date_cible:
            continue
        if borne_debut is not None and ligne.timestamp < borne_debut:
            continue
        if borne_fin is not None and ligne.timestamp > borne_fin:
            continue
        if (
            periodes_autorisees is not None
            and ts_vers_periode.get(ligne.timestamp) not in periodes_autorisees
        ):
            continue
        if (
            jours_autorises is not None
            and ligne.timestamp.weekday() not in jours_autorises
        ):
            continue
        if plage_heures is not None:
            heure_debut, heure_fin = plage_heures
            heure = ligne.timestamp.hour
            # pour 7-9 on prend les heures 7h et 8h (de 7h00 à 8h59)
            if heure_debut == heure_fin:
                if heure != heure_debut:
                    continue
            elif not (heure_debut <= heure < heure_fin):
                continue
        if station is not None and ligne.station_id != str(station):
            continue

        resultat.append(ligne)

    return resultat


def calculer_metriques(
    lignes: list[LigneReleve], metrics: list[str]
) -> dict[str, float]:
    """Calcule les métriques demandées sur un groupe de lignes."""
    total = len(lignes)
    if total == 0:
        return {m: 0.0 for m in metrics}

    somme_velos = 0
    somme_places = 0
    nb_vides = 0
    nb_pleines = 0

    for ligne in lignes:
        somme_velos += ligne.bikes
        somme_places += ligne.docks
        en_service = ligne.is_installed and ligne.is_renting and ligne.is_returning
        if en_service:
            if ligne.bikes == 0:
                nb_vides += 1
            if ligne.docks == 0:
                nb_pleines += 1

    valeurs: dict[str, float] = {}
    for metrique in metrics:
        if metrique == "avg_bikes":
            valeurs[metrique] = somme_velos / total
        elif metrique == "avg_docks":
            valeurs[metrique] = somme_places / total
        elif metrique == "empty_rate":
            valeurs[metrique] = (nb_vides / total) * 100
        elif metrique == "full_rate":
            valeurs[metrique] = (nb_pleines / total) * 100

    return valeurs


def _formater_valeur(metrique: str, valeur: float) -> str:
    """Met en forme une métrique pour l'affichage terminal."""
    if metrique in ("empty_rate", "full_rate"):
        return f"{valeur:.0f} %"
    return f"{valeur:.1f}"


def _afficher_periodes_disponibles(periodes: list[Periode]) -> None:
    """Affiche la liste des périodes disponibles en cas de sélection vide."""
    if not periodes:
        logger.info("Aucun historique disponible. Lancez d'abord 'velo collect'.")
        return

    logger.info("Périodes disponibles :")
    for p in periodes:
        logger.info(
            "  %d : du %s au %s (%d relevés)",
            p.numero,
            p.debut.strftime("%d/%m/%Y %H:%M"),
            p.fin.strftime("%d/%m/%Y %H:%M"),
            p.nb_releves,
        )


def query(
    metrics: list[str],
    date_str: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    periods: list[int] | None = None,
    days: list[str] | None = None,
    hours: str | None = None,
    station: str | None = None,
    group_by: str | None = None,
    top: int | None = None,
) -> None:
    """Exécute une requête d'analyse sur l'historique collecté."""
    try:
        for m in metrics:
            if m not in METRIQUES_VALIDES:
                raise ValueError(f"Métrique inconnue : '{m}'")
        if group_by is not None and group_by not in GROUPES_VALIDES:
            raise ValueError(f"Regroupement inconnu : '{group_by}'")
        if top is not None and top <= 0:
            raise ValueError("La valeur de --top doit être strictement positive.")

        config = charger_config()
        dossier_defaut = Path.home() / ".local" / "share" / "velo"
        dossier_base = Path(
            config.get("data", {}).get("folder", dossier_defaut)
        ).expanduser()
        network_dir = dossier_base / "vlille"

        intervalle = config.get("collect", {}).get("interval_seconds", 120)
        seuil_interruption = max(int(intervalle) * 3, 300)

        toutes_lignes = charger_historique(network_dir)
        periodes, ts_vers_periode = detecter_periodes(toutes_lignes, seuil_interruption)

        if not toutes_lignes:
            logger.error("Erreur : aucun historique trouvé dans %s.", network_dir)
            logger.info("Lancez d'abord 'velo collect'.")
            sys.exit(1)

        lignes_filtrees = filtrer_lignes(
            toutes_lignes,
            ts_vers_periode,
            date_str=date_str,
            date_from=date_from,
            date_to=date_to,
            periods=periods,
            days=days,
            hours=hours,
            station=station,
        )

        if not lignes_filtrees:
            logger.error("Erreur : aucune donnée pour la sélection demandée.")
            _afficher_periodes_disponibles(periodes)
            sys.exit(1)

        timestamps_selection = sorted({ligne.timestamp for ligne in lignes_filtrees})
        periodes_utilisees = sorted(
            {ts_vers_periode[ts] for ts in timestamps_selection}
        )

        liste_p = ", ".join(str(p) for p in periodes_utilisees)
        libelle_p = "périodes" if len(periodes_utilisees) > 1 else "période"
        logger.info(
            "Données : %s %s - %d relevés",
            libelle_p,
            liste_p,
            len(timestamps_selection),
        )

        if len(periodes_utilisees) > 1:
            logger.warning("Avertissement : la sélection comporte des interruptions.")

        noms_stations = charger_noms_stations(network_dir)

        # regroupement des lignes selon --by
        groupes: dict[object, list[LigneReleve]] = {}
        labels: dict[object, str] = {}

        for ligne in lignes_filtrees:
            if group_by == "station":
                cle: object = ligne.station_id
                nom = noms_stations.get(ligne.station_id, "")
                label = f"{ligne.station_id} {nom}".strip()
            elif group_by == "hour":
                cle = ligne.timestamp.hour
                label = f"{ligne.timestamp.hour:02d}h"
            elif group_by == "weekday":
                cle = ligne.timestamp.weekday()
                label = JOURS_SEMAINE[ligne.timestamp.weekday()]
            elif group_by == "day":
                cle = ligne.timestamp.date()
                label = ligne.timestamp.strftime("%Y-%m-%d")
            else:
                cle = "global"
                if station is not None:
                    nom = noms_stations.get(str(station), "")
                    label = f"{station} {nom}".strip()
                else:
                    label = "Réseau"

            if cle not in groupes:
                groupes[cle] = []
                labels[cle] = label
            groupes[cle].append(ligne)

        resultats = []
        for cle, lignes_groupe in groupes.items():
            valeurs = calculer_metriques(lignes_groupe, metrics)
            nb_releves_groupe = len({l.timestamp for l in lignes_groupe})
            resultats.append((cle, labels[cle], valeurs, nb_releves_groupe))

        # tri : décroissant sur la 1ère métrique pour --by station ou --top, sinon chronologique
        metrique_tri = metrics[0]
        if group_by == "station" or top is not None:
            resultats.sort(key=lambda item: item[2][metrique_tri], reverse=True)
        else:
            resultats.sort(key=lambda item: item[0])

        if top is not None:
            resultats = resultats[:top]

        titre_col = {
            "station": "Station",
            "hour": "Heure",
            "weekday": "Jour",
            "day": "Date",
            None: "Cible",
        }[group_by]

        entete = f"{titre_col:<30}"
        for m in metrics:
            entete += f" {m:>12}"
        entete += f" {'Relevés':>9}"
        logger.info("")
        logger.info("%s", entete)

        for _, label, valeurs, nb_rel in resultats:
            ligne_texte = f"{label:<30}"
            for m in metrics:
                ligne_texte += f" {_formater_valeur(m, valeurs[m]):>12}"
            ligne_texte += f" {nb_rel:>9}"
            logger.info("%s", ligne_texte)

    except (ValueError, TypeError) as erreur:
        logger.error("Erreur : %s", erreur)
        sys.exit(1)
