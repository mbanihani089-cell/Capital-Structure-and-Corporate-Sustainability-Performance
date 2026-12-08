import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np
O=WORK
P=pd.read_pickle(WORK+'spec_panel.pkl').sort_values(['symbol','year']).reset_index(drop=True)
raw=pd.read_csv(WORK+'panel_raw.csv')[['symbol','year','cash_bs','depreciation','retained_earnings']]
P=P.drop(columns=[c for c in ['cash_bs','depreciation','retained_earnings'] if c in P.columns]).merge(raw,on=['symbol','year'],how='left')
dv=pd.read_csv(O+'dividends_msx.csv')
P=P.merge(dv[['symbol','year','div_pct']],on=['symbol','year'],how='left')
P['div_pct']=P.div_pct.fillna(0)
sc=P.share_capital
P['DIV_PAYER']=(P.div_pct>0).astype(float)
P['DIV_AMT']=P.div_pct/100*sc
TA=P.total_assets.where(P.total_assets>0)
sd=lambda a,b: np.where(b.notna()&(b!=0)&a.notna(), a/b, np.nan)
P['DIV_TA']=sd(P.DIV_AMT,TA)
P['PAYOUT']=np.where(P.net_profit>0, np.minimum(P.DIV_AMT/P.net_profit, 2), np.nan)
P['CASH_TA']=sd(P.cash_bs,TA)
P['ASSET_TURN']=sd(P.revenue,TA)
P['NPM']=np.where(P.revenue>0, P.net_profit/P.revenue, np.nan)
P['NDTS']=sd(P.depreciation.abs(),TA)
P['RE_TA']=sd(P.retained_earnings,TA)
P['NCL_TA']=sd(P.noncurrent_liabilities,TA) if 'noncurrent_liabilities' in P else np.nan
NEW=['DIV_TA','PAYOUT','CASH_TA','ASSET_TURN','NPM','NDTS','RE_TA']
base=P.year>=2010
for c in NEW:
    lo,hi=P.loc[base,c].quantile([.01,.99]); P[c]=P[c].clip(lo,hi)
consec=P.groupby('symbol').year.diff()==1
for c in NEW+['DIV_PAYER','CFO_TA','CAPEX_TA']:
    P['L_'+c]=P.groupby('symbol')[c].shift(1).where(consec)
P.to_pickle(O+'panel5.pkl')
m=P[(P.year>=2011)&P.CSP_TEXT.notna()&P.GI_INDEX.notna()&P.L_LEV.notna()]
print(len(m)); print(m[['L_'+c for c in ['SIZE','ROA','TANG','LIQ','GROWTH','SALES_GROWTH','CFO_TA','CAPEX_TA','DIV_PAYER','DIV_TA','PAYOUT','ASSET_TURN','NPM','CASH_TA','NDTS','RE_TA']]].notna().sum().to_string())
