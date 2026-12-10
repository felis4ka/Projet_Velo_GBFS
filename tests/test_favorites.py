from datetime import datetime

import pytest

from velo.commandes.favorites import (
    add_favorites,
    etat_station,
    load_favorites,
    remove_favorite,
)
from velo.commandes.models import Station, StationStatus


def test_load_favorites_fichier_absent(tmp_path):
    fichier = tmp_path / "favorites.json"
    assert load_favorites(fichier) == []


def test_load_favorites_fichier_corrompu(tmp_path):
    fichier = tmp_path / "favorites.json"
    fichier.write_text("pas du json", encoding="utf-8")

    with pytest.raises(ValueError):
        load_favorites(fichier)


def test_add_et_remove_favorite(tmp_path):
    fichier = tmp_path / "favorites.json"
    stations = [Station("1", "République", 20)]

    assert add_favorites(fichier, "1", stations) == ["1"]
    assert remove_favorite(fichier, "1") == []


def test_add_favorite_doublon(tmp_path):
    fichier = tmp_path / "favorites.json"
    stations = [Station("1", "République", 20)]
    add_favorites(fichier, "1", stations)

    with pytest.raises(ValueError):
        add_favorites(fichier, "1", stations)


def test_add_favorite_limite_10(tmp_path):
    fichier = tmp_path / "favorites.json"
    stations = [Station(str(i), f"Station {i}", 20) for i in range(1, 12)]

    for i in range(1, 11):
        add_favorites(fichier, str(i), stations)

    with pytest.raises(ValueError):
        add_favorites(fichier, "11", stations)


def test_etat_station():
    maintenant = datetime(2026, 1, 1, 12, 0)

    assert etat_station(None) == "indisponible"
    assert etat_station(StationStatus("1", 0, 10, False, True, True, maintenant)) == "hors service"
    assert etat_station(StationStatus("1", 0, 10, True, True, True, maintenant)) == "vide"
    assert etat_station(StationStatus("1", 10, 0, True, True, True, maintenant)) == "pleine"
    assert etat_station(StationStatus("1", 5, 5, True, True, True, maintenant)) == ""
