"""Procesa ENAHO del ZIP entregado, genera tablas y gráficos. Rutas relativas."""
from pathlib import Path
import zipfile, os
import numpy as np
import pandas as pd
from scipy import stats, optimize
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN, OUT, FIG = [ROOT/x for x in ('datos_raw','datos_clean','resultados','graficos')]
for p in [RAW,CLEAN,OUT,FIG]: p.mkdir(exist_ok=True)
ARCHIVE = RAW/'Huarancca_Huallpa_PROYECTO.zip'
KEY = ['AÑO','CONGLOME','VIVIENDA','HOGAR']
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2,'figure.dpi':150,'font.family':'DejaVu Sans','axes.titleweight':'bold'})
BLUE, TEAL, ORANGE = '#244B73','#217D73','#D79041'

def num(x):
    return pd.to_numeric(x.astype(str).str.strip().str.replace(',','.',regex=False),errors='coerce')

def load(name, cols):
    # Read from the previously uploaded original ZIP or already extracted raw data.
    if ARCHIVE.exists():
        with zipfile.ZipFile(ARCHIVE) as z:
            paths=[n for n in z.namelist() if n.rsplit('/',1)[-1].lower()==name.lower()]
            if len(paths)!=1: raise ValueError(f'Archivo ambiguo o ausente: {name}')
            with z.open(paths[0]) as f:
                line=f.readline().decode('latin-1')
            sep=';' if line.count(';')>line.count(',') else ','
            with z.open(paths[0]) as f:
                d=pd.read_csv(f,sep=sep,encoding='latin-1',dtype=str,usecols=cols)
    else:
        paths=[p for p in RAW.rglob('*.csv') if p.name.lower()==name.lower()]
        if len(paths)!=1: raise FileNotFoundError(f'Colocar el ZIP original en datos_raw: {name}')
        with paths[0].open(encoding='latin-1') as f: line=f.readline()
        d=pd.read_csv(paths[0],sep=';' if line.count(';')>line.count(',') else ',',encoding='latin-1',dtype=str,usecols=cols)
    return d.apply(lambda x:x.str.strip())

def savefig(name, source='Fuente: INEI, ENAHO 2024–2025. Elaboración propia.'):
    plt.gcf().text(.015,.012,source,fontsize=8,color='#506070')
    plt.tight_layout(rect=(0,.04,1,1))
    plt.savefig(FIG/name,bbox_inches='tight',dpi=170)
    plt.close()

def weighted(x,w): return np.average(x,weights=w)
def lorenz(x,w):
    o=np.argsort(x); x=np.asarray(x)[o]; w=np.asarray(w)[o]
    p=np.r_[0,np.cumsum(w)/sum(w)]; l=np.r_[0,np.cumsum(w*x)/sum(w*x)]
    return p,l,1-np.sum(np.diff(p)*(l[1:]+l[:-1]))

def cluster_cov(scores, design, bread):
    # Linearization with group-centering by year, geographical domain and stratum.
    # Year-specific PSU approximates repeated samples; panel dependence not separately estimated.
    cols=['anio','dominio','estrato','psu']
    s=pd.DataFrame(scores,columns=range(scores.shape[1]))
    d=pd.concat([design[cols].reset_index(drop=True),s],axis=1)
    agg=d.groupby(cols)[list(s.columns)].sum()
    meat=np.zeros((s.shape[1],s.shape[1])); df=0
    single=0
    for _,g in agg.groupby(level=[0,1,2]):
        a=g.to_numpy(); m=len(a)
        if m<2:
            single+=1; continue
        a=a-a.mean(axis=0); meat+=m/(m-1)*(a.T@a); df+=m-1
    return bread@meat@bread.T,df,single

