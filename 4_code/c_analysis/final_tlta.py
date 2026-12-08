import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np, engine, statsmodels.formula.api as smf, warnings; warnings.filterwarnings('ignore')
from scipy.stats import norm
from sysgmm import sys_gmm
O=WORK
P=pd.read_pickle(O+'panel5.pkl').sort_values(['symbol','year'])
cons=P.groupby('symbol').year.diff()==1
P['L_NEG']=P.groupby('symbol').total_equity.shift(1).lt(0).where(cons)
R={}
# ---- funnel
V=pd.read_pickle(WORK+'vars_data.pkl'); V=V[V.year.between(2010,2025)]
f=pd.read_csv(WORK+'firms.psv',sep='|')
fun=[('Companies in the MSX company list (listed and delisted)',len(f),None),('Less: financial sector (banks, insurance, finance, investment)',-(f.sector=='Financial').sum(),None),
     ('Non-financial firms (Industrial and Services)',(f.sector!='Financial').sum(),None)]
P10=P[P.year.between(2011,2025)]
fy=len(V); fun.append(('Firm-years 2010-2025 for these firms',None,fy))
fun.append(('Firm-years with audited financial statements (total assets)',None,int(V.total_assets.notna().sum())))
fun.append(('Firm-years with machine-readable text (CSP and GI scored)',None,int((V.total_assets.notna()&V.CSP_TEXT.notna()&V.GI_INDEX.notna()).sum())))
s=P[(P.year>=2011)&P.CSP_TEXT.notna()&P.GI_INDEX.notna()&P.CRE_TEXT_Z.notna()&P.L_CRE_TEXT_Z.notna()].dropna(subset=['L_TLTA','L_SIZE','L_ROA','L_TANG','L_LIQ']).copy()
fun.append(('Firm-years 2011-2025 with lagged leverage and controls',None,len(s)))
s=s[s.groupby('symbol').symbol.transform('size')>1].copy()
fun.append(('Less: firms with a single observation',None,-(fun[-1][2]-len(s))))
fun.append(('Final estimation sample',s.symbol.nunique(),len(s)))
R['funnel']=fun
raw=pd.read_pickle(WORK+'vars_data.pkl')[['symbol','year','data_quality']].rename(columns={'data_quality':'dq'}); raw['year']+=1
q=s.merge(raw,on=['symbol','year'],how='left'); R['dq']=q.dq.astype(str).str[:1].value_counts().to_dict()
R['years']=s.groupby('year').size().to_dict(); R['sector']=s.groupby('sector').symbol.nunique().to_dict()
# ---- descriptives
D=['CSP_TEXT','GI_INDEX','L_TLTA','L_LEV','L_SIZE','L_ROA','L_TANG','L_LIQ','CRE_IND','L_CRE_TEXT_Z']
R['desc']=s[D].describe(percentiles=[.25,.5,.75]).T[['count','mean','std','min','25%','50%','75%','max']]
R['corr']=s[D].corr()
CTRL=['L_SIZE','L_ROA','L_TANG','L_LIQ']
def fe(d,y,x): return engine.fe(d,y,x)
# ---- main
R['main']={k:fe(s,y,x) for k,(y,x) in {'total':('CSP_TEXT',['L_TLTA']+CTRL),'a':('GI_INDEX',['L_TLTA']+CTRL),'b':('CSP_TEXT',['L_TLTA','GI_INDEX']+CTRL)}.items()}
# moderation
d=s.copy(); d['Lc']=d.L_TLTA-d.L_TLTA.mean(); d['LxC']=d.Lc*d.CRE_IND; d['GIc']=d.GI_INDEX-d.GI_INDEX.mean(); d['GxC']=d.GIc*d.CRE_IND
R['mod']={'a':fe(d,'GI_INDEX',['Lc','LxC']+CTRL),'b':fe(d,'CSP_TEXT',['Lc','GIc','GxC']+CTRL)}
d2=d.copy(); d2['LxC']=d2.Lc*(1-d2.CRE_IND); R['mod_hi']=fe(d2,'GI_INDEX',['Lc','LxC']+CTRL)
# bootstrap
rng=np.random.default_rng(11); firms=d.symbol.unique(); idx={f:d.index[d.symbol==f] for f in firms}; bs=[]
def stats(q):
    t=fe(q,'CSP_TEXT',['L_TLTA']+CTRL); a=fe(q,'GI_INDEX',['L_TLTA']+CTRL); b=fe(q,'CSP_TEXT',['L_TLTA','GI_INDEX']+CTRL); m=fe(q,'GI_INDEX',['Lc','LxC']+CTRL); m2=fe(q,'CSP_TEXT',['Lc','GIc','GxC']+CTRL)
    if None in (t,a,b,m,m2): return None
    bb=b['b']['GI_INDEX']; a0=m['b']['Lc']; a1=m['b']['LxC']; b0=m2['b']['GIc']; b1=m2['b']['GxC']
    return [t['b']['L_TLTA'],b['b']['L_TLTA'],a['b']['L_TLTA'],bb,a['b']['L_TLTA']*bb,a0*bb,(a0+a1)*bb,a1*bb,a['b']['L_TLTA']*b1]
pt=stats(d)
for _ in range(2000):
    pick=rng.choice(firms,len(firms)); parts=[]
    for j,f_ in enumerate(pick): qq=d.loc[idx[f_]].copy(); qq['symbol']=f_+'_'+str(j); parts.append(qq)
    r=stats(pd.concat(parts)); 
    if r: bs.append(r)
