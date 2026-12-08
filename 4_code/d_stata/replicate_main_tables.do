* Convenience replication in Stata of the fixed-effects models in Table 5 (columns 1 to 3)
* The reference implementation is the Python code in 4_code/c_analysis (see README).
* Requires: reghdfe (ssc install reghdfe), ftools (ssc install ftools)
clear all
set more off
cd "..\..\2_analysis_data"          // adjust if run from another folder
use "MSX_Final_Analysis_Data_N513.dta", clear
encode symbol, gen(firm)
xtset firm year
global X "L_SIZE L_ROA L_TANG L_LIQ"
* (1) total effect of leverage on CSP
reghdfe CSP_TEXT L_TLTA $X, absorb(firm year) vce(cluster firm)
* (2) a-path: leverage on green innovation
reghdfe GI_INDEX L_TLTA $X, absorb(firm year) vce(cluster firm)
* (3) direct effect and b-path
reghdfe CSP_TEXT L_TLTA GI_INDEX $X, absorb(firm year) vce(cluster firm)
* (4) first-stage moderation by carbon-intensive industry (mean-centred leverage)
summarize L_TLTA, meanonly
gen Lc  = L_TLTA - r(mean)
gen LxC = Lc * CRE_IND
reghdfe GI_INDEX Lc LxC $X, absorb(firm year) vce(cluster firm)
* (5) second-stage moderation
summarize GI_INDEX, meanonly
gen GIc = GI_INDEX - r(mean)
gen GxC = GIc * CRE_IND
reghdfe CSP_TEXT Lc GIc GxC $X, absorb(firm year) vce(cluster firm)
