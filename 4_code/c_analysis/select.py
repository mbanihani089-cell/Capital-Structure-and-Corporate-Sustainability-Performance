import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np, itertools, engine
P=pd.read_pickle(WORK+'panel5.pkl')
POOL=['SIZE','ROA','TANG','LIQ','GROWTH','SALES_GROWTH','CFO_TA','DIV_PAYER','DIV_TA','ASSET_TURN','NPM']
out=[]
for tim in ['lag','same']:
    pre='L_' if tim=='lag' else ''
    s=P[(P.year>=(2011 if tim=='lag' else 2010))&P.CSP_TEXT.notna()&P.GI_INDEX.notna()&P.CRE_TEXT_Z.notna()]
    if tim=='lag': s=s[s.L_CRE_TEXT_Z.notna()]
    s=s.dropna(subset=[pre+'LEV']+[pre+c for c in POOL])   # one common sample for all candidate sets
    best=[]
    for k in range(len(POOL)+1):
        for c in itertools.combinations(POOL,k):
            C=[pre+x for x in c]
            r1=engine.fe(s,'CSP_TEXT',[pre+'LEV']+C); r2=engine.fe(s,'GI_INDEX',[pre+'LEV']+C)
            best.append((tim,'+'.join(c),r1['bic']+r2['bic'],r1['n']))
    B=pd.DataFrame(best,columns=['timing','controls','bic_sum','n']).sort_values('bic_sum')
    print(tim,'common N',B.n.iloc[0]); print(B.head(5).to_string())
    out.append(B)
pd.concat(out).to_pickle(WORK+'bic.pkl')