def calculate():
    allrows=[]; poverty=[]; serv=[]; educ=[]; tests=[]; quality=[]; welfare=[]; curves={}
    for year in (2024,2025):
        s=load(f'Sumaria-{year}.csv',KEY+['UBIGEO','ESTRATO','DOMINIO','FACTOR07','MIEPERHO','POBREZA','GASHOG2D','LINEA','LD'])
        for k in ['FACTOR07','MIEPERHO','POBREZA','GASHOG2D','LINEA','LD']: s[k]=num(s[k])
        s=s[(s.FACTOR07>0)&(s.MIEPERHO>0)&s.POBREZA.isin([1,2,3])&(s.GASHOG2D>=0)&(s.LINEA>0)].copy()
        s['pobre']=s.POBREZA.isin([1,2]).astype(int)
        s['w_persona']=s.FACTOR07*s.MIEPERHO
        s['gasto_pc']=s.GASHOG2D/(12*s.MIEPERHO)
        s['brecha']=(1-s.gasto_pc/s.LINEA).clip(lower=0)
        for region,d in [('Perú',s),('Cusco',s[s.UBIGEO.str.startswith('08')])]:
            w=d.w_persona
            poverty.append([year,region,len(d),w.sum(),100*weighted(d.pobre,w),100*weighted(d.brecha,w),100*weighted(d.brecha**2,w)])
        s=s[s.UBIGEO.str.startswith('08')].copy()
        assert not s.duplicated(KEY).any()
        v=load(f'Enaho01-{year}-100.csv',KEY+['UBIGEO','P110','P111A','P1121'])
        v=v[v.UBIGEO.str.startswith('08')].drop(columns='UBIGEO')
        assert not v.duplicated(KEY).any()
        s=s.merge(v,on=KEY,how='left',validate='one_to_one')
        m=load(f'Enaho01-{year}-200.csv',KEY+['UBIGEO','CODPERSO','P203'])
        m=m[(m.UBIGEO.str.startswith('08'))&(m.P203=='1')].drop(columns=['UBIGEO','P203'])
        e=load(f'Enaho01A-{year}-300.csv',KEY+['CODPERSO','P301A'])
        assert not e.duplicated(KEY+['CODPERSO']).any()
        m=m.merge(e,on=KEY+['CODPERSO'],how='left',validate='one_to_one')
        assert not m.duplicated(KEY).any()
        s=s.merge(m[KEY+['P301A']],on=KEY,how='left',validate='one_to_one')
        for target,col,yes,valid in [('agua','P110',['1','2'],list('12345678')),('desague','P111A',['1','2'],list('12345679')),('electricidad','P1121',['1'],['0','1'])]:
            s[target]=np.where(s[col].isin(valid),s[col].isin(yes).astype(float),np.nan)
        valid=s[['agua','desague','electricidad']].notna().all(axis=1)
        s['tres_servicios']=np.where(valid,(s[['agua','desague','electricidad']].sum(axis=1)==3).astype(float),np.nan)
        s['educacion']=s.P301A.map({**dict.fromkeys(['1','2'],'Sin nivel/inicial'),**dict.fromkeys(['3','4'],'Primaria'),**dict.fromkeys(['5','6'],'Secundaria'),**dict.fromkeys(['7','8','9','10','11'],'Superior')})
        s['anio']=year; s['dominio']=s.DOMINIO; s['estrato']=s.ESTRATO; s['psu']=s.CONGLOME
        p,l,gini=lorenz(s.gasto_pc,s.w_persona); curves[year]=(p,l)
        # LINEA captures the local poverty threshold, so the ratio permits a real welfare comparison relative to the basket.
        welfare.append([year,weighted(s.gasto_pc,s.w_persona),weighted(s.gasto_pc/s.LINEA,s.w_persona),gini])
        for variable,label in [('agua','Agua por red'),('desague','Desagüe por red'),('electricidad','Electricidad')]:
            d=s.dropna(subset=[variable]); serv.append([year,label,len(d),100*weighted(d[variable],d.FACTOR07)])
        for name,d in s.dropna(subset=['educacion']).groupby('educacion'):
            educ.append([year,name,len(d),100*weighted(d.pobre,d.FACTOR07)])
        d=s[valid].copy(); rates={g:weighted(sub.pobre,sub.FACTOR07) for g,sub in d.groupby('tres_servicios')}
        diff=rates[0]-rates[1]
        scores=np.where(d.tres_servicios.eq(0),d.FACTOR07*(d.pobre-rates[0])/d.loc[d.tres_servicios.eq(0),'FACTOR07'].sum(),-d.FACTOR07*(d.pobre-rates[1])/d.loc[d.tres_servicios.eq(1),'FACTOR07'].sum())
        cov,df,single=cluster_cov(scores[:,None],d,np.eye(1)); se=np.sqrt(cov[0,0]); crit=stats.t.ppf(.975,df)
        tests.append([year,100*rates[1],100*rates[0],100*diff,100*se,100*(diff-crit*se),100*(diff+crit*se),2*stats.t.sf(abs(diff/se),df),df,single])
        quality.append([year,len(s),int(valid.sum()),int(s.educacion.notna().sum()),int((valid&s.educacion.notna()).sum()),s.psu.nunique()])
        allrows.append(s)
    tables={}
    tables['pobreza']=pd.DataFrame(poverty,columns=['Año','Ámbito','Hogares muestra','Personas expandidas','Pobreza (%)','Brecha (%)','Severidad (%)'])
    tables['servicios']=pd.DataFrame(serv,columns=['Año','Servicio','Hogares muestra','Cobertura (%)'])
    tables['educacion']=pd.DataFrame(educ,columns=['Año','Educación del jefe','Hogares muestra','Pobreza hogares (%)'])
    tables['hipotesis']=pd.DataFrame(tests,columns=['Año','Con servicios (%)','Sin todos (%)','Diferencia (pp)','EE (pp)','IC inferior (pp)','IC superior (pp)','p','gl','Estratos unitarios'])
    tables['bienestar']=pd.DataFrame(welfare,columns=['Año','Gasto mensual pc (S/)','Gasto / línea','Gini gasto'])
    # Approximate deflation using city CPI December-to-December; not a regional annual mean.
    real=tables['bienestar'][['Año','Gasto mensual pc (S/)']].copy()
    real['IPC dic. (2024=100)']=[100,101.20]
    real['Gasto comparable (S/ 2024, aprox.)']=real['Gasto mensual pc (S/)']/(real['IPC dic. (2024=100)']/100)
    real['Variación nominal (%)']=100*real['Gasto mensual pc (S/)'].pct_change()
    real['Variación real aprox. (%)']=100*real['Gasto comparable (S/ 2024, aprox.)'].pct_change()
    tables['deflactacion']=real
    tables['calidad']=pd.DataFrame(quality,columns=['Año','Hogares Sumaria','Servicios válidos','Educación válida','Muestra modelo','Conglomerados'])
    d=pd.concat(allrows,ignore_index=True).dropna(subset=['tres_servicios','educacion']).copy()
    for k in ['Primaria','Secundaria','Superior']: d[k]=(d.educacion==k).astype(int)
    d['año_2025']=(d.anio==2025).astype(int)
    d['Constante']=1
    variables=['Constante','tres_servicios','Primaria','Secundaria','Superior','MIEPERHO','año_2025']
    X=d[variables].to_numpy(float); y=d.pobre.to_numpy(float); w=d.FACTOR07.to_numpy(float); w=w/w.mean()
    bread=np.linalg.inv(X.T@(w[:,None]*X)); b=bread@(X.T@(w*y)); yh=X@b
    r2=1-np.sum(w*(y-yh)**2)/np.sum(w*(y-weighted(y,w))**2)
    cv,df,single=cluster_cov(X*(w*(y-yh))[:,None],d,bread); se=np.sqrt(np.diag(cv)); p=2*stats.t.sf(abs(b/se),df)
    tables['regresion_lineal']=pd.DataFrame({'Variable':variables,'Coeficiente (pp)':100*b,'EE (pp)':100*se,'p':p,'IC inferior (pp)':100*(b-stats.t.ppf(.975,df)*se),'IC superior (pp)':100*(b+stats.t.ppf(.975,df)*se)})
    # Weighted logistic regression, exponentiated coefficients give odds ratios.
    from scipy.special import expit
    def fun(beta): return np.sum(w*(np.logaddexp(0,X@beta)-y*(X@beta)))
    def grad(beta): return X.T@(w*(expit(X@beta)-y))
    res=optimize.minimize(fun,np.zeros(X.shape[1]),jac=grad,method='BFGS',options={'gtol':1e-6})
    prob=expit(X@res.x)
    assert np.linalg.norm(grad(res.x))<.01
    bc=np.linalg.inv(X.T@((w*prob*(1-prob))[:,None]*X))
    lc,ldf,ls=cluster_cov(X*(w*(y-prob))[:,None],d,bc)
    lse=np.sqrt(np.diag(lc))
    tables['regresion_logistica']=pd.DataFrame({'Variable':variables,'Coeficiente':res.x,'Odds ratio':np.exp(res.x),'p aprox.':2*stats.t.sf(abs(res.x/lse),ldf)})
    tables['ajuste']=pd.DataFrame([{'N':len(d),'R2 ponderado':r2,'Pobreza ponderada hogares (%)':100*weighted(y,w),'MSE logit':weighted((y-prob)**2,w),'MSE constante':weighted((y-weighted(y,w))**2,w),'gl diseño aprox.':df,'Estratos unitarios omitidos':single,'Predicciones lineales fuera [0,1]':((yh<0)|(yh>1)).sum()}])
    # Store only essential local analytical fields; they are ignored in Git.
    d[['anio','dominio','estrato','psu','FACTOR07','pobre','gasto_pc','educacion','tres_servicios','MIEPERHO']].to_csv(CLEAN/'hogares_cusco_modelo.csv',index=False)
    fig,ax=plt.subplots(figsize=(7.6,4.2))
    for region,color in [('Perú',BLUE),('Cusco',TEAL)]:
        x=tables['pobreza'].query('Ámbito==@region'); ax.plot(x.Año,x['Pobreza (%)'],marker='o',lw=2.5,label=region,color=color)
        for a,b0 in zip(x.Año,x['Pobreza (%)']): ax.annotate(f'{b0:.2f}%',(a,b0),xytext=(0,9),textcoords='offset points',ha='center')
    ax.set(xticks=[2024,2025],ylim=(0,35),ylabel='% de personas',title='Incidencia de pobreza monetaria'); ax.legend(); savefig('pobreza.png')
    pvt=tables['servicios'].pivot(index='Servicio',columns='Año',values='Cobertura (%)')
    ax=pvt.plot.barh(figsize=(7.5,4.2),color=[BLUE,TEAL],width=.7); ax.set(xlabel='% de hogares ponderados',xlim=(0,105),title='Acceso a servicios básicos en Cusco'); ax.legend(title='Año'); savefig('servicios.png')
    plt.figure(figsize=(6.1,4.8)); plt.plot([0,1],[0,1],ls='--',color='gray',label='Igualdad perfecta')
    for (year,(p,l)),c in zip(curves.items(),[BLUE,TEAL]): plt.plot(p,l,label=str(year),color=c,lw=2.5)
    plt.xlabel('Proporción acumulada de personas'); plt.ylabel('Proporción acumulada de gasto'); plt.title('Curva de Lorenz del gasto per cápita'); plt.legend(); savefig('lorenz.png')
    pvt=tables['educacion'].pivot(index='Educación del jefe',columns='Año',values='Pobreza hogares (%)').reindex(['Sin nivel/inicial','Primaria','Secundaria','Superior'])
    ax=pvt.plot.bar(figsize=(7.8,4.1),color=[BLUE,TEAL],rot=0); ax.set(ylabel='% de hogares pobres',xlabel='',title='Pobreza por educación del jefe de hogar'); savefig('educacion.png')
    t=tables['regresion_lineal'].iloc[1:]; fig,ax=plt.subplots(figsize=(7.6,4.4))
    ax.errorbar(t['Coeficiente (pp)'],range(len(t)),xerr=[t['Coeficiente (pp)']-t['IC inferior (pp)'],t['IC superior (pp)']-t['Coeficiente (pp)']],fmt='o',color=BLUE,capsize=4)
    ax.axvline(0,color='gray',ls='--'); ax.set(yticks=range(len(t)),yticklabels=t.Variable,xlabel='Puntos porcentuales (IC 95% aproximado)',title='Modelo lineal ponderado de pobreza'); ax.invert_yaxis(); savefig('coeficientes.png')
    for name,table in tables.items(): table.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig')
    return tables

if __name__=='__main__':
    for k,v in calculate().items(): print('\n'+k+'\n'+v.round(4).to_string(index=False))
