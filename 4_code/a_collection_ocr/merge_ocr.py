import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np, os, shutil
O=WORK
for f in ['panel_raw.csv','newvars.csv']:
    if not os.path.exists(O+f.replace('.csv','_preOCR.csv')): shutil.copy(O+f,O+f.replace('.csv','_preOCR.csv'))
p=pd.read_csv(O+'panel_raw_preOCR.csv'); n=pd.read_csv(O+'newvars_preOCR.csv',dtype={'gi_flags':str,'csp_flags':str})
o=pd.read_csv(os.path.join(ROOT,'1_raw_data','ocr_extracted_values.csv'))
o=o[o.check.notna()].copy()
o=o[~o.apply(lambda r:(r.symbol,r.year) in {('SMNP',2018)},axis=1)]
# sanity screens
o['debt']=o[['debt_st','debt_lt','lease_st','lease_lt']].sum(axis=1)
o.loc[(o.debt>1.01*o.total_liabilities)|(o.debt<0),['debt_st','debt_lt','lease_st','lease_lt']]=np.nan
o.loc[o.net_profit.abs()>o.total_assets,'net_profit']=np.nan
o.loc[o.revenue<0,'revenue']=np.nan
o.loc[o.cfo.abs()>o.total_assets,'cfo']=np.nan
# own filing preferred over next-year comparative
o['own']=(o.year==o.src_fy).astype(int)
o=o.sort_values('own',ascending=False).drop_duplicates(['symbol','year'])
FIN=['total_assets','total_liabilities','total_equity','current_assets','current_liabilities','noncurrent_liabilities','cash_bs','ppe','share_capital','revenue','net_profit','cfo','capex']
p=p.set_index(['symbol','year']); n=n.set_index(['symbol','year'])
log=[]
for r in o.itertuples():
    k=(r.symbol,r.year)
    if k not in p.index: p.loc[k,:]=np.nan
    filled=[]
    for c in FIN:
        v=getattr(r,c,np.nan)
        if c in p.columns and pd.isna(p.at[k,c]) and pd.notna(v): p.at[k,c]=v; filled.append(c)
    if filled and ('total_assets' in filled):
        p.at[k,'data_quality']='O: OCR of scanned filing (own year), BS identity verified' if r.own else 'O: OCR of scanned next-year filing (comparative column), BS identity verified'
    if k in n.index and n.loc[k,['debt_st','debt_lt','lease_st','lease_lt']].isna().all() and pd.notna(r.debt_st):
        for c in ['debt_st','debt_lt','lease_st','lease_lt']: n.at[k,c]=getattr(r,c)
        n.at[k,'debt_fy']=r.src_fy; filled.append('debt')
    if filled: log.append((r.symbol,r.year,r.src_fy,' '.join(filled)))
# unit consistency: compare each OCR row with the firm's median log10 total assets (all years)
p=p.reset_index(); n=n.reset_index()
isocr=p.data_quality.astype(str).str.startswith('O:')
lg=np.log10(p.total_assets.where(p.total_assets>0))
med=lg.groupby(p.symbol).transform('median')
fixed=[]
for i in p.index[isocr]:
    s_,y=p.at[i,'symbol'],p.at[i,'year']
    if pd.isna(lg[i]):
        p.loc[i,FIN]=np.nan; p.at[i,'data_quality']='none'; fixed.append((s_,y,'drop')); continue
    dlt=lg[i]-med[i]
    if abs(dlt)<=1.5: continue
    k=round(dlt/3)
    if k!=0 and abs(dlt-3*k)<=0.8: f=10.0**(-3*k)
    else: f=None
    j=n.index[(n.symbol==s_)&(n.year==y)]
    if f is None:
        p.loc[i,FIN]=np.nan; p.at[i,'data_quality']='none'; n.loc[j,['debt_st','debt_lt','lease_st','lease_lt']]=np.nan; fixed.append((s_,y,'drop')); continue
    p.loc[i,FIN]=p.loc[i,FIN]*f
    n.loc[j,['debt_st','debt_lt','lease_st','lease_lt']]=n.loc[j,['debt_st','debt_lt','lease_st','lease_lt']]*f
    fixed.append((s_,y,f))
print('unit fixes',fixed)
p.to_csv(O+'panel_raw.csv',index=False); n.to_csv(O+'newvars.csv',index=False)
L=pd.DataFrame(log,columns=['symbol','year','source_filing_FY','fields_filled']); L.to_csv(O+'OCR_fill_log.csv',index=False)
print(len(L),'firm-years updated;', L.fields_filled.str.contains('total_assets').sum(),'got TA;', L.fields_filled.str.contains('debt').sum(),'got debt')
