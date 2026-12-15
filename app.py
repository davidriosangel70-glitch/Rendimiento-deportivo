import datetime
import pandas as pd
import plotly.express as px
import streamlit as st
from core import db
from core.universal import render_universal
from core.analysis import regression,summary,interpretation
from core.importer import extract,save_rows
from core.report import create_pdf
from core.google_sheets import listar_archivos, listar_pestanas, leer_pestana, leer_celdas
from core.ai_page import render_ai
from core.backup import export_backup, restore_backup
from core.access import require_access
from core.reliability import reliability
from core.training import record_session, weekly_load
from core.longitudinal import daily_series, external_power, paired_asymmetry
from core.sport_metrics import descriptive, jump_metrics, estimate_1rm

st.set_page_config(page_title='SportLab V2',page_icon='🏋️',layout='wide')
require_access()
db.init()
st.markdown('''<style>.block-container{padding-top:1.5rem}div[data-testid="stMetric"]{background:#14283e;color:white;border-radius:12px;padding:14px}div[data-testid="stMetric"] label{color:#cbd5e1}</style>''',unsafe_allow_html=True)
st.title('🏋️ SportLab V2')
st.caption('Evaluación, monitorización y análisis longitudinal | Versión 2.0')
page = st.sidebar.radio(
    'Navegación',
    [
        'Panel del deportista',
        'Importar Excel',
        'Importación universal',
        'Google Sheets',
        'Registrar evaluación',
        'Editar evaluaciones',
        'Comparar deportistas',
        'Gestionar deportistas',
        'Copias de seguridad',
        'Análisis avanzado',
        'Entrenamiento y recuperación',
        'Fiabilidad estadística'
    ]
)
a=db.athletes()

