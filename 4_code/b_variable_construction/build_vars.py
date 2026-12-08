import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

O = WORK
fin = pd.read_csv(O + 'panel_raw.csv')
firms = pd.read_csv(O + 'firms.psv', sep='|')
nv = pd.read_csv(O + 'newvars.csv', dtype={'gi_flags': str, 'csp_flags': str})
for c in ['gi_flags', 'csp_flags']:
    nv[c] = nv[c].str.lstrip("'")

# ---------------- base: non-financial firms
nf_firms = firms[firms.sector.isin(['Industrial', 'Services'])]
d = nv.merge(fin, on=['symbol', 'year'], how='left').merge(nf_firms, on='symbol', how='inner')
d = d.sort_values(['symbol', 'year']).reset_index(drop=True)

# identity fills as in the main panel
m = d.total_liabilities.isna() & d.total_assets.notna() & d.total_equity.notna()
d.loc[m, 'total_liabilities'] = d.loc[m, 'total_assets'] - d.loc[m, 'total_equity']
m = d.total_equity.isna() & d.total_assets.notna() & d.total_liabilities.notna()
d.loc[m, 'total_equity'] = d.loc[m, 'total_assets'] - d.loc[m, 'total_liabilities']
TA = d.total_assets.where(d.total_assets > 0)
gap = (d.total_assets - d.total_liabilities - d.total_equity).abs() / d.total_assets.abs()
d['FLAG_BS'] = np.where(d.total_assets.notna() & (gap > 0.02), 1, 0)

def sdiv(a, b):
    return np.where(b.notna() & (b != 0) & a.notna(), a / b, np.nan)

# ---------------- capital structure
d['DEBT_TOTAL'] = d[['debt_st', 'debt_lt', 'lease_st', 'lease_lt']].sum(axis=1, min_count=1)
d['BORROW'] = d[['debt_st', 'debt_lt']].sum(axis=1, min_count=1)
d['LEV'] = sdiv(d.DEBT_TOTAL, TA)
d['LEV_EXL'] = sdiv(d.BORROW, TA)
d['LTD'] = sdiv(d[['debt_lt', 'lease_lt']].sum(axis=1, min_count=1), TA)
d['STD'] = sdiv(d[['debt_st', 'lease_st']].sum(axis=1, min_count=1), TA)
d['DE'] = sdiv(d.DEBT_TOTAL, d.total_equity.where(d.total_equity > 0))
d['TLTA'] = sdiv(d.total_liabilities, TA)
d['DEBT_MAT'] = sdiv(d[['debt_lt', 'lease_lt']].sum(axis=1, min_count=1), d.DEBT_TOTAL.where(d.DEBT_TOTAL > 0))

# ---------------- green innovation (mediator)
has_txt = d.txt_words.notna() & (d.txt_words > 800)
gi_items = ['GPD1', 'GPD2', 'GPD3', 'GPD4', 'GPC1', 'GPC2', 'GPC3', 'GPC4']
for i, g in enumerate(gi_items):
    d['GI_' + g] = np.where(has_txt, d.gi_flags.str[i].astype(float), np.nan)
d['GI_INDEX'] = d[['GI_' + g for g in gi_items]].mean(axis=1)
d['GI_PRODUCT'] = d[['GI_' + g for g in gi_items[:4]]].mean(axis=1)
d['GI_PROCESS'] = d[['GI_' + g for g in gi_items[4:]]].mean(axis=1)
d['GI_INTENSITY'] = np.where(has_txt, d.gi_hits / d.txt_words * 10000, np.nan)
d['LN_GI_INTENSITY'] = np.log1p(d.GI_INTENSITY)
d['ISO14001'] = np.where(has_txt, d.iso14001, np.nan)
d['CLIMATE_INV_TA'] = sdiv(d.climate_inv, TA) * 100   # % of assets

# ---------------- sustainability performance (DV)
metrics = ['E1','E2','E3','E4','E5','E6','E7','E8','E9','E10','S1','S2','S3','S4','S5','S6','S7','S8','S9','S10','S11','G1','G2','G3','G4','G5','G6','G7','G8','G9']
digits = d.csp_flags.fillna('')
sc = pd.DataFrame({m: np.where(has_txt, digits.str[i].replace('', np.nan).astype(float), np.nan) for i, m in enumerate(metrics)})
d['CSP_TEXT'] = sc.sum(axis=1, min_count=1) / 60 * 100
d['CSP_TEXT_E'] = sc[metrics[:10]].sum(axis=1, min_count=1) / 20 * 100
d['CSP_TEXT_S'] = sc[metrics[10:21]].sum(axis=1, min_count=1) / 22 * 100
d['CSP_TEXT_G'] = sc[metrics[21:]].sum(axis=1, min_count=1) / 18 * 100
d['CSP_TEXT_N'] = (sc > 0).sum(axis=1).where(has_txt)
d['CSP_MSX_E'] = d.esg_E; d['CSP_MSX_S'] = d.esg_S; d['CSP_MSX_G'] = d.esg_G
d['CSP_MSX'] = (d.esg_E * 10 + d.esg_S * 11 + d.esg_G * 9) / 30
d['CSP_MSX_N'] = d.esg_metrics

