import logging
from pathlib import Path

from velo.commandes.status import status


class FakeReponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


def test_status_simple(monkeypatch, tmp_path, caplog):
    donnees_status = {
        "data": {
            "stations": [
                {
                    "station_id": "1",
                    "num_bikes_available": 5,
                    "num_docks_available": 5,
                    "is_installed": 1,
                    "is_renting": 1,
                    "is_returning": 1,
                },
                {
                    "station_id": "2",
                    "num_bikes_available": 0,
                    "num_docks_available": 0,
                    "is_installed": 0,
                    "is_renting": 0,
                    "is_returning": 0,
                },
            ]
        }
    }
    donnees_info = {
        "data": {
            "stations": [
                {"station_id": "1", "name": "République"},
                {"station_id": "2", "name": "Gare"},
            ]
        }
    }

    def fake_get(url, timeout=10):
        if "station_status" in url:
            return FakeReponse(donnees_status)
        return FakeReponse(donnees_info)

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("velo.commandes.status.requests.get", fake_get)

    with caplog.at_level(logging.INFO):
        status()

    assert "Stations en service 1 / 2" in caplog.text
    assert "hors service 1" in caplog.text
    assert "taux de remplissage 50 %" in caplog.text


def test_status_vide(monkeypatch, tmp_path, caplog):
    vide = {"data": {"stations": []}}

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("velo.commandes.status.requests.get", lambda url, timeout=10: FakeReponse(vide))

    with caplog.at_level(logging.INFO):
        status()

    assert "Stations en service 0 / 0" in caplog.text
    assert "taux de remplissage 0 %" in caplog.text
