import math
from datetime import date
import pandas as pd
from core import db

def record_session(athlete_id,day,duration,rpe,sleep=None,fatigue=None):
    day=date.fromisoformat(str(day)).isoformat()
    if not math.isfinite(duration) or not 0<duration<=1440 or not math.isfinite(rpe) or not 0<=rpe<=10:
        raise ValueError("Duración o RPE fuera de rango")
    rows=[("Entrenamiento","Duración","min",duration),("Entrenamiento","RPE","0-10",rpe),("Entrenamiento","sRPE","UA",duration*rpe)]
    for protocol,value,limit,unit in [("Sueño",sleep,24,"h"),("Fatiga percibida",fatigue,10,"0-10")]:
        if value is not None:
            if not math.isfinite(value) or not 0<=value<=limit: raise ValueError("Recuperación fuera de rango")
            rows.append(("Recuperación",protocol,unit,value))
    import uuid
    batch=uuid.uuid4().hex
    with db.connect() as c:
        c.executemany("INSERT INTO measurements(athlete_id,date,kind,protocol,unit,value,source,batch) VALUES(?,?,?,?,?,?,?,?)",[(int(athlete_id),day,k,p,u,v,"training",batch) for k,p,u,v in rows])
    return batch

def weekly_load(df):
    g=df[(df.kind=="Entrenamiento") & (df.protocol=="sRPE") & (df.unit=="UA")].copy()
    g["date"]=pd.to_datetime(g.date,errors="coerce")
    g=g.dropna(subset=["date"])
    if g.empty: return pd.DataFrame(columns=["Semana","Carga registrada UA","Sesiones"])
    g["Semana"]=g.date.dt.to_period("W-SUN").dt.start_time
    return g.groupby("Semana").value.agg(["sum","count"]).reset_index().rename(columns={"sum":"Carga registrada UA","count":"Sesiones"})