if page == 'Google Sheets':
    import io

    st.header("📊 Importar evaluaciones desde Google Sheets")
    st.write(
        "Selecciona un archivo y un deportista "
        "para importar sus mediciones."
    )

    if st.button("🔄 Sincronizar Google Sheets"):
        listar_archivos.clear()
        listar_pestanas.clear()
        leer_pestana.clear()
        leer_celdas.clear()
        st.session_state.pop('ai_preview', None)
        st.session_state.pop("google_import", None)
        st.rerun()

    try:
        archivos = listar_archivos()

        if not archivos:
            st.warning("No se encontraron archivos en Google Drive.")

        else:
            st.success(f"Se encontraron {len(archivos)} archivos.")

            opciones = {
                f"{x['name']} ({x['id']})": x["id"]
                for x in archivos
            }

            nombre = st.selectbox(
                "Archivo de Google Sheets",
                list(opciones.keys())
            )
            archivo_id = opciones[nombre]

            pestanas = listar_pestanas(archivo_id)

            if not pestanas:
                st.warning("El archivo no contiene pestañas.")

            else:
                pestana = st.selectbox(
                    "Pestaña para visualizar",
                    pestanas
                )

                datos = leer_pestana(archivo_id, pestana)

                st.subheader("Resultados registrados")
                st.dataframe(datos, use_container_width=True)
                st.caption(f"Filas visibles: {len(datos)}")

                st.divider()
                st.subheader("📥 Importar mediciones")

                if a.empty:
                    st.warning(
                        "Primero registra un deportista "
                        "en 'Gestionar deportistas'."
                    )

                else:
                    atletas = {
                        int(r["id"]): f'{r["name"]} · {r["club"]}'
                        for _, r in a.iterrows()
                    }

                    aid = st.selectbox(
                        "Selecciona el deportista",
                        list(atletas.keys()),
                        format_func=lambda x: atletas[x],
                        key="google_athlete"
                    )

                    render_ai(archivo_id, pestana, aid)

                    st.info(
                        "Se revisarán todas las pestañas "
                        "del archivo seleccionado. Solo se "
                        "importarán los formatos reconocidos."
                    )

                    if st.button("🔍 Revisar mediciones"):
                        with st.spinner("Analizando evaluaciones..."):
                            buffer = io.BytesIO()

                            with pd.ExcelWriter(
                                buffer,
                                engine="openpyxl"
                            ) as writer:
                                for hoja in pestanas:
                                    tabla = leer_pestana(
                                        archivo_id, hoja
                                    )
                                    tabla.to_excel(
                                        writer,
                                        sheet_name=hoja,
                                        index=False
                                    )

                            filas, avisos = extract(
                                buffer.getvalue(), aid
                            )

                            st.session_state["google_import"] = {
                                "archivo": archivo_id,
                                "deportista": aid,
                                "filas": filas,
                                "avisos": avisos
                            }

                    pendiente = st.session_state.get(
                        "google_import"
                    )

                    if pendiente and (
                        pendiente["archivo"] == archivo_id
                        and pendiente["deportista"] == aid
                    ):
                        filas = pendiente["filas"]

                        st.write(
                            f"Mediciones detectadas: **{len(filas)}**"
                        )

                        for aviso in pendiente["avisos"]:
                            st.warning(aviso)

                        if filas:
                            vista = pd.DataFrame(filas)

                            st.dataframe(
                                vista[
                                    [
                                        "date",
                                        "kind",
                                        "protocol",
                                        "load_kg",
                                        "value",
                                        "unit"
                                    ]
                                ],
                                use_container_width=True
                            )

                            confirmar = st.checkbox(
                                "He revisado las mediciones "
                                "y confirmo su importación."
                            )

                            if st.button(
                                "📥 Importar evaluaciones",
                                disabled=not confirmar
                            ):
                                guardadas, errores = save_rows(filas)

                                st.success(
                                    f"{guardadas} mediciones "
                                    "nuevas importadas."
                                )

                                if errores:
                                    st.error(
                                        "Algunas mediciones fallaron: "
                                        + "; ".join(errores[:5])
                                    )

                                st.session_state.pop(
                                    "google_import", None
                                )

                        else:
                            st.warning(
                                "No se detectaron mediciones "
                                "compatibles con los formatos "
                                "actuales del importador."
                            )

    except KeyError:
        st.warning('Google Drive todavía no está configurado. Añade gcp_service_account y google_drive.folder_id en Settings → Secrets de Streamlit.')
        st.info('Mientras tanto puedes utilizar Importar Excel o Registrar evaluación.')
    except Exception:
        st.error('No se pudo conectar con Google Sheets. Revisa las credenciales, las API habilitadas y los permisos de la carpeta.')

def choose_athlete(key='athlete'):
    if a.empty:st.info('Primero crea un deportista en Gestionar deportistas.');st.stop()
    labels={int(r.id):f'{r["name"]} · {r["club"]}' for _,r in a.iterrows()}
    selected=st.selectbox('Deportista',list(labels),format_func=lambda x:labels[x],key=key)
    return selected,a[a.id==selected].iloc[0]

if page=='Importación universal':
    render_universal()

elif page=='Copias de seguridad':
    st.header('Copias de seguridad')
    st.warning('El respaldo contiene datos personales. Guárdalo en un lugar privado. Streamlit Cloud puede perder archivos locales.')
    st.download_button('Descargar respaldo completo', export_backup(), file_name='rendimiento-respaldo.json', mime='application/json')
    uploaded=st.file_uploader('Restaurar respaldo en una base vacía',type=['json'])
    confirmed=st.checkbox('Confirmo que este respaldo pertenece a mi organización.')
    if st.button('Restaurar respaldo',disabled=not (uploaded and confirmed)):
        try:
            n,m=restore_backup(uploaded.getvalue())
            st.success(f'Restaurados {n} deportistas y {m} mediciones.')
        except Exception:
            st.error('No se restauró el respaldo. Comprueba que sea válido y que la base esté vacía.')

elif page=='Gestionar deportistas':
    st.subheader('Crear perfil')
    with st.form('new_athlete'):
        name=st.text_input('Nombre *');club=st.text_input('Club',value='Independiente');sport=st.text_input('Deporte / disciplina');objective=st.text_area('Objetivo principal')
        if st.form_submit_button('Guardar deportista'):
            try:db.add_athlete(name,club,sport,objective);st.success('Perfil guardado');st.rerun()
            except Exception as e:st.error(str(e))
    st.dataframe(a,hide_index=True,use_container_width=True)

