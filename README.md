# Replication package

**Capital Structure and Corporate Sustainability Performance: The Mediating Role of Green Innovation and the Moderating Effect of Climate Risk Exposure. Evidence from the Muscat Stock Exchange, Oman**

**Authors of the manuscript:** Rafat Al Batayneh (College of Business, University of Buraimi, Oman), Ayman Al Shehab (College of Business, University of Buraimi, Oman), Mohammad Bani Hani (Independent Researcher, Amman, Jordan) and Saed Adnan Mustafa (College of Business, University of Buraimi, Oman).

**Data and code:** collected, constructed and maintained by Mohammad Bani Hani (ORCID 0009-0000-6943-1253), who owns this dataset and holds its copyright. Questions about the data and code: mbanihani089@gmail.com.

**Cite the dataset as:** Bani Hani, M. (2026). *Replication package: Capital structure and corporate sustainability performance, evidence from the Muscat Stock Exchange (Oman)* (Version 1.1) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25029673

This package contains the raw hand-collected data, the cleaned analysis datasets, variable definitions and coding dictionaries, and all code used to build the variables and produce every table and figure in the manuscript. Running the scripts in the order below on the raw files reproduces the analysis datasets exactly and Tables 1 to 11 identically.

## 1. Data sources

All data are public. They come from the website of the Muscat Stock Exchange (MSX), https://www.msx.om:

