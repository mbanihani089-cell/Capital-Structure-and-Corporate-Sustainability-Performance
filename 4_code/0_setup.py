# Step 0: copy the raw data files into work/ under the names the scripts expect
import os, shutil, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, '1_raw_data'); W = os.path.join(ROOT, 'work'); os.makedirs(W, exist_ok=True)
os.makedirs(os.path.join(ROOT, '5_output', 'latex_tables'), exist_ok=True)
m = {'financial_statements_firm_year.csv': 'panel_raw.csv', 'annual_report_text_codes.csv': 'newvars.csv',
     'prices_annual_reports.csv': 'prices.csv', 'dividends.csv': 'dividends_msx.csv', 'yearend_prices.csv': 'msx_yearend_prices.csv',
     'pre_ocr/financial_statements_before_ocr.csv': 'panel_raw_preOCR.csv', 'pre_ocr/annual_report_text_codes_before_ocr.csv': 'newvars_preOCR.csv'}
for a, b in m.items(): shutil.copy(os.path.join(R, a), os.path.join(W, b))
pd.read_csv(os.path.join(R, 'firm_list.csv')).to_csv(os.path.join(W, 'firms.psv'), sep='|', index=False)
print('work/ ready')
