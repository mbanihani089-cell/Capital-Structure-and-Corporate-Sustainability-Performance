import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np, warnings, engine; warnings.filterwarnings('ignore')
from sysgmm import sys_gmm
from scipy.stats import norm
P=pd.read_pickle(WORK+'panel5.pkl')
g=P[P.year>=2010].copy(); g['fid']=g.symbol
g['L_CSP']=g['L_CSP_TEXT']; g['L_GI']=g['L_GI_INDEX']
BASE=['L_SIZE','L_ROA','L_TANG','L_LIQ']; DIV=BASE+['L_DIV_PAYER','L_DIV_TA']
EQ={'CSP (total)':('CSP_TEXT','L_CSP',[]),'GI (a-path)':('GI_INDEX','L_GI',[]),'CSP with GI':('CSP_TEXT','L_CSP',['GI_INDEX'])}
rows=[]
def add(model,eq,coef,se,ylagname,tab_rho,diag,n,inst='-'):
    rows.append(dict(model=model,eq=eq,**coef,diag=diag,n=n,inst=inst))
res={}
for mname,kind,ctrl,lags,levtype in [
   ('D1 FE + lagged DV (LSDV)','fe',BASE,None,None),
   ('D2 System GMM, lags 2-3, LEV predetermined','gmm',BASE,(2,3),'pre'),
   ('D3 System GMM, lags 3-4, LEV predetermined','gmm',BASE,(3,4),'pre'),
   ('D4 System GMM, lags 2-3, LEV endogenous','gmm',BASE,(2,3),'endo'),
   ('D5 System GMM, lags 3-4, + dividends','gmm',DIV,(3,4),'pre')]:
    for eqn,(y,yl,endo) in EQ.items():
        if kind=='fe':
            d=g[g.year>=2011]
            r=engine.fe(d,y,[yl,'L_LEV']+endo+ctrl)
            out={v:(r['b'][v],r['se'][v]) for v in [yl,'L_LEV']+endo}
            dg=dict(obs=r['n'],groups=r['firms'],instruments='-',pAR2=np.nan,pJ=np.nan,AR2=np.nan,J=np.nan,dfJ='-')
        else:
            en=endo+(['L_LEV'] if levtype=='endo' else []); pre=[] if levtype=='endo' else ['L_LEV']
            tab,dg=sys_gmm(g,y,yl,en,pre,ctrl,gmm_lags=lags)
            tab=tab.set_index('Variable')
            out={v:(tab.loc[v,'Coefficient'],tab.loc[v,'Std. error (Windmeijer)']) for v in [yl,'L_LEV']+endo}
        rho,rse=out[yl]; b,bse=out['L_LEV']
        lr=b/(1-rho); 
        # delta method for long-run effect (ignoring covariance)
        lrse=np.sqrt((bse/(1-rho))**2+(b*rse/(1-rho)**2)**2)
        res[(mname,eqn)]=dict(out=out,dg=dg,lr=(lr,lrse))
        print(mname,eqn,{k:(round(v[0],3),round(v[1],3)) for k,v in out.items()},'LR',round(lr,3),round(lrse,3),'AR2 p',round(dg.get('pAR2',np.nan),3) if dg.get('pAR2')==dg.get('pAR2') else '-','J p',dg.get('pJ'),dg['obs'],dg['groups'],dg['instruments'],flush=True)
pd.to_pickle(res,WORK+'dyn.pkl')
