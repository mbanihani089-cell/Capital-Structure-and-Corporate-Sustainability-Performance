import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np
O = WORK
wd = pd.read_pickle(O + 'vars_wd.pkl').sort_values(['symbol', 'year']).reset_index(drop=True)
px = pd.read_csv(O + 'prices.csv'); px = px[px.price > 0]
wd = wd.merge(px, on=['symbol', 'year'], how='left')
# market leverage: shares = share capital / nominal value (RO 0.100 per share, standard for SAOG)
fin = pd.read_csv(O + 'panel_raw.csv')[['symbol', 'year', 'share_capital']]
wd = wd.merge(fin, on=['symbol', 'year'], how='left')
wd['MVE'] = wd.price * wd.share_capital / 0.1
wd['MLEV'] = np.where(wd.MVE.notna() & ((wd.DEBT_TOTAL + wd.MVE) > 0), wd.DEBT_TOTAL / (wd.DEBT_TOTAL + wd.MVE), np.nan)
lo, hi = wd.loc[wd.year >= 2020, 'MLEV'].quantile([.01, .99]); wd['MLEV'] = wd.MLEV.clip(lo, hi)
wd['CRE_TEXT_Z'] = (wd.LN_CRE_TEXT - wd.LN_CRE_TEXT.mean()) / wd.LN_CRE_TEXT.std()
consec = wd.groupby('symbol').year.diff() == 1
LAG = ['LEV', 'LTD', 'MLEV', 'SIZE', 'ROA', 'GROWTH', 'SALES_GROWTH', 'TANG', 'LIQ', 'CRE_TEXT_Z', 'CSP_TEXT', 'GI_INDEX']
for v in LAG:
    wd['L_' + v] = wd.groupby('symbol')[v].shift(1).where(consec)
# leave-one-out industry median leverage (instrument), same year, lagged
def loo_median(g):
    vals = g.LEV.values; out = np.full(len(g), np.nan)
    for i in range(len(g)):
        o = np.delete(vals, i); o = o[~np.isnan(o)]
        if len(o): out[i] = np.median(o)
    return pd.Series(out, index=g.index)
wd['IND_LEV'] = wd.groupby(['sub_sector', 'year'], group_keys=False).apply(loo_median)
wd.loc[wd.groupby(['sub_sector', 'year']).LEV.transform('count') < 2, 'IND_LEV'] = np.nan
wd['L_IND_LEV'] = wd.groupby('symbol').IND_LEV.shift(1).where(consec)
wd['POST_ESG'] = (wd.year >= 2024).astype(int)
wd['POST_V2040'] = (wd.year >= 2021).astype(int)
wd.to_pickle(O + 'spec_panel.pkl')
for ctrl in [['L_SIZE', 'L_ROA', 'L_GROWTH', 'L_TANG', 'L_LIQ'], ['L_SIZE', 'L_ROA', 'L_SALES_GROWTH', 'L_TANG', 'L_LIQ'], ['L_SIZE', 'L_ROA', 'L_TANG', 'L_LIQ']]:
    s = wd.dropna(subset=['CSP_TEXT', 'GI_INDEX', 'L_LEV'] + ctrl)
    print(ctrl, len(s), s.symbol.nunique(), s.groupby('year').size().to_dict())
print('MLEV lag N', wd.dropna(subset=['L_MLEV', 'CSP_TEXT']).shape[0], 'IV N', wd.dropna(subset=['L_IND_LEV', 'L_LEV', 'CSP_TEXT']).shape[0])
