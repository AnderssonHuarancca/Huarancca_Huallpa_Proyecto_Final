"""Exporta instantáneas PDF/HTML con las tablas y gráficos ya calculados."""
from contenido import sections,read,ROOT
from pathlib import Path
from html import escape
import base64
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak,KeepTogether
from reportlab.lib.enums import TA_LEFT,TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage

REPORT=ROOT/'reportes'
REPORT.mkdir(exist_ok=True)
TITLE='Pobreza monetaria, servicios básicos y educación en Cusco'
SUB='Análisis socioeconómico 2024–2025 y pronóstico del empleo formal'
AUTH='Andersson Huarancca Huanca · Aridni Gabriela Huallpa Cutipa'
SOURCE='UNSAAC · Escuela Profesional de Economía · Análisis de Datos Económicos'
# Use bundled PDF built-in fonts so this script also works on Windows.
def fmt(x,col):
    if pd.isna(x): return '—'
    if isinstance(x,(float,int)) and not isinstance(x,bool):
        if col in ['Año','N','gl','Estratos unitarios','Hogares muestra','Ocupados muestra','Clasificados','Unión salud','Sin clasificar','Ingresos cero','Hogares Sumaria','Servicios válidos','Educación válida','Muestra modelo','Conglomerados','Personas expandidas','gl diseño aprox.','Estratos unitarios omitidos','Predicciones lineales fuera [0,1]']:return f'{x:,.0f}'
        if col.startswith('p') and col in ['p','p aprox.']: return '<0.0001' if x < .0001 else f'{x:.4f}'
        if col in ['Naïve','Holt-Winters','Tendencia + dummies','RMSE']: return f'{x:,.0f}'
        if 'Gini' in col or 'R2' in col or 'MSE' in col or 'Odds' in col or col in ['Coeficiente','Coeficiente log','EE']: return f'{x:.4f}'
        if col in ['Naïve','Holt-Winters','Tendencia + dummies','RMSE']: return f'{x:,.0f}'
        return f'{x:,.2f}'
    return str(x)
def formatted(name):
    table=read(name)
    return list(table.columns),[[fmt(x,col) for col,x in zip(table.columns,row)] for row in table.itertuples(index=False,name=None)]
