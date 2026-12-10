import logging

from velo.commandes.stations import normaliser_search, station_list, station_search

STATIONS = [
    {"station_id": "1", "name": "République"},
    {"station_id": "2", "name": "Gare Lille Flandres"},
]


def test_normaliser_search():
    assert normaliser_search("  République  ") == "republique"
    assert normaliser_search("GARE") == "gare"


def test_station_list(monkeypatch, caplog):
    monkeypatch.setattr("velo.commandes.stations._charger_stations", lambda: STATIONS)

    with caplog.at_level(logging.INFO):
        station_list()

    assert "1  République" in caplog.text
    assert "2  Gare Lille Flandres" in caplog.text


def test_station_search(monkeypatch, caplog):
    monkeypatch.setattr("velo.commandes.stations._charger_stations", lambda: STATIONS)

    with caplog.at_level(logging.INFO):
        station_search("republique")

    assert "République" in caplog.text
    assert "Gare Lille Flandres" not in caplog.text