# ---------------- climate risk exposure (moderator)
HIGH = ['Oil and Gas', 'Energy', 'Cement', 'Petrochemicals', 'Mining', 'Chemicals', 'Construction Materials']
NARROW = ['Oil and Gas', 'Energy', 'Cement', 'Petrochemicals']
d['CRE_IND'] = d.sub_sector.isin(HIGH).astype(int)
d['CRE_IND_NARROW'] = d.sub_sector.isin(NARROW).astype(int)
d['CRE_TEXT'] = np.where(has_txt, (d.cre_trans + d.cre_phys + d.cre_gen) / d.txt_words * 10000, np.nan)
d['CRE_TRANS'] = np.where(has_txt, d.cre_trans / d.txt_words * 10000, np.nan)
d['CRE_PHYS'] = np.where(has_txt, d.cre_phys / d.txt_words * 10000, np.nan)
d['LN_CRE_TEXT'] = np.log1p(d.CRE_TEXT)
s12 = d[['scope1', 'scope2']].sum(axis=1, min_count=1)
d['CARBON_INT'] = sdiv(s12, d.revenue.where(d.revenue > 0) / 1e6)  # tCO2e per OMR million revenue
d['LN_CARBON_INT'] = np.log1p(d.CARBON_INT)
d['CRE_HIGH_CARBON'] = np.where(d.CARBON_INT.notna(), (d.CARBON_INT > d.groupby('year').CARBON_INT.transform('median')).astype(float), np.nan)

# ---------------- controls
d['SIZE'] = np.log(TA)
d['ROA'] = sdiv(d.net_profit, TA)
lagTA = d.groupby('symbol').total_assets.shift(1); lagTA[d.groupby('symbol').year.diff() != 1] = np.nan
lagRV = d.groupby('symbol').revenue.shift(1); lagRV[d.groupby('symbol').year.diff() != 1] = np.nan
d['GROWTH'] = sdiv(d.total_assets - lagTA, lagTA.where(lagTA > 0))
d['SALES_GROWTH'] = sdiv(d.revenue - lagRV, lagRV.where(lagRV > 0))
d['TANG'] = sdiv(d.ppe, TA)
d['LIQ'] = sdiv(d.current_assets, d.current_liabilities)
d['CFO_TA'] = sdiv(d.cfo, TA)
d['CAPEX_TA'] = sdiv(d.capex.abs(), TA)
d['BIG4'] = d.big4
d['WOMEN_BOARD'] = d.women_board.where((d.women_board >= 0) & (d.women_board <= 100))
d['BOARD_INDEP'] = d.indep_board.where((d.indep_board >= 0) & (d.indep_board <= 100))
d['CEO_CHAIR_SPLIT'] = d.ceo_chair_split.where(d.ceo_chair_split.isin([0, 1]))
for c in ['FLAG_BS']:
    pass
bad = d.FLAG_BS == 1
for c in ['LEV', 'LEV_EXL', 'LTD', 'STD', 'DE', 'TLTA', 'ROA', 'TANG', 'CFO_TA', 'CAPEX_TA']:
    d.loc[bad, c] = np.nan

d['SAMPLE_MAIN'] = ((d.year >= 2010) & d.LEV.notna() & d.CSP_TEXT.notna() & d.SIZE.notna()).astype(int)
d['SAMPLE_ESG'] = ((d.year >= 2023) & d.LEV.notna() & d.CSP_MSX.notna() & d.SIZE.notna()).astype(int)