bs=np.array(bs)
names=['Total effect','Direct effect','a-path (leverage to GI)','b-path (GI to CSP)','Indirect effect','Indirect effect, low-carbon industries','Indirect effect, carbon-intensive industries','Index of moderated mediation, first stage','Index of moderated mediation, second stage']
R['boot']=[(n,pt[i],*np.percentile(bs[:,i],[2.5,97.5])) for i,n in enumerate(names)]; R['B']=len(bs)
# Mundlak
g=pd.factorize(s.symbol)[0]; m_=s.copy()
for v in ['L_TLTA']+CTRL: m_['m_'+v]=m_.groupby('symbol')[v].transform('mean')
mund={}
for k,(y,extra) in {'total':('CSP_TEXT',''),'a':('GI_INDEX',''),'b':('CSP_TEXT','GI_INDEX+')}.items():
    m=smf.ols(f'{y}~{extra}L_TLTA+L_SIZE+L_ROA+L_TANG+L_LIQ+m_L_TLTA+m_L_SIZE+m_L_ROA+m_L_TANG+m_L_LIQ+C(sub_sector)+C(year)',data=m_).fit(cov_type='cluster',cov_kwds={'groups':g})
    t=m.t_test('L_TLTA + m_L_TLTA = 0')
    mund[k]=dict(params=m.params,bse=m.bse,p=m.pvalues,btot=float(t.effect[0]),btot_se=float(t.sd[0][0]),btot_p=float(t.pvalue),n=int(m.nobs),r2=m.rsquared)
R['mund']=mund
# robustness: LEV coefficient in total / a / b
rob={}
def three(dd,lev,CC,lab):
    rob[lab]={k:fe(dd,y,x) for k,(y,x) in {'total':('CSP_TEXT',[lev]+CC),'a':('GI_INDEX',[lev]+CC),'b':('CSP_TEXT',[lev,'GI_INDEX']+CC)}.items()}; rob[lab]['lev']=lev
three(s,'L_LEV',CTRL,'Interest-bearing debt / TA')
three(s[s.L_NEG!=True],'L_TLTA',CTRL,'Excluding negative-equity firm-years')
ss=s.dropna(subset=['L_SIZE_MCAP']); three(ss,'L_TLTA',['L_SIZE_MCAP','L_ROA','L_TANG','L_LIQ'],'Size = ln(market capitalisation)')
se_=s.dropna(subset=['L_DIV_PAYER','L_DIV_TA','L_GROWTH','L_SALES_GROWTH','L_CFO_TA','L_ASSET_TURN','L_NPM']); three(se_,'L_TLTA',CTRL+['L_DIV_PAYER','L_DIV_TA','L_GROWTH','L_SALES_GROWTH','L_CFO_TA','L_ASSET_TURN','L_NPM'],'Extended controls (dividends, growth, cash flow, turnover, margin)')
# same year
P['TLTA_t']=P.TLTA
sy=P[(P.year>=2010)&P.CSP_TEXT.notna()&P.GI_INDEX.notna()&P.CRE_TEXT_Z.notna()].dropna(subset=['TLTA','SIZE','ROA','TANG','LIQ']); sy=sy[sy.groupby('symbol').symbol.transform('size')>1]
three(sy,'TLTA',['SIZE','ROA','TANG','LIQ'],'Same-year leverage and controls (t)')
three(s[s.year<=2019],'L_TLTA',CTRL,'Pre-2020 (before COVID-19 and Vision 2040)')
R['rob']=rob
# system GMM with TLTA (AR(2) dynamics), lag t-1 predetermined
gg=P[P.year>=2010].copy(); gg['fid']=gg.symbol; gg['L_CSP']=gg.L_CSP_TEXT; gg['L_GI']=gg.L_GI_INDEX
c2=gg.groupby('symbol').year.diff(2)==2
gg['L2_CSP']=gg.groupby('symbol').CSP_TEXT.shift(2).where(c2); gg['L2_GI']=gg.groupby('symbol').GI_INDEX.shift(2).where(c2)
gm={}
for k,(y,yl,yl2,en) in {'total':('CSP_TEXT','L_CSP','L2_CSP',[]),'a':('GI_INDEX','L_GI','L2_GI',[]),'b':('CSP_TEXT','L_CSP','L2_CSP',['GI_INDEX'])}.items():
    tab,dg=sys_gmm(gg,y,yl,en,['L_TLTA'],CTRL+[yl2],gmm_lags=(2,3)); gm[k]=(tab.set_index('Variable'),dg)
R['gmm']=gm
pd.to_pickle(R,O+'final_tlta.pkl')
print('funnel',fun); print('dq',R['dq']); print(R['years']); print(R['sector'])
for x in R['boot']: print([x[0]]+[round(v,3) for v in x[1:]])
for k,v in rob.items(): print(k, {e:(round(v[e]['b'][v['lev']],3),round(v[e]['se'][v['lev']],3),v[e]['n']) for e in ['total','a','b']}, 'GI',round(v['b']['b']['GI_INDEX'],3),round(v['b']['se']['GI_INDEX'],3))
for k,(t,dg) in gm.items(): print('GMM',k,{v:(round(t.loc[v,'Coefficient'],3),round(t.loc[v,'Std. error (Windmeijer)'],3)) for v in t.index if v in ('L_TLTA','GI_INDEX','L_CSP','L_GI','L2_CSP','L2_GI')}, round(dg['pAR2'],3), round(dg['pJ'],3), dg['obs'],dg['groups'],dg['instruments'])
