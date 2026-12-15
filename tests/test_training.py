import pytest
from core import db
from core.training import record_session,weekly_load

def test_training(tmp_path,monkeypatch):
    monkeypatch.setattr(db,"DB",tmp_path/"training.sqlite3")
    db.init()
    aid=db.add_athlete("Prueba","Club")
    record_session(aid,"2026-12-14",60,5,8,2)
    record_session(aid,"2026-12-15",30,4)
    assert weekly_load(db.measurements(aid)).iloc[0]["Carga registrada UA"]==420
    with pytest.raises(ValueError): record_session(aid,"2026-12-15",30,11)
    assert len(db.measurements(aid))==8