| Data | MSX source |
|---|---|
| Audited annual financial statements, fiscal years 2009 to 2025 | Company snapshot pages, "Financial Reports" (https://www.msx.om/snapshot.aspx?s=SYMBOL) |
| Annual reports (board of directors report, MD&A, corporate governance report) | Same pages; English versions |
| Year-end closing prices, volume and nominal value | MSX summary reports by security |
| Cash dividends | Company snapshot pages, "Dividends" |
| Company list, sector and sub-sector | MSX company directory (listed and delisted companies) |

No proprietary database is used. The original filings remain available on the MSX website and can be located with the ticker (`symbol`) and fiscal year in every data file.

## 2. Folder structure

```
1_raw_data/                     hand-collected firm-year data, as extracted from the MSX filings
  firm_list.csv                 143 MSX companies: ticker, name, sector, sub-sector, listing status
  financial_statements_firm_year.csv   balance sheet, income statement and cash-flow items (OMR), after OCR fills
  annual_report_text_codes.csv  item-level codes from the annual reports: 30 MSX ESG metric scores
                                (csp_flags, E1 to G9, each 0/1/2), 8 green innovation flags (gi_flags,
                                GPD1 to GPC4), climate keyword counts, word counts, debt items, auditor
  ocr_extracted_values.csv      values read by OCR from scanned statements (before validation)
  ocr_fill_log.csv              which firm-year fields were filled from OCR, and from which filing
  prices_annual_reports.csv     share prices reported in annual filings
  yearend_prices.csv            year-end close, volume, turnover and nominal value from MSX reports
  dividends.csv                 cash dividends (% of nominal value) by firm-year
  pre_ocr/                      the two firm-year files as they were before the OCR step
2_analysis_data/
  MSX_Final_Analysis_Data_N513.csv / .dta    estimation sample (513 firm-years, 81 firms, 2011 to 2025)
  MSX_Final_Analysis_Data_full_panel.csv     all 1,297 non-financial firm-years; IN_MAIN_SAMPLE flags the 513
  MSX_Final_Analysis_Data.xlsx               both datasets plus definitions and the sample funnel
  MSX_Stata_Panel.dta                        all firm-years with every variable used by the Stata do-file
3_documentation/
  variable_definitions.csv      definition and role of every variable in the analysis datasets
  text_coding_dictionaries.csv  keyword lists used to code the ESG metrics, green innovation items,
                                climate-risk terms, and the carbon-intensive sub-sector classification
  sample_construction.csv       sample funnel (Table 1)
  source_document_index.csv     for every firm-year: the MSX filing (ZIP) used, its download link, the narrative
                                files read for the text measures, their word count, and the statement source
4_code/
  a_collection_text/msx_text_coding.js   extracts the narrative report text and scores the ESG metrics,
                                green innovation items and climate terms (produces annual_report_text_codes.csv)
  0_setup.py                    copies the raw files into work/
  a_collection_ocr/             OCR and parsing of scanned statements (documentation of the collection step)
  b_variable_construction/      builds all variables and exports the analysis datasets
  c_analysis/                   estimation, bootstrap, GMM, XAI, tables and figures
  d_stata/replicate_all_tables.do   Stata replication of Tables 1 and 3 to 10
5_output/                       tables (LaTeX), figures and the estimation log as reported in the manuscript
```

## 3. How to reproduce the results

Requirements: Python 3.13 with the packages in `requirements.txt` (`pip install -r requirements.txt`). Run from the package's top folder:

```
python 4_code/0_setup.py
python 4_code/b_variable_construction/build_vars.py     # variables from statements and text codes
python 4_code/b_variable_construction/spec_prep.py      # lags, market leverage, standardised climate text
python 4_code/b_variable_construction/build5.py         # dividend, cash, turnover and other extended ratios
python 4_code/b_variable_construction/market_vars.py    # TL/TA, market capitalisation, MTB and their lags
python 4_code/b_variable_construction/export_dataset.py # writes 2_analysis_data/*.csv
cd 4_code/c_analysis
python final_tlta.py     # inputs for Tables 1, 2, 4 to 6 and 8 to 10: FE mediation, bootstrap (2,000), Mundlak, robustness, system GMM (about 2 minutes)
python final2.py         # Table 3 percentiles, Table 7 net effect by industry (1,000 bootstrap draws), Table 11 and Figures 2 and 3 (XGBoost and SHAP; about 1 minute)
python gen_tables.py     # writes all LaTeX tables to 5_output/latex_tables/
```

Intermediate files are written to `work/`. Random seeds are fixed in the code, so the bootstrap intervals and machine-learning results reproduce exactly.

### Stata

`4_code/d_stata/replicate_all_tables.do` reproduces Tables 1 and 3 to 10 in Stata (version 16 or later) from `2_analysis_data/MSX_Stata_Panel.dta`. It installs `estout` and `xtabond2` from SSC if they are missing, writes every table to `5_output/stata/Stata_Tables.xlsx` and CSV files, and keeps a log. Run it from the folder `4_code/d_stata`:

```
cd "4_code/d_stata"
do replicate_all_tables.do
```

After each table the log prints the value reported in the manuscript next to the Stata value for the key coefficients. The fixed-effects models use `areg` with firm effects absorbed, year dummies and firm-clustered standard errors; `areg` makes the same small-sample adjustment as the Python estimator, so coefficients and standard errors are identical. Bootstrap intervals (Tables 6 and 7) use Stata's own random draws, so their bounds can differ slightly from the Python bounds. System GMM (Table 10) uses `xtabond2`, whose first-step weighting matrix and Arellano-Bond tests are computed slightly differently from the Python implementation, so small differences are possible there too. Table 2 is text only, and Table 11 (XGBoost with SHAP values) is produced by `final2.py` because it has no standard Stata equivalent.

Optional scripts in `c_analysis` (`curve.py`, `select.py`, `dyn.py`) run the specification curve, BIC model selection and further dynamic specifications discussed in the robustness section; `engine.py` (two-way fixed-effects estimator with firm-clustered errors) and `sysgmm.py` (two-step system GMM with collapsed instruments and Windmeijer correction) are helper modules.

## 4. Data collection and cleaning

1. **Firms.** All 143 companies on the MSX company list, listed and delisted. The 37 companies in the MSX financial sector are excluded, leaving 106 non-financial firms.
2. **Financial statements.** For 2019 onwards, line items are taken from the MSX standard e-filing. For earlier years they are taken from the text layer of the filed PDF or Word statements. Scanned statements without a text layer are read by OCR (`a_collection_ocr/`): pages are rendered, read with Tesseract, values are assigned to columns by their x-position, and a firm-year is accepted only if total assets equal total liabilities plus equity within 0.5%. Unit errors (thousands versus units) are detected against the firm's median scale. `data_quality` records the source of each firm-year.
3. **Annual-report text.** For each firm-year, `4_code/a_collection_text/msx_text_coding.js` opens the audited annual filing on the MSX website, extracts the text of the narrative reports (board of directors or chairman's report, management discussion and analysis, corporate governance report; PDF and legacy Word files), and scores it against the dictionaries listed in `3_documentation/text_coding_dictionaries.csv`. Each of the 30 MSX ESG metrics scores 0 (absent), 1 (mentioned) or 2 (mentioned in a sentence that contains a figure, quantitative metrics only); each of the 8 green innovation items scores 0 or 1; climate terms are counted in three groups (transition, physical, general). The filing and the files read for every firm-year are listed in `3_documentation/source_document_index.csv`, and the resulting item-level codes are in `1_raw_data/annual_report_text_codes.csv`. Firm-years with 800 words of narrative text or fewer are treated as having no usable text.

   The script runs in a web browser on www.msx.om, because the filings are served by that site: open https://www.msx.om, paste the script into the browser's developer console, and call, for example, `await codeFiling('AACT', 2021, 'AACT_2021_Yearly_e.zip')`. Re-running it on a random sample of 30 firm-years from the estimation sample (15 before and 15 after 2019) reproduces the stored word counts, all green innovation flags, all ESG metric scores and all climate-term counts exactly (`5_output/text_coding_validation.csv`).
4. **Variables.** Ratios are winsorised at the 1st and 99th percentiles as stated in the code. Explanatory variables are lagged one year, using consecutive years only.
5. **Sample.** Firm-years from 2011 with sustainability, green innovation and climate measures and lagged leverage and controls; singleton firms are dropped (Table 1).

## 5. Notes

The OCR scripts in `a_collection_ocr/` document how values were read from scanned statements during collection. They read page images exported from the MSX website at that time, which are not redistributed here; their output is supplied in `1_raw_data/ocr_extracted_values.csv` and `ocr_fill_log.csv`, and the analysis does not need them to be re-run.
