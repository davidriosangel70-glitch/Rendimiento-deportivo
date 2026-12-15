import pandas as pd
import pytest
from core.sport_metrics import descriptive,jump_metrics,estimate_1rm

def test_jumps():
    df=pd.DataFrame(dict(kind=["Salto"]*3,unit=["cm"]*3,protocol=["CMJ","SJ","DJ"],value=[40,32,30],date=["2026-01-01"]*3,load_kg=[0]*3,contact_s=[None,None,.2]))
    r=jump_metrics(df)
    assert r.iloc[0].Valor==pytest.approx(1.25)
    assert r.iloc[1].Valor==pytest.approx(1.5)
    assert len(descriptive(df))==3

def test_vbt():
    df=pd.DataFrame(dict(kind=["VBT"]*3,unit=["m/s"]*3,protocol=["Sentadilla"]*3,date=["2026-01-01"]*3,load_kg=[20,40,60],value=[1,.8,.6]))
    assert estimate_1rm(df,.2)["estimate_kg"]==pytest.approx(100)
    assert estimate_1rm(df,0) is None