elif page=='Importar Excel':
    st.subheader('Importación de formatos existentes')
    st.info('Selecciona el deportista correspondiente a cada archivo. Para varios atletas, importa cada archivo individualmente; no se infiere la identidad por la portada.')
    aid,person=choose_athlete()
    uploaded=st.file_uploader('Archivo Excel del deportista',type=['xlsx'])
    if uploaded:
        try:
            rows,warnings=extract(uploaded.getvalue(),aid)
            st.write(f'Mediciones detectadas: **{len(rows)}**')
            if rows:st.dataframe(pd.DataFrame(rows)[['date','kind','protocol','load_kg','value','unit']].head(30),hide_index=True)
            for warning in warnings:st.warning(warning)
            st.caption('Se omiten filas sin fecha o medición válida. Reimportar el mismo archivo omite las mediciones ya importadas; los archivos modificados deben revisarse antes de confirmar.')
            if st.button('Confirmar importación',disabled=not rows):
                saved,errors=save_rows(rows);st.success(f'{saved} mediciones importadas.')
                if errors:st.error('Algunas filas no se importaron: '+'; '.join(errors[:5]))
        except Exception as e:st.error(f'No fue posible leer el archivo: {e}')

elif page=='Registrar evaluación':
    aid,person=choose_athlete()
    with st.form('manual'):
        c1,c2,c3=st.columns(3)
        with c1:d=st.date_input('Fecha',datetime.date.today());kind=st.selectbox('Tipo',db.KINDS)
        with c2:protocol=st.text_input('Protocolo / ejercicio',placeholder='CMJ, SJ, Sentadilla, Press banca...');value=st.number_input('Resultado',min_value=0.0,step=0.01)
        with c3:unit=st.selectbox('Unidad',['cm','m/s','kg','N','s','%','puntos']);load=st.number_input('Carga externa (kg)',min_value=0.0,step=1.0)
        flight=st.number_input('Tiempo de vuelo (s), si aplica',min_value=0.0,step=0.01);contact=st.number_input('Tiempo de contacto (s), si aplica',min_value=0.0,step=0.01)
        expected=st.number_input('Velocidad esperada (m/s), si aplica',min_value=0.0,step=0.01)
        notes=st.text_area('Observaciones / intervención')
        if st.form_submit_button('Guardar evaluación'):
            if not protocol.strip():st.error('Escribe el protocolo o ejercicio.')
            else:
                try:
                    db.add_measurement(dict(athlete_id=aid,date=d.isoformat(),kind=kind,protocol=protocol.strip(),load_kg=load if kind in ['VBT','CMJ cargado','Monitoreo VBT'] else None,value=value,unit=unit,flight_s=flight or None,contact_s=contact or None,expected_velocity=expected or None,notes=notes,source='manual'))
                    st.success('Evaluación guardada')
                except Exception as e:st.error(str(e))

elif page=='Editar evaluaciones':
    aid,person=choose_athlete();df=db.measurements(aid)
    if df.empty:st.info('No hay mediciones todavía.')
    else:
        st.dataframe(df[['id','date','kind','protocol','load_kg','value','unit','notes','source']],hide_index=True,use_container_width=True)
        mid=st.selectbox('Registro a modificar (ID)',df.id.tolist(),format_func=lambda x:f'#{x} · {df.loc[df.id==x,"protocol"].iloc[0]} · {df.loc[df.id==x,"date"].iloc[0]}')
        r=df[df.id==mid].iloc[0]
        with st.form('edit'):
            date=st.date_input('Fecha',pd.to_datetime(r.date).date());protocol=st.text_input('Protocolo',value=r.protocol)
            value=st.number_input('Valor',value=float(r.value));unit=st.text_input('Unidad',value=r.unit)
            load=st.number_input('Carga (kg); 0 equivale a sin carga',value=float(r.load_kg) if pd.notna(r.load_kg) else 0.0)
            notes=st.text_area('Notas',value=r.notes or '')
            if st.form_submit_button('Guardar cambios'):
                db.update_measurement(mid,dict(date=date.isoformat(),protocol=protocol,value=value,unit=unit,load_kg=load if load else None,notes=notes));st.success('Registro actualizado');st.rerun()
        confirm=st.checkbox('Confirmo que deseo eliminar este registro')
        if st.button('Eliminar registro',disabled=not confirm):db.delete_measurement(mid);st.rerun()

