from io import BytesIO
from xml.sax.saxutils import escape
from core.sport_metrics import descriptive, jump_metrics
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER
from core.analysis import summary,interpretation

def create_pdf(name,club,df):
    output=BytesIO();doc=SimpleDocTemplate(output,pagesize=(595,842),leftMargin=42,rightMargin=42)
    styles=getSampleStyleSheet();story=[Paragraph('Informe de rendimiento deportivo',styles['Title']),Spacer(1,12),Paragraph(f'Deportista: {escape(str(name))} | Club: {escape(str(club))}',styles['Normal']),Spacer(1,16)]
    s=summary(df)
    if not s.empty:
        rows=[['Prueba / protocolo','Último','Unidad','Cambio %']]
        for _,r in s.iterrows():
            change='—' if r['Cambio %']!=r['Cambio %'] else f"{r['Cambio %']:+.1f}%"
            rows.append([str(r['Protocolo'])[:30],f"{r['Último']:.2f}",r['Unidad'],change])
        t=Table(rows,colWidths=[235,75,65,80],repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#14283e')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#eef3f7')]),('BOTTOMPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),9)]))
        story.extend([t,Spacer(1,18)])
    if not df.empty:
        stats=descriptive(df)
        if not stats.empty:
            story.append(Paragraph('Estadística por condiciones',styles['Heading2']))
            rows=[['Protocolo / unidad','Carga kg','n','Media','DE','CV %']]
            def fmt(v):
                import pandas as pd
                return '—' if pd.isna(v) else f'{v:.2f}'
            for _,r in stats.iterrows():
                rows.append([Paragraph(escape(str(r['Protocolo'])+' / '+str(r['Unidad'])),styles['BodyText']),fmt(r['Carga kg']),str(r['n']),fmt(r['Media']),fmt(r['DE']),fmt(r['CV_pct'])])
            t=Table(rows,colWidths=[190,65,35,70,65,65],repeatRows=1)
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#14283e')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#eef3f7')])]))
            story.extend([t,Spacer(1,12)])
        jumps=jump_metrics(df)
        if not jumps.empty:
            story.append(Paragraph('Indicadores de salto',styles['Heading2']))
            rows=[['Fecha','Indicador','Valor','Unidad']]
            for _,r in jumps.iterrows():
                rows.append([str(r['Fecha']),r['Indicador'],f"{r['Valor']:.3f}",r['Unidad']])
            story.extend([Table(rows,colWidths=[95,235,75,75],repeatRows=1),Spacer(1,12)])
    story.append(Paragraph('Interpretación descriptiva',styles['Heading2']))
    story.append(Paragraph(escape(interpretation(df)),styles['BodyText']))
    story.extend([Spacer(1,16),Paragraph('Nota: Las estimaciones y tendencias no sustituyen el juicio profesional ni equivalen a diagnósticos de fatiga o rendimiento.',styles['Italic'])])
    doc.build(story);return output.getvalue()
