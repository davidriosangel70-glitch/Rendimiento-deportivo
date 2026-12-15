import numpy as np
import pandas as pd
from core.analysis import regression

def descriptive(df):
    rows=[]
    for keys,g in df.groupby(["kind","protocol","unit","load_kg"],dropna=False):
        v=pd.to_numeric(g.value,errors="coerce")
        v=v[np.isfinite(v)]
        if v.empty: continue
        mean=v.mean()
        sd=v.std(ddof=1) if len(v)>1 else np.nan
        rows.append(dict(zip(["Tipo","Protocolo","Unidad","Carga kg"],keys),n=len(v),Media=mean,DE=sd,CV_pct=100*sd/abs(mean) if mean else np.nan,Min=v.min(),Max=v.max()))
    return pd.DataFrame(rows)

def jump_metrics(df):
    g=df[(df.kind=="Salto") & (df.unit=="cm") & df.load_kg.fillna(0).eq(0)].copy()
    g=g[g.value.gt(0)]
    out=[]
    for day,s in g.groupby("date"):
        p=s.assign(protocol=s.protocol.str.strip().str.upper()).groupby("protocol").value.mean()
        if "CMJ" in p and "SJ" in p:
            out.append({"Fecha":day,"Indicador":"EUR CMJ/SJ","Valor":p["CMJ"]/p["SJ"],"Unidad":"razón"})
        if "CMJ" in p and "ABK" in p:
            out.append({"Fecha":day,"Indicador":"Incremento ABK vs CMJ","Valor":100*(p["ABK"]/p["CMJ"]-1),"Unidad":"%"})
        dj=s[s.protocol.str.strip().str.upper().isin(["DJ","DROP JUMP"]) & s.contact_s.gt(0)]
        for _,r in dj.iterrows():
            out.append({"Fecha":day,"Indicador":"RSI DJ","Valor":r.value/100/r.contact_s,"Unidad":"m/s"})
    return pd.DataFrame(out)

def estimate_1rm(df, target_velocity):
    if not np.isfinite(target_velocity) or target_velocity<=0: return None
    if df.empty or not df.kind.eq("VBT").all() or not df.unit.eq("m/s").all() or df.protocol.nunique()!=1 or df.date.nunique()!=1: return None
    g=df.dropna(subset=["load_kg","value"])
    g=g[(g.load_kg>=0)&(g.value>0)]
    g=g.groupby("load_kg",as_index=False).value.mean()
    fit=regression(g.load_kg,g.value)
    if not fit or fit["slope"]>=0 or not np.isfinite(fit["r2"]): return None
    estimate=(target_velocity-fit["intercept"])/fit["slope"]
    if estimate<=0: return None
    return {**fit,"estimate_kg":estimate,"extrapolated":bool(estimate<g.load_kg.min() or estimate>g.load_kg.max())}