elif page=='Panel del deportista':
    aid,person=choose_athlete();df=db.measurements(aid)
    st.caption(f'{person["sport"] or "Disciplina sin especificar"} | {person["club"]}')
    if df.empty:st.info('Importa o registra evaluaciones para comenzar.');st.stop()
    s=summary(df);c1,c2,c3=st.columns(3)
    c1.metric('Evaluaciones registradas',len(df));c2.metric('Protocolos',df.protocol.nunique());c3.metric('Última evaluación',df.date.max())
    st.subheader('Indicadores clave');st.dataframe(s,hide_index=True,use_container_width=True)
    kind=st.selectbox('Familia de pruebas',sorted(df.kind.unique()));subset=df[df.kind==kind]
    protocol=st.selectbox('Protocolo',sorted(subset.protocol.unique()));sub=subset[subset.protocol==protocol].copy()
    if kind in ['VBT','CMJ cargado'] and sub.load_kg.notna().any():
        fig=px.scatter(sub,x='load_kg',y='value',color='date',hover_data=['notes'],title=f'{protocol}: relación carga-resultado',labels={'load_kg':'Carga (kg)','value':f'Resultado ({sub.unit.iloc[0]})'})
        st.plotly_chart(fig,use_container_width=True)
        latest=sub[sub.date==sub.date.max()];fit=regression(latest.load_kg,latest.value)
        if fit:
            st.write(f"**Regresión última sesión:** n={fit['n']}, pendiente={fit['slope']:.4f}, R²={fit['r2']:.3f}")
            if kind=='VBT' and fit['slope']<0:
                st.caption(f"Intersección teórica con velocidad cero: {fit['x_intercept']:.1f} kg. No equivale necesariamente a una 1RM validada; requiere protocolo y velocidad mínima individual.")
            if kind=='CMJ cargado':st.caption('La extrapolación carga-altura es descriptiva; no representa directamente una capacidad máxima de fuerza.')
    else:
        fig=px.line(sub,x='date',y='value',markers=True,title=f'Evolución de {protocol}',labels={'date':'Fecha','value':f'Resultado ({sub.unit.iloc[0]})'})
        st.plotly_chart(fig,use_container_width=True)
    if kind=='Salto' and sub.contact_s.notna().any():
        valid=sub[(sub.contact_s>0)&sub.flight_s.notna()].copy()
        if not valid.empty:
            valid['RSI vuelo/contacto']=valid.flight_s/valid.contact_s
            st.caption('RSI vuelo/contacto: cociente temporal del formato original; no confundir con RSI clásico (altura/tiempo de contacto).')
            st.dataframe(valid[['date','protocol','RSI vuelo/contacto']],hide_index=True)
    if kind=='Monitoreo VBT':
        valid=sub[(sub.expected_velocity>0)&sub.value.notna()].copy()
        if not valid.empty:
            valid['Diferencia %']=100*(valid.value-valid.expected_velocity)/valid.expected_velocity
            st.dataframe(valid[['date','load_kg','value','expected_velocity','Diferencia %']],hide_index=True)
    st.subheader('Interpretación');st.write(interpretation(df))
    st.download_button('📄 Descargar informe PDF',data=create_pdf(person['name'],person['club'],df),file_name=f'informe_deportista_{aid}.pdf',mime='application/pdf')

