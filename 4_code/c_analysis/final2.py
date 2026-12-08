import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np, engine, warnings, shap, xgboost as xgb, matplotlib; warnings.filterwarnings('ignore')
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.model_selection import GroupKFold
from sklearn.metrics import r2_score
O=WORK; FG=OUT
P=pd.read_pickle(O+'panel5.pkl').sort_values(['symbol','year'])
s=P[(P.year>=2011)&P.CSP_TEXT.notna()&P.GI_INDEX.notna()&P.CRE_TEXT_Z.notna()&P.L_CRE_TEXT_Z.notna()].dropna(subset=['L_TLTA','L_SIZE','L_ROA','L_TANG','L_LIQ']).copy()
s=s[s.groupby('symbol').symbol.transform('size')>1].reset_index(drop=True)
CT=['L_SIZE','L_ROA','L_TANG','L_LIQ']
out={}
# P10/P90 descriptives
D=['CSP_TEXT','GI_INDEX','L_TLTA','L_LEV','L_SIZE','L_ROA','L_TANG','L_LIQ','CRE_IND','L_CRE_TEXT_Z']
out['desc']=s[D].describe(percentiles=[.1,.25,.5,.75,.9]).T[['count','mean','std','10%','25%','50%','75%','90%']]
# ---- net effect by industry with bootstrap
d=s.copy(); d['Lc']=d.L_TLTA-d.L_TLTA.mean(); d['LxC']=d.Lc*d.CRE_IND
def net(q):
    r1=engine.fe(q,'CSP_TEXT',['Lc','LxC']+CT); r2=engine.fe(q,'GI_INDEX',['Lc','LxC']+CT); r3=engine.fe(q,'CSP_TEXT',['Lc','LxC','GI_INDEX']+CT)
    t0=engine.fe(q,'CSP_TEXT',['L_TLTA']+CT); a0=engine.fe(q,'GI_INDEX',['L_TLTA']+CT); b0=engine.fe(q,'CSP_TEXT',['L_TLTA','GI_INDEX']+CT)
    if None in (r1,r2,r3,t0,a0,b0): return None
    b=r3['b']['GI_INDEX']; B0=b0['b']['GI_INDEX']
    res=[t0['b']['L_TLTA'], b0['b']['L_TLTA'], a0['b']['L_TLTA']*B0]
    for g in [0,1]:
        tot=r1['b']['Lc']+g*r1['b']['LxC']; dirc=r3['b']['Lc']+g*r3['b']['LxC']; ind=(r2['b']['Lc']+g*r2['b']['LxC'])*b
        res+= [tot,dirc,ind]
    return res
pt=net(d); rng=np.random.default_rng(5); firms=d.symbol.unique(); idx={f:d.index[d.symbol==f] for f in firms}; bs=[]
for _ in range(1000):
    pick=rng.choice(firms,len(firms)); parts=[]
    for j,f in enumerate(pick): q=d.loc[idx[f]].copy(); q['symbol']=f+'_'+str(j); parts.append(q)
    r=net(pd.concat(parts)); 
    if r: bs.append(r)
bs=np.array(bs)
lab=['All firms: net (total) effect','All firms: direct effect','All firms: indirect effect via GI','Low-carbon: net effect','Low-carbon: direct effect','Low-carbon: indirect effect','Carbon-intensive: net effect','Carbon-intensive: direct effect','Carbon-intensive: indirect effect']
out['net']=[(l,pt[i],*np.percentile(bs[:,i],[2.5,97.5])) for i,l in enumerate(lab)]; out['netB']=len(bs)
for x in out['net']: print([x[0]]+[round(v,3) for v in x[1:]])
# ---- XAI
NM={'L_TLTA':'Leverage','GI_INDEX':'Green innovation','L_SIZE':'Size','L_ROA':'ROA','L_TANG':'Tangibility','L_LIQ':'Liquidity','CRE_IND':'Carbon-intensive industry','L_CRE_TEXT_Z':'Climate-risk text'}
PARAM=dict(n_estimators=400,max_depth=3,learning_rate=0.03,subsample=0.8,colsample_bytree=0.8,min_child_weight=5,reg_lambda=1.0,random_state=1)
def within(df,cols):
    Dm=pd.get_dummies(df[['symbol','year']].astype(str),drop_first=True).astype(float).values
    Z=np.column_stack([np.ones(len(df)),Dm]); b,*_=np.linalg.lstsq(Z,df[cols].values,rcond=None)
    o=df[cols].copy(); o[:]=df[cols].values-Z@b; return o
