import pandas as pd
from core.report import create_pdf

def test_report():
    df=pd.DataFrame(dict(id=[1,2],kind=["Salto"]*2,protocol=["CMJ","SJ"],unit=["cm"]*2,load_kg=[None]*2,date=["2026-01-01"]*2,value=[40,32],contact_s=[None]*2))
    assert create_pdf("A & B","Club <Norte>",df).startswith(b"%PDF")
