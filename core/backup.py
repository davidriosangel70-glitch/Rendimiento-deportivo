import json
import math
from core import db

ATHLETE = ("id","name","club","sport","objective")
MEASUREMENT = ("id","athlete_id","date","kind","protocol","load_kg","value","unit","contact_s","flight_s","expected_velocity","notes","source","batch")

def export_backup():
    with db.connect() as c:
        c.execute("BEGIN")
        data = {"version":1,"athletes":[dict(r) for r in c.execute("SELECT * FROM athletes")],
                "measurements":[dict(r) for r in c.execute("SELECT * FROM measurements")]}
    return json.dumps(data,ensure_ascii=False,allow_nan=False).encode("utf-8")

def restore_backup(raw):
    if len(raw)>20_000_000: raise ValueError("Respaldo demasiado grande")
    data=json.loads(raw)
    if data.get("version")!=1: raise ValueError("Versión no compatible")
    athletes=data["athletes"]
    measurements=data["measurements"]
    if not isinstance(athletes,list) or not isinstance(measurements,list): raise ValueError("Formato inválido")
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT COUNT(*) FROM athletes").fetchone()[0] or c.execute("SELECT COUNT(*) FROM measurements").fetchone()[0]:
            raise ValueError("Solo se permite restaurar en una base vacía")
        for a in athletes:
            if set(a)!=set(ATHLETE) or not isinstance(a["name"],str) or not a["name"].strip(): raise ValueError("Perfil inválido")
            c.execute("INSERT INTO athletes("+",".join(ATHLETE)+") VALUES("+",".join("?" for _ in ATHLETE)+")",[a[k] for k in ATHLETE])
        for m in measurements:
            if set(m)!=set(MEASUREMENT) or m["kind"] not in db.KINDS or not isinstance(m["value"],(int,float)) or not math.isfinite(m["value"]): raise ValueError("Medición inválida")
            c.execute("INSERT INTO measurements("+",".join(MEASUREMENT)+") VALUES("+",".join("?" for _ in MEASUREMENT)+")",[m[k] for k in MEASUREMENT])
    return len(athletes),len(measurements)