elif page=='Fiabilidad estadística':
    st.header('Fiabilidad test-retest')
    st.caption('Introduce pares de la misma prueba, unidad y condiciones. Cada fila corresponde a un deportista distinto.')
    pairs=st.data_editor(pd.DataFrame({'Deportista':['','',''],'Test':[None]*3,'Retest':[None]*3}),num_rows='dynamic',hide_index=True,column_config={'Test':st.column_config.NumberColumn(),'Retest':st.column_config.NumberColumn()})
    if st.button('Calcular fiabilidad'):
        try:
            pairs=pairs.dropna(subset=['Test','Retest'])
            names=pairs.Deportista.astype(str).str.strip().str.casefold()
            if names.eq('').any() or names.duplicated().any(): raise ValueError('Identifica cada deportista una sola vez.')
            r=reliability(pairs.Test,pairs.Retest)
            st.dataframe(pd.DataFrame([r]),hide_index=True)
            pairs['Media']=(pairs.Test+pairs.Retest)/2
            pairs['Diferencia']=pairs.Retest-pairs.Test
            fig=px.scatter(pairs,x='Media',y='Diferencia',title='Bland-Altman')
            for v in [r['bias'],r['loa_low'],r['loa_high']]: fig.add_hline(y=v,line_dash='dash')
            st.plotly_chart(fig,use_container_width=True)
            st.caption('ICC(A,1): acuerdo absoluto, modelo de dos vías, medición individual. El test t pareado y su IC suponen diferencias aproximadamente normales. MDC95 supone error estable e independiente. Tres pares son un mínimo computacional, no una muestra suficiente para conclusiones robustas.')
        except (ValueError,TypeError) as e: st.error(str(e))

elif page=='Entrenamiento y recuperación':
    aid,person=choose_athlete()
    st.header('Entrenamiento y recuperación')
    with st.form('training_session'):
        day=st.date_input('Fecha')
        duration=st.number_input('Duración (min)',min_value=1,max_value=1440,value=60)
        rpe=st.slider('Esfuerzo percibido (0-10)',0,10,5)
        track=st.checkbox('Registrar también recuperación')
        sleep=st.number_input('Sueño (horas)',min_value=0.0,max_value=24.0,value=8.0)
        fatigue=st.slider('Fatiga percibida (0-10)',0,10,0)
        if st.form_submit_button('Guardar sesión'):
            try:
                record_session(aid,day,duration,rpe,sleep if track else None,fatigue if track else None)
                st.success('Sesión registrada.')
            except ValueError as e: st.error(str(e))
    df=db.measurements(aid)
    weekly=weekly_load(df)
    if not weekly.empty:
        st.plotly_chart(px.bar(weekly,x='Semana',y='Carga registrada UA'),use_container_width=True)
        st.dataframe(weekly,hide_index=True)
    st.caption('Carga interna sRPE = minutos × esfuerzo percibido. Las semanas reflejan solo sesiones registradas, no ausencia de entrenamiento ni riesgo de lesión.')
    recovery=df[df.kind=='Recuperación']
    for protocol,g in recovery.groupby('protocol'):
        st.plotly_chart(px.line(g.sort_values('date'),x='date',y='value',markers=True,title=protocol),use_container_width=True)