xai={}
specs={'CSP (levels)':('CSP_TEXT',['L_TLTA','GI_INDEX','L_SIZE','L_ROA','L_TANG','L_LIQ','CRE_IND','L_CRE_TEXT_Z'],False),
       'GI (levels)':('GI_INDEX',['L_TLTA','L_SIZE','L_ROA','L_TANG','L_LIQ','CRE_IND','L_CRE_TEXT_Z'],False),
       'CSP (within-firm)':('CSP_TEXT',['L_TLTA','GI_INDEX','L_SIZE','L_ROA','L_TANG','L_LIQ','L_CRE_TEXT_Z'],True)}
bins=[-1,0.3,0.5,0.7,10]
for tag,(y,X,wf) in specs.items():
    if wf:
        W=within(s,[y]+X); Y=W[y]; XX=W[X]
    else: Y=s[y]; XX=s[X]
    pred=np.zeros(len(Y))
    for tr,te in GroupKFold(5).split(XX,Y,s.symbol):
        m=xgb.XGBRegressor(**PARAM).fit(XX.iloc[tr],Y.iloc[tr]); pred[te]=m.predict(XX.iloc[te])
    m=xgb.XGBRegressor(**PARAM).fit(XX,Y); ex=shap.TreeExplainer(m); sv=ex.shap_values(XX)
    imp=pd.Series(np.abs(sv).mean(0),index=X).sort_values(ascending=False)
    j=X.index('L_TLTA'); lev=s.L_TLTA.values; sl=sv[:,j]
    bands=pd.Series(sl).groupby(pd.cut(lev,bins,labels=['<0.30','0.30-0.50','0.50-0.70','>0.70'])).mean()
    slopes={g:np.polyfit(XX['L_TLTA'].values[s.CRE_IND.values==g],sl[s.CRE_IND.values==g],1)[0] for g in [0,1]}
    xai[tag]=dict(cv=r2_score(Y,pred),ins=r2_score(Y,m.predict(XX)),imp=imp,share=imp/imp.sum(),bands=bands,slope=np.polyfit(XX['L_TLTA'].values,sl,1)[0],slopes=slopes,n=len(Y))
    print(tag,'CV',round(xai[tag]['cv'],3),'in',round(xai[tag]['ins'],3)); print((imp/imp.sum()).round(3).to_dict()); print(bands.round(3).to_dict(), 'slope',round(xai[tag]['slope'],3), {k:round(v,3) for k,v in slopes.items()})
    if tag=='CSP (levels)': sv_csp, X_csp = sv, XX
    if tag=='CSP (within-firm)': sv_w, X_w = sv, XX
out['xai']=xai
pd.to_pickle(out,O+'final2.pkl')
# ---- figures (Times-like font)
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Nimbus Roman','DejaVu Serif'],'font.size':10})
fig,axs=plt.subplots(1,2,figsize=(7.6,3.4))
for ax,tag in zip(axs,['CSP (levels)','GI (levels)']):
    sh=xai[tag]['share'].sort_values()
    ax.barh([NM[k] for k in sh.index],sh.values*100,color=['#C0504D' if k=='L_TLTA' else '#4F6D8F' for k in sh.index])
    ax.set_xlabel('Share of mean |SHAP| (%)'); ax.set_title('Panel '+('A' if tag.startswith('CSP') else 'B')+': '+('CSP' if tag.startswith('CSP') else 'Green innovation'),fontsize=10)
    for sp in ['top','right']: ax.spines[sp].set_visible(False)
plt.tight_layout(); plt.savefig(FG+'fig2_shap_importance.png',dpi=300,bbox_inches='tight'); plt.close()
fig,ax=plt.subplots(figsize=(6,3.6)); c=s.CRE_IND.values; j=list(X_w.columns).index('L_TLTA')
for g,col,l,mk in [(0,'#4F6D8F','Low-carbon industries','o'),(1,'#C0504D','Carbon-intensive industries','^')]:
    ax.scatter(X_w['L_TLTA'].values[c==g],sv_w[c==g,j],s=10,alpha=.6,color=col,marker=mk,label=l)
ax.axhline(0,color='grey',lw=.6); ax.set_xlabel('Leverage, deviation from firm and year means'); ax.set_ylabel('SHAP value of leverage (CSP points)')
for sp in ['top','right']: ax.spines[sp].set_visible(False)
ax.legend(frameon=False,fontsize=9); plt.tight_layout(); plt.savefig(FG+'fig3_shap_leverage.png',dpi=300,bbox_inches='tight'); plt.close()
print('figs ok')