def html_report():
    blocks=[f'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{TITLE}</title><style>body{{max-width:920px;margin:0 auto;padding:36px;font:16px/1.68 system-ui,sans-serif;color:#1e2d3d}}h1{{font:700 40px/1.13 Georgia,serif;margin-bottom:12px}}h2{{font-size:23px;border-bottom:2px solid #217d73;padding-bottom:9px;margin-top:48px}}.eyebrow{{font-size:13px;color:#217d73;font-weight:700;letter-spacing:.08em}}.meta{{color:#506070}}table{{border-collapse:collapse;width:100%;font-size:12px;margin:16px 0}}td,th{{padding:8px;text-align:right;border-bottom:1px solid #d6e1e5}}th:first-child,td:first-child{{text-align:left}}th{{background:#244b73;color:white;vertical-align:top}}tr:nth-child(even){{background:#f4f8f8}}img{{max-width:100%;height:auto;display:block;margin:20px auto}}.tablewrap{{overflow-x:auto}}small{{color:#506070}}nav{{background:#f3f7f8;padding:20px;border-left:4px solid #217d73}}a{{color:#215b72}}@media print{{body{{padding:10px}}h2{{break-after:avoid}}img,table{{break-inside:avoid}}}}</style><body><div class="eyebrow">UNSAAC · UNIDAD III · INFORME FINAL</div><h1>{TITLE}</h1><p class="meta">{SUB}</p><p><strong>{AUTH}</strong><br>{SOURCE}<br>Docente: Olga Vargas Zapata · Prácticas: Sany Leon Curasi · Diciembre 2026</p><p class="meta">Informe generado con los resultados del código Python. El archivo Quarto permite regenerarlo.</p><nav><strong>Contenido</strong><ol>']
    ss=sections()
    for i,(title,_) in enumerate(ss): blocks.append(f'<li><a href="#s{i}">{escape(title)}</a></li>')
    blocks.append('</ol></nav>')
    for i,(title,items) in enumerate(ss):
        blocks.append(f'<h2 id="s{i}">{escape(title)}</h2>')
        for typ,val in items:
            if typ=='p': blocks.append(f'<p>{escape(val)}</p>')
            elif typ=='t':
                headers,rows=formatted(val)
                blocks.append('<div class="tablewrap"><table><thead><tr>'+''.join(f'<th>{escape(x)}</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{escape(x)}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div><small>Fuente: INEI o MTPE, según el indicador. Elaboración propia.</small>')
            elif typ=='f':
                b=base64.b64encode((ROOT/'graficos'/val).read_bytes()).decode()
                blocks.append(f'<img alt="{escape(val)}" src="data:image/png;base64,{b}">')
    blocks.append('</body></html>')
    (REPORT/'Huarancca_Huallpa_final.html').write_text('\n'.join(blocks),encoding='utf-8')
def pdf_report():
    C=colors.HexColor
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='CoverH',fontName='Helvetica-Bold',fontSize=29,leading=34,textColor=C('#244B73'),spaceAfter=18))
    styles.add(ParagraphStyle(name='SubH',fontName='Helvetica',fontSize=16,leading=21,textColor=C('#217D73'),spaceAfter=20))
    styles.add(ParagraphStyle(name='SectionH',fontName='Helvetica-Bold',fontSize=17,leading=22,textColor=C('#244B73'),spaceAfter=12,keepWithNext=True))
    styles.add(ParagraphStyle(name='BodyH',fontName='Helvetica',fontSize=10.7,leading=15.6,textColor=C('#263544'),spaceAfter=8))
    styles.add(ParagraphStyle(name='SmallH',fontName='Helvetica',fontSize=8,leading=10,textColor=C('#536475'),spaceAfter=10))
    styles.add(ParagraphStyle(name='TH',fontName='Helvetica-Bold',fontSize=7.3,leading=9,textColor=colors.white,wordWrap='CJK'))
    styles.add(ParagraphStyle(name='TD',fontName='Helvetica',fontSize=7.8,leading=10,textColor=C('#263544'),wordWrap='CJK'))
    def safe(x): return escape(x).replace('≥','&gt;=').replace('≤','&lt;=').replace('−','-').replace('×','×').replace('β','beta').replace('α','alfa').replace('Σ','Suma ').replace('ε','error').replace('²','²').replace('—','—').replace('–','–').replace('→',' a ')
    def para(t,sty='BodyH'): return Paragraph(safe(t),styles[sty])
    story=[Spacer(1,64),para('UNIVERSIDAD NACIONAL DE SAN ANTONIO ABAD DEL CUSCO','SmallH'),Spacer(1,22),para('FACULTAD DE ECONOMÍA · UNIDAD III','SubH'),para(TITLE,'CoverH'),para(SUB,'SubH'),Spacer(1,32),para(AUTH),para('Curso: Análisis de Datos Económicos'),para('Docente: Olga Vargas Zapata'),para('Prácticas: Sany Leon Curasi'),para('Cusco, diciembre de 2026'),Spacer(1,50),para('Informe integrado · ENAHO / MTPE · Python / Quarto','SmallH'),PageBreak()]
    for j,(title,items) in enumerate(sections()):
        if j>0:story.append(Spacer(1,14))
        story.append(para(title,'SectionH'))
        for typ,val in items:
            if typ=='p':story.append(para(val))
            elif typ=='t':
                hdr,rows=formatted(val); n=len(hdr); widths=[510/n]*n
                if n>1 and hdr[0] in ['Variable','Modelo','Trimestre']:
                    widths=[min(125,510*.32)]+[(510-min(125,510*.32))/(n-1)]*(n-1)
                grid=[[para(x,'TH') for x in hdr]]+[[para(x,'TD') for x in row] for row in rows]
                table=Table(grid,colWidths=widths,repeatRows=1,hAlign='LEFT')
                table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),C('#244b73')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,C('#F0F6F6')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),.5,C('#217D73'))]))
                foot=para('Fuente: INEI o MTPE, según indicador. Elaboración propia.','SmallH')
                if len(rows)<=7: story.append(KeepTogether([table,foot]))
                else: story.extend([table,foot])
            elif typ=='f':
                path=ROOT/'graficos'/val
                with PILImage.open(path) as im: w,h=im.size
                scale=min(510/w,478/h)
                story.extend([Image(str(path),width=w*scale,height=h*scale),Spacer(1,8)])
    def frame(canvas,doc):
        w,h=A4
        canvas.setStrokeColor(C('#D6E1E5'));canvas.line(42,39,w-42,39)
        canvas.setFont('Helvetica',8);canvas.setFillColor(C('#526878'))
        canvas.drawString(42,26,'Análisis de Datos Económicos | UNSAAC')
        canvas.drawRightString(w-42,26,str(doc.page))
    doc=SimpleDocTemplate(str(REPORT/'Huarancca_Huallpa.pdf'),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=38,bottomMargin=50,title=TITLE,author=AUTH)
    doc.build(story,onFirstPage=frame,onLaterPages=frame)
if __name__=='__main__':
    html_report();pdf_report()