elif page=='Análisis avanzado':
    aid,person=choose_athlete()
    df=db.measurements(aid)
    st.header('Análisis avanzado')
    if df.empty:
        st.info('Registra evaluaciones primero.')
    else:
        st.subheader('Estadística descriptiva por carga y unidad')
        st.dataframe(descriptive(df),hide_index=True)
        st.caption('El CV describe dispersión de las mediciones disponibles, no necesariamente fiabilidad test-retest.')
        st.subheader('Evolución longitudinal')
        series=daily_series(df)
        if not series.empty:
            series['Serie']=series.protocol.astype(str)+' | '+series.unit.astype(str)+' | '+series.kind.astype(str)+' | '+series.load_kg.fillna('Sin carga registrada').astype(str)
            selected=st.selectbox('Serie longitudinal',series.Serie.unique())
            trend=series[series.Serie==selected]
            st.plotly_chart(px.line(trend,x='date',y=['mean','rolling_3'],markers=True),use_container_width=True)
            st.dataframe(trend[['date','mean','count','change_pct','rolling_3']],hide_index=True)
            st.download_button('Exportar evolución CSV',trend.to_csv(index=False).encode('utf-8-sig'),'evolucion.csv','text/csv')
        st.subheader('Potencia externa aproximada VBT')
        power=external_power(df)
        if not power.empty:
            st.dataframe(power[['date','protocol','load_kg','value','force_proxy_N','power_proxy_W']],hide_index=True)
        st.caption('Aproximación m·g·v de la carga externa: no incluye aceleración ni masa corporal y no equivale a potencia muscular medida.')
        st.subheader('Asimetría bilateral')
        left=st.number_input('Izquierda (misma unidad)',min_value=0.0,key='asym_left')
        right=st.number_input('Derecha (misma unidad)',min_value=0.0,key='asym_right')
        asym=paired_asymmetry(left,right)
        if asym: st.metric('Asimetría',f"{asym['percent']:.1f}%",asym['higher'],delta_color='off')
        st.caption('Comparar la misma prueba y condiciones. No constituye diagnóstico de lesión.')
        st.subheader('Indicadores de salto')
        jm=jump_metrics(df)
        if jm.empty: st.info('No hay combinaciones válidas para EUR, ABK o RSI.')
        else: st.dataframe(jm,hide_index=True)
        st.caption('EUR usa medias CMJ/SJ del mismo día; RSI DJ = altura en metros / contacto en segundos. Verifica condiciones comparables.')
        st.subheader('Estimación carga-velocidad')
        vbt=df[(df.kind=='VBT') & (df.unit=='m/s')]
        if not vbt.empty:
            exercise=st.selectbox('Ejercicio',sorted(vbt.protocol.unique()))
            vbt=vbt[vbt.protocol==exercise]
            day=st.selectbox('Sesión',sorted(vbt.date.unique(),reverse=True))
            target=st.number_input('Velocidad mínima individual validada (m/s)',min_value=0.0,value=0.0,step=0.01)
            fit=estimate_1rm(vbt[vbt.date==day],target)
            if fit:
                st.metric('1RM estimada (kg)',f"{fit['estimate_kg']:.1f}")
                st.write(f"R²: {fit['r2']:.3f} · cargas distintas: {fit['n']}")
                if fit['extrapolated']: st.warning('Estimación fuera del rango de cargas medido.')
            else: st.info('Introduce una velocidad mínima validada y al menos tres cargas distintas con pendiente negativa.')
            st.caption('Estimación descriptiva; no usar como prescripción de carga máxima sin validación individual.')

elif page=='Comparar deportistas':
    df=db.measurements()
    if df.empty:st.info('Registra datos para comparar.');st.stop()
    clubs=st.multiselect('Clubes',sorted(df.club.unique()),default=sorted(df.club.unique()))
    df=df[df.club.isin(clubs)]
    if df.empty:st.stop()
    kind=st.selectbox('Tipo de prueba',sorted(df.kind.unique()));df=df[df.kind==kind]
    protocol=st.selectbox('Protocolo',sorted(df.protocol.unique()));df=df[df.protocol==protocol]
    if df.load_kg.notna().any():
        loads=sorted(df.load_kg.dropna().unique());load=st.selectbox('Carga comparable (kg)',loads);df=df[df.load_kg==load]
    latest=df.sort_values(['date','id']).groupby('athlete_id').tail(1)
    if latest.empty:st.info('Sin mediciones comparables.');st.stop()
    fig=px.bar(latest,x='name',y='value',color='club',barmode='group',title=f'Última medición de {protocol}',labels={'name':'Deportista','value':f'Resultado ({latest.unit.iloc[0]})'})
    st.plotly_chart(fig,use_container_width=True)
    st.dataframe(latest[['name','club','date','protocol','load_kg','value','unit']],hide_index=True,use_container_width=True)
    st.caption('La comparación requiere estandarizar cargas, instrumentos, técnica, fechas y condiciones; diferencias no implican superioridad global.')
