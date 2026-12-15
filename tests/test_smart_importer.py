from core.smart_importer import extract_smart

def test_jump():
    records,warnings=extract_smart([["Informe"],["Fecha","CMJ (cm)","SJ (cm)"],["15/03/2026","35,5","30"]])
    assert not warnings
    assert [r["value"] for r in records]==[35.5,30]
    assert records[0]["row"]==3

def test_vbt():
    records,warnings=extract_smart([["Fecha","Ejercicio","Carga (kg)","Velocidad (m/s)"],["2026-03-15","Sentadilla","50","0,8"]])
    assert not warnings
    assert records[0]["load_kg"]==50
    assert records[0]["kind"]=="VBT"

def test_missing_date():
    records,warnings=extract_smart([["Fecha","CMJ (cm)"],["","35"]])
    assert not records and warnings
