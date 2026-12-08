# Step 4: market-value variables (year-end close, market capitalisation, MTB) and lagged TL/TA
import os, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
O = os.path.join(ROOT, 'work') + '/'
P = pd.read_pickle(O + 'panel5.pkl').sort_values(['symbol', 'year']).reset_index(drop=True)
P = P.drop(columns=[c for c in ['close', 'volume', 'turnover', 'nominal'] if c in P.columns])
y = pd.read_csv(O + 'msx_yearend_prices.csv')            # year-end close from MSX summary reports
P = P.merge(y[['symbol', 'year', 'close', 'volume', 'turnover', 'nominal']], on=['symbol', 'year'], how='left')
P['shares'] = P.share_capital / P.nominal                 # shares outstanding = share capital / nominal value
P['MCAP'] = P.close * P.shares                            # market capitalisation (OMR)
P['SIZE_MCAP'] = np.where(P.MCAP > 0, np.log(P.MCAP), np.nan)
mtb = pd.Series(np.where(P.total_equity > 0, P.MCAP / P.total_equity, np.nan))
lo, hi = mtb.quantile([.01, .99]); P['MTB'] = mtb.clip(lo, hi)   # winsorised at 1st/99th percentiles
# leverage = total liabilities / total assets, winsorised at the 1st/99th percentiles of fiscal years 2010 onwards
tlta = pd.Series(np.where(P.total_assets > 0, P.total_liabilities / P.total_assets, np.nan))
lo, hi = tlta[(P.year >= 2010).values].quantile([.01, .99]); P['TLTA'] = tlta.clip(lo, hi)
consec = P.groupby('symbol').year.diff() == 1
for v in ['TLTA', 'SIZE_MCAP', 'MTB']:
    P['L_' + v] = P.groupby('symbol')[v].shift(1).where(consec)  # one-year lag, consecutive years only
P.to_pickle(O + 'panel5.pkl')
print('market variables added:', P.MCAP.notna().sum(), 'firm-years with market cap')
