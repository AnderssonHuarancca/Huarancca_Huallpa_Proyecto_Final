"""Caso 1: análisis laboral ponderado y mapa de estimaciones provinciales exploratorias."""
from analisis import ROOT,RAW,CLEAN,OUT,FIG,KEY,load,num,cluster_cov,weighted,lorenz,savefig,BLUE,TEAL,ORANGE
import zipfile,json
import pandas as pd
import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Patch
from matplotlib.collections import PatchCollection
from matplotlib.colors import Normalize
PERSON_KEY=KEY+['CODPERSO']
SOURCE='Fuente: INEI, ENAHO 2025, módulos 300, 400 y 500. Elaboración propia.'
def read_module(zipname,suffix,cols):
    path=RAW/zipname
    if not path.exists(): raise FileNotFoundError(f'Colocar {zipname} en datos_raw.')
    with zipfile.ZipFile(path) as z:
        paths=[n for n in z.namelist() if n.lower().endswith(suffix)]
        assert len(paths)==1
        with z.open(paths[0]) as f: hdr=f.readline().decode('latin-1')
        sep=';' if hdr.count(';')>hdr.count(',') else ','
        with z.open(paths[0]) as f:
            return pd.read_csv(f,sep=sep,encoding='latin-1',dtype=str,usecols=cols).apply(lambda x:x.str.strip())
def wquantile(x,w,probs):
    o=np.argsort(x); x=np.asarray(x)[o]; w=np.asarray(w)[o]
    return np.interp(probs,(np.cumsum(w)-w/2)/w.sum(),x)
def design_columns(d):
    d=d.copy(); d['anio']=2025; d['dominio']=d.DOMINIO; d['estrato']=d.ESTRATO; d['psu']=d.CONGLOME
    return d
def map_provinces(table):
    src=RAW/'cusco_provincias.geojson'
    if not src.exists():return
    geo=json.loads(src.read_text(encoding='utf-8-sig'))
    rates={str(row['Ubigeo']).zfill(4):row for _,row in table.iterrows()}
    fig,(ax,side)=plt.subplots(1,2,figsize=(10,6.6),gridspec_kw={'width_ratios':[1.65,1]})
    cmap=plt.get_cmap('YlGnBu'); norm=Normalize(65,100)
    for feature in geo['features']:
        prop=feature['properties']; uid=str(prop['FIRST_IDPR']); geom=feature['geometry']
        polygons=[geom['coordinates']] if geom['type']=='Polygon' else geom['coordinates']
        row=rates.get(uid); rate=None if row is None or row['Publicable']=='No' else float(row['Informalidad (%)'])
        for poly in polygons:
            a=np.asarray(poly[0]); ax.add_patch(Polygon(a,closed=True,facecolor='#DBDFE2' if rate is None else cmap(norm(rate)),edgecolor='white',linewidth=.9))
        outer=np.asarray(max(polygons,key=lambda x:len(x[0]))[0]); center=outer.mean(axis=0)
        ax.text(center[0],center[1],uid[-2:],ha='center',va='center',fontsize=8,fontweight='bold',color='white' if rate is not None and rate>80 else '#182A35',bbox=dict(boxstyle='round,pad=.15',fc='#173B5B' if rate is not None and rate>80 else 'white',alpha=.9,ec='none'))
    from matplotlib.cm import ScalarMappable
    ax.autoscale(); ax.set_aspect('equal'); ax.set_axis_off()
    side.set_axis_off()
    side.text(.02,.97,'Provincia',fontsize=11,fontweight='bold',transform=side.transAxes)
    side.text(.98,.97,'%',fontsize=11,fontweight='bold',ha='right',transform=side.transAxes)
    for j,(_,r) in enumerate(table.iterrows()):
        y=.915-j*.065
        code=str(r.Ubigeo).zfill(4)[-2:]; rate=float(r['Informalidad (%)'])
        side.text(.02,y,code,fontsize=9,fontweight='bold',color='#244B73',transform=side.transAxes)
        side.text(.15,y,r.Provincia,fontsize=9,transform=side.transAxes)
        side.text(.98,y,f'{rate:.1f}' if r.Publicable=='Sí' else '—',fontsize=9,ha='right',transform=side.transAxes)
    cb=fig.colorbar(ScalarMappable(norm=norm,cmap=cmap),ax=ax,orientation='horizontal',fraction=.035,pad=.015); cb.set_label('% de ocupados (escala 65–100)')
    fig.suptitle('Empleo informal por provincia, Cusco 2025\nEstimaciones exploratorias ponderadas',fontsize=13,fontweight='bold')
    savefig('mapa_informalidad.png','Fuente: ENAHO 2025; límites INEI 2007 (GeoJSON juaneladio/peru-geojson). Elaboración propia.')
