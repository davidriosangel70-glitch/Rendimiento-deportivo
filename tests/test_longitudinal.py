import pandas as pd
import pytest
from core.longitudinal import daily_series,external_power,paired_asymmetry

def test_daily():
    df=pd.DataFrame(dict(kind=["Salto"]*3,protocol=["CMJ"]*3,unit=["cm"]*3,load_kg=[None]*3,date=["2026-01-01","2026-01-01","2026-01-02"],value=[30,40,42]))
    r=daily_series(df)
    assert list(r["mean"])==[35,42]
    assert r.iloc[1].change_pct==pytest.approx(20)

def test_power():
    df=pd.DataFrame(dict(kind=["VBT"],unit=["m/s"],load_kg=[50],value=[1]))
    assert external_power(df).iloc[0].power_proxy_W==pytest.approx(490.3325)

def test_asymmetry():
    assert paired_asymmetry(80,100)["percent"]==20
    assert paired_asymmetry(0,0) is None