ID = ['symbol', 'name', 'sector', 'sub_sector', 'status', 'year']
DV = ['CSP_TEXT', 'CSP_TEXT_E', 'CSP_TEXT_S', 'CSP_TEXT_G', 'CSP_TEXT_N', 'CSP_MSX', 'CSP_MSX_E', 'CSP_MSX_S', 'CSP_MSX_G', 'CSP_MSX_N']
IV = ['LEV', 'LEV_EXL', 'LTD', 'STD', 'DE', 'TLTA', 'DEBT_MAT']
MED = ['GI_INDEX', 'GI_PRODUCT', 'GI_PROCESS', 'GI_INTENSITY', 'LN_GI_INTENSITY', 'ISO14001', 'CLIMATE_INV_TA'] + ['GI_' + g for g in gi_items]
MOD = ['CRE_IND', 'CRE_IND_NARROW', 'CRE_TEXT', 'LN_CRE_TEXT', 'CRE_TRANS', 'CRE_PHYS', 'CARBON_INT', 'LN_CARBON_INT', 'CRE_HIGH_CARBON']
CTRL = ['SIZE', 'ROA', 'GROWTH', 'SALES_GROWTH', 'TANG', 'LIQ', 'CFO_TA', 'CAPEX_TA', 'BIG4', 'WOMEN_BOARD', 'BOARD_INDEP', 'CEO_CHAIR_SPLIT']
RAW = ['total_assets', 'total_liabilities', 'total_equity', 'revenue', 'net_profit', 'ppe', 'current_assets', 'current_liabilities', 'cfo', 'capex',
       'debt_st', 'debt_lt', 'lease_st', 'lease_lt', 'DEBT_TOTAL', 'debt_fy', 'txt_words', 'gi_hits', 'cre_trans', 'cre_phys', 'cre_gen',
       'scope1', 'scope2', 'scope3', 'energy_dir', 'energy_ind', 'water', 'climate_inv', 'women_staff', 'community_pct', 'injury_rate', 'auditor', 'data_quality']
FLAGS = ['SAMPLE_MAIN', 'SAMPLE_ESG', 'FLAG_BS']
data = d[ID + FLAGS + DV + IV + MED + MOD + CTRL + RAW + ['csp_flags', 'gi_flags']].copy()
data = data.rename(columns={'csp_flags': 'csp_item_scores_E1toG9', 'gi_flags': 'gi_item_flags_GPD1toGPC4'})

# ---------------- winsorized copy
WIN = ['LEV', 'LEV_EXL', 'LTD', 'STD', 'DE', 'TLTA', 'GI_INTENSITY', 'LN_GI_INTENSITY', 'CLIMATE_INV_TA', 'CRE_TEXT', 'LN_CRE_TEXT', 'CRE_TRANS', 'CRE_PHYS',
       'CARBON_INT', 'LN_CARBON_INT', 'ROA', 'GROWTH', 'SALES_GROWTH', 'TANG', 'LIQ', 'CFO_TA', 'CAPEX_TA']
wd = data.copy()
base = wd.year >= 2010
for c in WIN:
    lo, hi = wd.loc[base, c].quantile([0.01, 0.99])
    wd[c] = wd[c].clip(lo, hi)

# ---------------- descriptives & correlations (main sample, winsorized)
ms = wd[wd.SAMPLE_MAIN == 1]
KEYV = DV[:4] + ['CSP_MSX'] + IV + ['GI_INDEX', 'LN_GI_INTENSITY', 'ISO14001', 'CRE_IND', 'LN_CRE_TEXT', 'LN_CARBON_INT'] + CTRL
desc = ms[KEYV].describe(percentiles=[.25, .5, .75]).T.reset_index().rename(columns={'index': 'variable', '50%': 'median', '25%': 'p25', '75%': 'p75'})
CORV = ['CSP_TEXT', 'CSP_MSX', 'LEV', 'LTD', 'GI_INDEX', 'LN_GI_INTENSITY', 'CRE_IND', 'LN_CRE_TEXT', 'SIZE', 'ROA', 'GROWTH', 'TANG', 'LIQ', 'BIG4']
corr = ms[CORV].corr().round(3).reset_index().rename(columns={'index': 'variable'})
cov = data.groupby('year').agg(firms=('symbol', 'nunique'), main_sample=('SAMPLE_MAIN', 'sum'), esg_sample=('SAMPLE_ESG', 'sum'),
                               **{v: (v, 'count') for v in ['LEV', 'CSP_TEXT', 'CSP_MSX', 'GI_INDEX', 'CRE_TEXT', 'CARBON_INT', 'SIZE', 'ROA', 'BIG4', 'BOARD_INDEP']}).reset_index()
data.to_pickle(O + 'vars_data.pkl'); wd.to_pickle(O + 'vars_wd.pkl')
desc.to_pickle(O + 'vars_desc.pkl'); corr.to_pickle(O + 'vars_corr.pkl'); cov.to_pickle(O + 'vars_cov.pkl')
print(data.shape, data.symbol.nunique(), 'main', data.SAMPLE_MAIN.sum(), ms.symbol.nunique(), 'esg', data.SAMPLE_ESG.sum())
print(cov.to_string())
print(desc[['variable', 'count', 'mean', 'std', 'min', 'max']].round(3).to_string())
