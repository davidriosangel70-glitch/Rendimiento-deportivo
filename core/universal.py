import io
import pandas as pd
import streamlit as st
import plotly.express as px

def render_universal():
    st.header("Importación universal")
    st.caption("Explora archivos sin plantilla fija. No se guardan mediciones automáticamente.")
    file=st.file_uploader("Sube una evaluación",type=["xlsx","csv","tsv","txt","json","pdf","png","jpg","jpeg"])
    if not file: return
    if file.size>20*1024*1024:
        st.error("Máximo 20 MB por archivo.");return
    raw=file.getvalue()
    ext=file.name.rsplit(".",1)[-1].lower()
    try:
        if ext in ("png","jpg","jpeg"):
            st.image(raw)
            st.info("Vista previa de imagen. La extracción OCR aún no está disponible.");return
        if ext=="pdf":
            from pypdf import PdfReader
            reader=PdfReader(io.BytesIO(raw))
            content="\n\n".join(p.extract_text() or "" for p in reader.pages[:100])
            st.text_area("Texto extraído (primeras 100 páginas)",content[:100000],height=350)
            st.info("Los PDF escaneados requieren OCR. El texto no se convierte automáticamente en mediciones.");return
        if ext=="xlsx":
            book=pd.ExcelFile(io.BytesIO(raw))
            sheet=st.selectbox("Hoja",book.sheet_names)
            header=st.number_input("Fila de encabezados (1 = primera fila)",min_value=1,value=1)
            df=pd.read_excel(book,sheet_name=sheet,header=int(header)-1,nrows=50000)
        elif ext=="json":
            df=pd.read_json(io.BytesIO(raw))
        else:
            encoding=st.selectbox("Codificación",["utf-8-sig","latin-1"])
            if ext=="txt":
                st.text_area("Texto original",raw.decode(encoding)[:100000],height=180)
            sep=st.selectbox("Separador",["Automático",";",",","Tabulador"])
            header=st.number_input("Fila de encabezados",min_value=1,value=1)
            df=pd.read_csv(io.BytesIO(raw),encoding=encoding,sep={"Automático":None,"Tabulador":"\t"}.get(sep,sep),engine="python",header=int(header)-1,nrows=50000)
        df.columns=[str(c) for c in df.columns]
        st.write(f"{len(df)} filas · {len(df.columns)} columnas (máximo 50 000 filas para tablas de texto y Excel)")
        st.dataframe(df,use_container_width=True)
        if df.empty or not len(df.columns):return
        col=st.selectbox("Variable para analizar",df.columns)
        vals=pd.to_numeric(df[col].astype(str).str.replace(",",".",regex=False),errors="coerce").replace([float("inf"),float("-inf")],float("nan"))
        valid=vals.dropna()
        if valid.empty:
            st.info("No se detectaron valores numéricos en esta columna.");return
        st.caption(f"{len(valid)} valores numéricos; {len(df)-len(valid)} omitidos. Verifica unidades y separadores decimales.")
        st.dataframe(valid.describe().rename("Estadística"))
        st.plotly_chart(px.histogram(x=valid,title=col),use_container_width=True)
        st.plotly_chart(px.line(x=valid.index,y=valid,title="Valores en orden de archivo"),use_container_width=True)
        st.download_button("Descargar tabla CSV",df.to_csv(index=False).encode("utf-8"),"tabla.csv","text/csv")
    except Exception:
        st.error("No se pudo interpretar el archivo. Revisa el formato, los encabezados o el separador.")
