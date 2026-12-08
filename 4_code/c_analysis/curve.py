import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np, itertools, time, sys, engine
from joblib import Parallel, delayed
P=pd.read_pickle(WORK+'panel5.pkl')
POOL=['SIZE','ROA','TANG','LIQ','GROWTH','SALES_GROWTH','CFO_TA','DIV_PAYER','DIV_TA','ASSET_TURN','NPM','CASH_TA','PAYOUT']
def samp(tim):
    if tim=='lag': return P[(P.year>=2011)&P.CSP_TEXT.notna()&P.GI_INDEX.notna()&P.CRE_TEXT_Z.notna()&P.L_CRE_TEXT_Z.notna()].copy()
    return P[(P.year>=2010)&P.CSP_TEXT.notna()&P.GI_INDEX.notna()&P.CRE_TEXT_Z.notna()].copy()
S={t:samp(t) for t in ['lag','same']}
def run(tim, combo):
    pre='L_' if tim=='lag' else ''
    lev=pre+'LEV'; C=[pre+c for c in combo]
    d=S[tim].dropna(subset=[lev]+C)   # common sample across the three equations
    out={'timing':tim,'controls':'+'.join(combo),'k':len(combo)}
    for nm,y,xs in [('total','CSP_TEXT',[lev]+C),('a','GI_INDEX',[lev]+C),('b','CSP_TEXT',[lev,'GI_INDEX']+C)]:
        r=engine.fe(d,y,xs)
        if r is None: return None
        out[nm+'_b']=r['b'][lev]; out[nm+'_se']=r['se'][lev]; out[nm+'_n']=r['n']; out[nm+'_bic']=r['bic']; out[nm+'_r2']=r['r2w']
        if nm=='b': out['gi_b']=r['b']['GI_INDEX']; out['gi_se']=r['se']['GI_INDEX']
    out['firms']=r['firms']
    return out
combos=[c for k in range(len(POOL)+1) for c in itertools.combinations(POOL,k)]
t0=time.time()
res=Parallel(n_jobs=2,batch_size=64)(delayed(run)(t,c) for t in ['lag','same'] for c in combos)
R=pd.DataFrame([r for r in res if r])
R.to_pickle(WORK+'curve.pkl'); print(len(R), time.time()-t0)
