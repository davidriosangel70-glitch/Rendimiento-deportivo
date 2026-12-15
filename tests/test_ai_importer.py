import pytest
from core import db
from core.ai_importer import validate, save_ai

def record():
    return dict(row=2,column=2,value=35.5,date="2026-01-01",kind="Salto",protocol="CMJ",unit="cm")

def test_valid():
    assert validate(record(), [["Fecha","CMJ"],["2026-01-01","35,5"]])["value"] == 35.5

@pytest.mark.parametrize("changes", [{"value":99},{"row":3},{"column":0},{"date":"invalid"},{"kind":"unknown"},{"value":float("inf")}])
def test_invalid(changes):
    with pytest.raises(ValueError):
        validate({**record(),**changes}, [["Fecha","CMJ"],["2026-01-01","35,5"]])

def test_duplicate(tmp_path, monkeypatch):
    monkeypatch.setattr(db,"DB",tmp_path/"data.sqlite3")
    db.init()
    athlete=db.add_athlete("Prueba","Club")
    r=validate(record(), [["Fecha","CMJ"],["2026-01-01","35,5"]])
    assert save_ai([r],athlete,"file","sheet")== (1,0)
    assert save_ai([r],athlete,"file","sheet")== (0,1)
