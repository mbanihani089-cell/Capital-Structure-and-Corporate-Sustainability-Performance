# Step 5: export the analysis-ready datasets (full panel and the 513-observation estimation sample)
import os, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
O = os.path.join(ROOT, 'work') + '/'
P = pd.read_pickle(O + 'panel5.pkl').sort_values(['symbol', 'year'])
cond = ((P.year >= 2011) & P.CSP_TEXT.notna() & P.GI_INDEX.notna() & P.CRE_TEXT_Z.notna() & P.L_CRE_TEXT_Z.notna()
        & P[['L_TLTA', 'L_SIZE', 'L_ROA', 'L_TANG', 'L_LIQ']].notna().all(axis=1))
s = P[cond]; s = s[s.groupby('symbol').symbol.transform('size') > 1]          # drop singleton firms
P['IN_MAIN_SAMPLE'] = P.index.isin(s.index).astype(int)
ID = ['symbol', 'name', 'sector', 'sub_sector', 'year', 'data_quality', 'IN_MAIN_SAMPLE']
MAIN = ['CSP_TEXT', 'CSP_TEXT_E', 'CSP_TEXT_S', 'CSP_TEXT_G', 'GI_INDEX', 'GI_PRODUCT', 'GI_PROCESS', 'TLTA', 'L_TLTA', 'SIZE', 'L_SIZE',
        'ROA', 'L_ROA', 'TANG', 'L_TANG', 'LIQ', 'L_LIQ', 'CRE_IND', 'CRE_TEXT_Z', 'L_CRE_TEXT_Z']
ROB = ['LEV', 'L_LEV', 'DEBT_TOTAL', 'SIZE_MCAP', 'L_SIZE_MCAP', 'MCAP', 'MTB', 'L_MTB', 'DIV_PAYER', 'DIV_TA', 'L_DIV_TA', 'PAYOUT',
       'CASH_TA', 'L_CASH_TA', 'ASSET_TURN', 'NPM', 'NDTS', 'RE_TA', 'CFO_TA', 'CAPEX_TA', 'SALES_GROWTH', 'L_CSP_TEXT', 'L_GI_INDEX']
RAW = ['total_assets', 'total_liabilities', 'total_equity', 'revenue', 'net_profit', 'ppe', 'current_assets', 'current_liabilities',
       'cash_bs', 'cfo', 'capex', 'debt_st', 'debt_lt', 'lease_st', 'lease_lt', 'retained_earnings', 'depreciation', 'close', 'shares', 'nominal']
cols = [c for c in ID + MAIN + ROB + RAW if c in P.columns]
full = P[cols].reset_index(drop=True); est = full[full.IN_MAIN_SAMPLE == 1].drop(columns='IN_MAIN_SAMPLE').reset_index(drop=True)
D = os.path.join(ROOT, '2_analysis_data'); os.makedirs(D, exist_ok=True)
est.to_csv(os.path.join(D, 'MSX_Final_Analysis_Data_N513.csv'), index=False)
full.to_csv(os.path.join(D, 'MSX_Final_Analysis_Data_full_panel.csv'), index=False)
print('estimation sample:', est.shape, 'firms:', est.symbol.nunique())

# Stata versions: the estimation sample, and the full panel with every variable the Stata do-file needs
lab = dict(zip(*[pd.read_csv(os.path.join(ROOT, '3_documentation', 'variable_definitions.csv'))[c] for c in ['Variable', 'Definition']]))
def to_dta(df, path):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == bool: df[c] = df[c].astype(int)
        if df[c].dtype == object or str(df[c].dtype).startswith('str'): df[c] = df[c].fillna('').astype(str)
    df.to_stata(path, write_index=False, version=118, variable_labels={c: str(lab.get(c, ''))[:80] for c in df.columns})
to_dta(est, os.path.join(D, 'MSX_Final_Analysis_Data_N513.dta'))
SV = ['symbol', 'name', 'sector', 'sub_sector', 'year', 'data_quality', 'IN_MAIN_SAMPLE',
      'CSP_TEXT', 'GI_INDEX', 'CRE_IND', 'CRE_TEXT_Z', 'L_CRE_TEXT_Z', 'TLTA', 'L_TLTA', 'L_LEV',
      'SIZE', 'ROA', 'TANG', 'LIQ', 'L_SIZE', 'L_ROA', 'L_TANG', 'L_LIQ', 'L_SIZE_MCAP',
      'L_DIV_PAYER', 'L_DIV_TA', 'L_GROWTH', 'L_SALES_GROWTH', 'L_CFO_TA', 'L_ASSET_TURN', 'L_NPM',
      'L_CSP_TEXT', 'L_GI_INDEX', 'total_assets', 'total_equity']
to_dta(P[SV].reset_index(drop=True), os.path.join(D, 'MSX_Stata_Panel.dta'))
print('Stata files written')
