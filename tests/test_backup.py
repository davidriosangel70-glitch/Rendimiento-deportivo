import json
import pytest
from core import db
from core.backup import export_backup, restore_backup

def test_roundtrip(tmp_path,monkeypatch):
    monkeypatch.setattr(db,"DB",tmp_path/"original.sqlite3")
    db.init()
    aid=db.add_athlete("Prueba","Club")
    db.add_measurement(dict(athlete_id=aid,date="2026-01-01",kind="Salto",protocol="CMJ",value=35,unit="cm"))
    raw=export_backup()
    with pytest.raises(ValueError): restore_backup(raw)
    monkeypatch.setattr(db,"DB",tmp_path/"restored.sqlite3")
    db.init()
    assert restore_backup(raw)==(1,1)
    assert db.measurements().iloc[0].value==35

def test_rollback(tmp_path,monkeypatch):
    monkeypatch.setattr(db,"DB",tmp_path/"empty.sqlite3")
    db.init()
    raw=json.dumps({"version":1,"athletes":[dict(id=1,name="Prueba",club="Club",sport="",objective="")],"measurements":[{}]}).encode()
    with pytest.raises(ValueError): restore_backup(raw)
    assert db.athletes().empty
