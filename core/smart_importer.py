"""Conservative header-based extraction without external services."""
import re
import unicodedata
from datetime import datetime
from core.ai_importer import validate, number
from core import db

def norm(v):
    return re.sub(r"[^a-z0-9]+"," ",unicodedata.normalize("NFKD",str(v).lower()).encode("ascii","ignore").decode()).strip()

def parse_date(v):
    for fmt in ("%Y-%m-%d","%d/%m/%Y","%d-%m-%Y"):
        try: return datetime.strptime(str(v).strip(),fmt).date().isoformat()
        except ValueError: pass
    raise ValueError("Fecha no reconocida")

def extract_smart(rows):
    records=[]
    warnings=[]
    header=None
    for i,row in enumerate(rows,1):
        names=[norm(x) for x in row]
        if "fecha" in names:
            date_col=names.index("fecha")
            protocol_col=next((j for j,x in enumerate(names) if x in ("protocolo","ejercicio","prueba","tipo de salto")),None)
            load_col=next((j for j,x in enumerate(names) if x in ("carga kg","peso kg")),None)
            metrics=[]
            for j,x in enumerate(names):
                if x in ("cmj cm","sj cm","abk cm","dj cm"):
                    metrics.append((j,"Salto",x.split()[0].upper(),"cm"))
                elif x in ("altura cm","altura salto cm") and protocol_col is not None:
                    metrics.append((j,"Salto",None,"cm"))
                elif x in ("velocidad m s","velocidad media m s") and protocol_col is not None and load_col is not None:
                    metrics.append((j,"VBT",None,"m/s"))
            header=(date_col,protocol_col,load_col,metrics) if metrics else None
            continue
        if not header or not any(str(v).strip() for v in row): continue
        d,p,l,metrics=header
        for j,kind,protocol,unit in metrics:
            if j>=len(row) or not str(row[j]).strip(): continue
            try:
                load=number(row[l]) if l is not None and l<len(row) and str(row[l]).strip() else None
                if kind=="VBT" and load is None: raise ValueError("Falta carga")
                if kind=="Salto" and load is not None and load>0: kind="CMJ cargado" if (protocol or row[p]).strip().upper()=="CMJ" else None
                if kind not in db.KINDS: raise ValueError("Tipo no reconocido")
                r=dict(row=i,column=j+1,value=number(row[j]),date=parse_date(row[d]),kind=kind,protocol=protocol or str(row[p]),unit=unit,load_kg=load)
                records.append(validate(r,rows))
            except (ValueError,TypeError,IndexError) as e: warnings.append(f"Fila {i}: {e}")
    return records,warnings
