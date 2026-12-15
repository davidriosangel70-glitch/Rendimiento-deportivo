import numpy as np
import pandas as pd

def daily_series(df):
    g=df.copy()
    g["value"]=pd.to_numeric(g.value,errors="coerce")
    g=g[np.isfinite(g.value)]
    keys=["kind","protocol","unit","load_kg"]
    out=g.groupby(keys+["date"],dropna=False).value.agg(["mean","count"]).reset_index()
    out=out.sort_values("date")
    groups=out.groupby(keys,dropna=False)
    out["previous"]=groups["mean"].shift()
    out["change_pct"]=100*(out["mean"]-out.previous)/out.previous.abs().replace(0,np.nan)
    out["rolling_3"]=groups["mean"].transform(lambda x:x.rolling(3,min_periods=3).mean())
    return out

def external_power(df):
    g=df[(df.kind=="VBT") & (df.unit=="m/s") & (df.load_kg>0) & (df.value>0)].copy()
    g["force_proxy_N"]=g.load_kg*9.80665
    g["power_proxy_W"]=g.force_proxy_N*g.value
    return g

def paired_asymmetry(left,right):
    if not np.isfinite([left,right]).all() or min(left,right)<0 or max(left,right)==0: return None
    return {"percent":100*abs(left-right)/max(left,right),"higher":"Izquierda" if left>right else "Derecha" if right>left else "Igual"}
