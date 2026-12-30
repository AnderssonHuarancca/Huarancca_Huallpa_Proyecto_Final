"""Pronóstico mensual del empleo registrado. Validación temporal reproducible."""
from analisis import ROOT,OUT,FIG,RAW,BLUE,TEAL,ORANGE,savefig
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import minimize

def hw(y,h):
    # Holt-Winters aditivo: nivel, pendiente, componente de cada mes.
    m=12; y=np.asarray(y,float)
    means=[y[i:i+m].mean() for i in [0,m]]
    i_level=means[0]; i_trend=(means[1]-means[0])/m
    i_season=y[:m]-(i_level+i_trend*(np.arange(m)-(m-1)/2))
    i_season-=i_season.mean()
    def run(theta):
        a,b,g=theta
        l=i_level+i_trend*(m-1)/2; tr=i_trend; s=list(i_season); e=[]
        for t in range(m,len(y)):
            q=t%m; pred=l+tr+s[q]; e.append(y[t]-pred)
            old=l; l=a*(y[t]-s[q])+(1-a)*(l+tr)
            tr=b*(l-old)+(1-b)*tr
            s[q]=g*(y[t]-l)+(1-g)*s[q]
        return np.mean(np.square(e)),np.array([l+(k+1)*tr+s[(len(y)+k)%m] for k in range(h)])
    fit=minimize(lambda p:run(p)[0],[.35,.1,.3],method='L-BFGS-B',bounds=[(.001,.999)]*3)
    return run(fit.x)[1]
def dummy(y,h):
    def design(t): return np.column_stack([np.ones(len(t)),t/12]+[(t%12==j).astype(float) for j in range(1,12)])
    return design(np.arange(len(y),len(y)+h))@np.linalg.lstsq(design(np.arange(len(y))),y,rcond=None)[0]
def forecasts(y,h):
    return {'Naïve':np.repeat(y[-1],h),'Holt-Winters':hw(y,h),'Tendencia + dummies':dummy(y,h)}
def forecast():
    d=pd.read_csv(RAW/'empleo_cusco_mtpe.csv',parse_dates=['fecha']).set_index('fecha').sort_index().asfreq('MS')
    assert d.index.is_unique and d.trabajadores.notna().all() and (d.trabajadores>0).all()
    y=d.trabajadores.to_numpy(float); train=y[:-12]; test=y[-12:]
    p=forecasts(train,12)
    metrics=pd.DataFrame([{'Modelo':k,'RMSE':np.sqrt(np.mean((test-v)**2)),'MAPE (%)':100*np.mean(abs((test-v)/test))} for k,v in p.items()]).sort_values('RMSE')
    best=metrics.iloc[0].Modelo
    v=forecasts(y,12); dates=pd.date_range(d.index[-1]+pd.offsets.MonthBegin(1),periods=12,freq='MS')
    pred=pd.DataFrame(v,index=dates); pred.index.name='Fecha'
    back=pd.DataFrame({'Real':test,**p},index=d.index[-12:]); back.index.name='Fecha'
    trimestral=pred.resample('QS').mean(); trimestral.index=trimestral.index.to_period('Q').astype(str); trimestral.index.name='Trimestre'
    # Decomposition: centered moving average, average monthly residual, and irregular remainder.
    trend=d.trabajadores.rolling(12,center=True).mean().rolling(2).mean()
    residual=d.trabajadores-trend
    month=residual.groupby(residual.index.month).mean(); month-=month.mean()
    season=pd.Series(d.index.month.map(month),index=d.index)
    irregular=d.trabajadores-trend-season
    # Trend-cycle combined; a separate economic cycle is not identified by this decomposition.
    dec=pd.DataFrame({'Observado':d.trabajadores,'Tendencia-ciclo':trend,'Estacionalidad':season,'Irregular':irregular})
    source='Fuente: MTPE, Planilla Electrónica, 2015–2025. Elaboración propia.'
    fig,axes=plt.subplots(4,1,figsize=(9,8),sharex=True)
    for ax,col in zip(axes,dec.columns): ax.plot(dec.index,dec[col],color=BLUE,lw=1.7); ax.set_ylabel(col,fontsize=9)
    axes[0].set_title('Descomposición aditiva del empleo formal privado de Cusco'); savefig('descomposicion.png',source)
    fig,ax=plt.subplots(figsize=(8.8,4.5)); ax.plot(d.index[:-12],train,color=BLUE,label='Entrenamiento 2015–24'); ax.plot(back.index,test,color='#17352F',lw=2.5,label='Real 2025')
    for (k,z),c in zip(p.items(),['#888888',TEAL,ORANGE]): ax.plot(back.index,z,ls='--',color=c,label=k)
    ax.axvline(back.index[0],ls=':',color='gray'); ax.set(title='Validación fuera de muestra: 2025',ylabel='Trabajadores/puestos'); ax.legend(ncol=2,fontsize=8); savefig('validacion.png',source)
    fig,ax=plt.subplots(figsize=(8.8,4.5)); ax.plot(d.index,y,color=BLUE,label='Observado')
    ax.plot([d.index[-1],*dates],[y[-1],*v[best]],color=TEAL,ls='--',marker='o',ms=3,label=best+' (2026)')
    ax.axvline(dates[0],color='gray',ls=':'); ax.set(title='Proyección del empleo formal privado, cuatro trimestres',ylabel='Trabajadores/puestos'); ax.legend(); savefig('pronostico.png',source)
    metrics.to_csv(OUT/'metricas_pronostico.csv',index=False,encoding='utf-8-sig')
    pred.to_csv(OUT/'pronosticos_mensuales.csv',encoding='utf-8-sig')
    trimestral.to_csv(OUT/'pronosticos_trimestrales.csv',encoding='utf-8-sig')
    back.to_csv(OUT/'validacion_2025.csv',encoding='utf-8-sig')
    dec.to_csv(OUT/'descomposicion.csv',encoding='utf-8-sig')
    # Year-over-year growth and annual average rates, also tracked for the unit II requirement.
    d['Variacion interanual (%)']=d.trabajadores.pct_change(12)*100
    d.to_csv(OUT/'empleo_variacion_interanual.csv',encoding='utf-8-sig')
    return metrics,trimestral,best
if __name__=='__main__':
    print(forecast())