def calculate_labor():
    cols=PERSON_KEY+['UBIGEO','DOMINIO','ESTRATO','OCU500','FAC500A','P207','P208A','P204','P206','P507','P510','P510A1','P506R4','P301A','I524A1','I530A']
    d=read_module('1031-Modulo05.zip','500.csv',cols)
    assert not d.duplicated(PERSON_KEY).any()
    for c in ['OCU500','FAC500A','P207','P208A','P204','P206','P507','P510','P510A1','P506R4','P301A','I524A1','I530A']:d[c]=num(d[c])
    # Restrict to occupied aged over 14, with positive weights and resident/household member.
    d=d[(d.OCU500==1)&(d.P208A>14)&(d.FAC500A>0)&((d.P204==1)|((d.P204==2)&(d.P206==1)))].copy()
    health_cols=['P419'+str(i) for i in range(1,9)]+['P419A'+str(i) for i in range(1,9)]
    health=read_module('1031-Modulo04.zip','400.csv',PERSON_KEY+health_cols)
    assert not health.duplicated(PERSON_KEY).any()
    d=d.merge(health,on=PERSON_KEY,how='left',validate='one_to_one',indicator='salud_merge')
    # Official methodology uses economic unit registration and job-linked health coverage.
    # Operational approximation: unregistered own-account firms, unregistered wage employers,
    # unpaid family workers, or wage employees without employer-funded insurance.
    employer_health=np.zeros(len(d),dtype=bool)
    for i in range(1,9):employer_health|=(d['P419'+str(i)].eq('1')&d['P419A'+str(i)].eq('1')).to_numpy()
    own=d.P507.isin([1,2]); wage=d.P507.isin([3,4,6]); unpaid=d.P507.eq(5)
    registered=d.P510A1.isin([1,2]); unregistered=d.P510A1.eq(3)
    d['informal']=np.nan
    d.loc[unpaid,'informal']=1
    d.loc[own&registered,'informal']=0
    d.loc[own&unregistered,'informal']=1
    d.loc[wage&unregistered,'informal']=1
    d.loc[wage&~unregistered&d.salud_merge.eq('both'),'informal']=np.where(employer_health[wage&~unregistered&d.salud_merge.eq('both')],0,1)
    # Main monetary remuneration, annualized: gross salary for dependent workers,
    # net self-employment earnings for independents, zero for unpaid workers.
    d['ingreso']=np.nan
    d.loc[wage,'ingreso']=d.loc[wage,'I524A1']/12
    d.loc[own,'ingreso']=d.loc[own,'I530A']/12
    d.loc[unpaid,'ingreso']=0
    d.loc[(d.ingreso<0)|(d.ingreso>=999999/12),'ingreso']=np.nan
    d['Sexo']=d.P207.map({1:'Hombre',2:'Mujer'})
    d['Formalidad']=d.informal.map({0:'Formal',1:'Informal'})
    d['Educacion']=d.P301A.map({**dict.fromkeys([1,2],'Sin nivel/inicial'),**dict.fromkeys([3,4],'Primaria'),**dict.fromkeys([5,6],'Secundaria'),**dict.fromkeys([7,8,9,10,11],'Superior')})
    cusco=design_columns(d[d.UBIGEO.str.startswith('08')])
    nreg=[]
    for amb,x in [('Perú',d),('Cusco',cusco)]:
        a=x.dropna(subset=['informal'])
        nreg.append([amb,len(x),len(a),int(x.salud_merge.eq('both').sum()),len(x)-len(a),100*weighted(a.informal,a.FAC500A)])
    tables={'informalidad':pd.DataFrame(nreg,columns=['Ámbito','Ocupados muestra','Clasificados','Unión salud','Sin clasificar','Informalidad (%)'])}
    income=cusco[(cusco.ingreso>0)&cusco.Sexo.notna()&cusco.Formalidad.notna()].copy()
    groups=[]
    for label,key in [('Sexo','Sexo'),('Formalidad','Formalidad')]:
        for g,x in income.groupby(key):groups.append([label,g,len(x),weighted(x.ingreso,x.FAC500A),wquantile(x.ingreso,x.FAC500A,[.5])[0]])
    for (sx,fo),x in income.groupby(['Sexo','Formalidad']):groups.append(['Sexo y formalidad',sx+' / '+fo,len(x),weighted(x.ingreso,x.FAC500A),wquantile(x.ingreso,x.FAC500A,[.5])[0]])
    tables['ingresos']=pd.DataFrame(groups,columns=['Agrupación','Grupo','N','Media (S/)','Mediana (S/)'])
    gini_sample=cusco[cusco.ingreso.notna()&(cusco.ingreso>=0)]
    p,l,g=lorenz(gini_sample.ingreso,gini_sample.FAC500A)
    tables['gini_laboral']=pd.DataFrame([{'N':len(gini_sample),'Gini ingreso principal':g,'Ingresos cero':int(gini_sample.ingreso.eq(0).sum())}])
    plt.figure(figsize=(6.6,4.8));plt.plot([0,1],[0,1],ls='--',color='gray',label='Igualdad');plt.plot(p,l,color=TEAL,lw=2.6,label=f'Gini = {g:.3f}')
    plt.xlabel('Proporción acumulada de ocupados');plt.ylabel('Proporción acumulada de ingreso');plt.title('Curva de Lorenz del ingreso laboral principal');plt.legend();savefig('lorenz_laboral.png',SOURCE)
    # Weighted boxplot: quartiles and 1.5 IQR whiskers, written using bxp.
    fig,ax=plt.subplots(figsize=(9,4.8));boxes=[];pos=[];colors=[]
    for i,ed in enumerate(['Sin nivel/inicial','Primaria','Secundaria','Superior']):
        for j,sx in enumerate(['Hombre','Mujer']):
            a=income[(income.Educacion==ed)&(income.Sexo==sx)]
            if len(a)<5:continue
            q1,med,q3=wquantile(a.ingreso,a.FAC500A,[.25,.5,.75])
            low=a.ingreso[a.ingreso>=q1-1.5*(q3-q1)].min();high=a.ingreso[a.ingreso<=q3+1.5*(q3-q1)].max()
            boxes.append(dict(med=med,q1=q1,q3=q3,whislo=low,whishi=high,fliers=[]))
            pos.append(i+(-.18 if j==0 else .18));colors.append(BLUE if j==0 else TEAL)
    bp=ax.bxp(boxes,positions=pos,widths=.31,patch_artist=True,showfliers=False)
    for patch,c in zip(bp['boxes'],colors):patch.set_facecolor(c);patch.set_alpha(.75)
    ax.set(xticks=range(4),xticklabels=['Sin nivel/inicial','Primaria','Secundaria','Superior'],ylabel='Ingreso mensual principal (S/)',title='Distribución de ingresos positivos por sexo y educación')
    ax.legend(handles=[Patch(color=BLUE,label='Hombres'),Patch(color=TEAL,label='Mujeres')]);savefig('cajas_laborales.png',SOURCE)
    # Difference in weighted means: Hombres minus Mujeres with linearization variance.
    y=income.ingreso; w=income.FAC500A
    means={sx:weighted(x.ingreso,x.FAC500A) for sx,x in income.groupby('Sexo')}
    diff=means['Hombre']-means['Mujer'];gap=100*diff/means['Hombre']
    u=np.where(income.Sexo.eq('Hombre'),w*(y-means['Hombre'])/w[income.Sexo.eq('Hombre')].sum(),-w*(y-means['Mujer'])/w[income.Sexo.eq('Mujer')].sum())
    cv,df,single=cluster_cov(u[:,None],income,np.eye(1));se=np.sqrt(cv[0,0]);crit=stats.t.ppf(.975,df)
    tables['brecha_salarial']=pd.DataFrame([{'Media hombres (S/)':means['Hombre'],'Media mujeres (S/)':means['Mujer'],'Diferencia (S/)':diff,'Brecha (%)':gap,'EE (S/)':se,'IC inferior':diff-crit*se,'IC superior':diff+crit*se,'p':2*stats.t.sf(abs(diff/se),df),'gl':df,'Estratos unitarios':single}])
    # Estimate completed years of education from education module. The survey codes
    # grade/year codes are counts, while zero denotes a skip; anchor completed primary=6, secondary=11.
    ed=load('Enaho01A-2025-300.csv',PERSON_KEY+['P301B','P301C'])
    assert not ed.duplicated(PERSON_KEY).any()
    income=income.merge(ed,on=PERSON_KEY,how='left',validate='one_to_one')
    yr=num(income.P301B);grade=num(income.P301C); lvl=income.P301A
    yr=yr.where(yr.between(1,8));grade=grade.where(grade.between(1,6))
    step=grade.where(grade.notna(),yr)
    years=np.select([lvl.isin([1,2]),lvl.eq(3),lvl.eq(4),lvl.eq(5),lvl.eq(6),lvl.isin([7,8,9,10]),lvl.eq(11)],[0,step.clip(0,5),6,6+yr.clip(0,4),11,11+yr.clip(0,7),16+yr.clip(0,6)],default=np.nan)
    income['años_educacion']=years
    model=income.dropna(subset=['años_educacion']).copy();model['Mujer']=model.P207.eq(2).astype(int)
    model['Constante']=1; names=['Constante','Mujer','informal','años_educacion']
    X=model[names].to_numpy(float); y=np.log(model.ingreso.to_numpy(float)); w=model.FAC500A.to_numpy(float);w=w/w.mean()
    bread=np.linalg.inv(X.T@(w[:,None]*X));b=bread@(X.T@(w*y));yh=X@b
    cv,df,single=cluster_cov(X*(w*(y-yh))[:,None],model,bread);se=np.sqrt(np.diag(cv));pv=2*stats.t.sf(abs(b/se),df)
    r2=1-np.sum(w*(y-yh)**2)/np.sum(w*(y-weighted(y,w))**2)
    tables['regresion_salarios']=pd.DataFrame({'Variable':names,'Coeficiente log':b,'EE':se,'Efecto porcentual':np.r_[np.nan,100*np.expm1(b[1:])],'p':pv})
    tables['ajuste_salarios']=pd.DataFrame([{'N':len(model),'R2 ponderado':r2,'gl':df,'Estratos unitarios':single}])
    # Provincial exploration: suppress n<30, fewer than 3 PSUs, or relative SE>30% where available.
    namesp={'0801':'Cusco','0802':'Acomayo','0803':'Anta','0804':'Calca','0805':'Canas','0806':'Canchis','0807':'Chumbivilcas','0808':'Espinar','0809':'La Convención','0810':'Paruro','0811':'Paucartambo','0812':'Quispicanchi','0813':'Urubamba'}
    rows=[]
    cusco['provincia']=cusco.UBIGEO.str[:4]
    # Use all regional PSUs with zero contributions outside the provincial domain.
    base=cusco.dropna(subset=['informal']).copy()
    for uid,name in namesp.items():
        z=base[base.provincia==uid];n=len(z);psu=z.psu.nunique()
        rate=weighted(z.informal,z.FAC500A) if n else np.nan
        if n:
            score=np.where(base.provincia.eq(uid),base.FAC500A*(base.informal-rate)/z.FAC500A.sum(),0)
            cv,df,single=cluster_cov(score[:,None],base,np.eye(1)); se=np.sqrt(cv[0,0])
            cvrel=100*se/rate if rate>0 else np.nan
        else:se=cvrel=np.nan
        publish=n>=30 and psu>=3 and pd.notna(cvrel) and cvrel<=30 and 0<rate<1
        rows.append([uid,name,n,psu,100*rate,100*se,cvrel,'Sí' if publish else 'No'])
    tables['provincias']=pd.DataFrame(rows,columns=['Ubigeo','Provincia','N','Conglomerados','Informalidad (%)','EE (pp)','CV (%)','Publicable'])
    map_provinces(tables['provincias'])
    for k,v in tables.items():v.to_csv(OUT/(k+'.csv'),index=False,encoding='utf-8-sig')
    # Local cleaned analytical file (excluded from Git).
    model[['Sexo','Formalidad','FAC500A','ingreso','años_educacion','dominio','estrato','psu']].to_csv(CLEAN/'laboral_cusco.csv',index=False)
    return tables
if __name__=='__main__':
    for k,v in calculate_labor().items(): print('\n'+k+'\n'+v.round(4).to_string(index=False))
