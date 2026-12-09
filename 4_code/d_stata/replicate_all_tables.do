/*==============================================================================
  Capital structure and corporate sustainability performance (MSX, Oman)
  Stata replication of Tables 1 and 3 to 10 of the manuscript.

  Input : 2_analysis_data/MSX_Stata_Panel.dta  (all 1,297 non-financial firm-years)
          1_raw_data/firm_list.csv              (MSX company list, for Table 1)
  Output: 5_output/stata/Stata_Tables.xlsx      (one sheet per table)
          5_output/stata/replicate_all_tables.log

  Requirements: Stata 16 or later; user-written commands estout and xtabond2
                (installed automatically from SSC below if missing).
  Run from the folder 4_code/d_stata, or change the global ROOT below.

  Table 2 (definitions) is text only. Table 11 (XGBoost and SHAP) has no
  standard Stata equivalent and is produced by 4_code/c_analysis/final2.py.

  Fixed-effects models use areg with firm fixed effects absorbed, year dummies
  and standard errors clustered by firm. areg counts the absorbed firm effects
  in its small-sample adjustment, which is the same adjustment as the Python
  estimator (4_code/c_analysis/engine.py), so coefficients and standard errors
  are identical. Firms with a single observation in a regression are dropped,
  as in the Python code.

  At the end of each table the do-file prints the value reported in the paper
  next to the Stata value for the key coefficients. Bootstrap confidence
  intervals use Stata's own random numbers, so their bounds differ slightly
  from the Python bounds (same estimator, different draws). System GMM uses
  xtabond2; its estimates can differ slightly from the Python implementation
  because the two programs compute the first-step weighting matrix and the
  Arellano-Bond tests in slightly different ways.
==============================================================================*/

version 16
clear all
set more off
capture set matsize 2000

global ROOT  "../.."
global DATA  "$ROOT/2_analysis_data"
global OUT   "$ROOT/5_output/stata"
capture mkdir "$OUT"
capture log close
log using "$OUT/replicate_all_tables.log", replace text

foreach p in estout xtabond2 {
    capture which `p'
    if _rc ssc install `p', replace
}

global XLS "$OUT/Stata_Tables.xlsx"
capture erase "$XLS"
global CTRL "L_SIZE L_ROA L_TANG L_LIQ"

*------------------------------------------------------------------------------
* Helper programs
*------------------------------------------------------------------------------
* feg: two-way fixed effects (firm absorbed, year dummies), firm-clustered SEs,
*      singleton firms dropped; adds the within R-squared as e(r2_within).
capture program drop feg
program define feg, eclass
    syntax varlist(min=2) [if] [, ID(varname)]
    if "`id'" == "" local id firm
    marksample touse
    tempvar n
    quietly bysort `id': egen `n' = total(`touse')
    quietly replace `touse' = 0 if `n' < 2
    gettoken y x : varlist
    quietly areg `y' i.year if `touse', absorb(`id')
    local rss0 = e(rss)
    areg `y' `x' i.year if `touse', absorb(`id') vce(cluster `id')
    estadd scalar r2_within = 1 - e(rss)/`rss0'
    estadd scalar firms = e(N_clust)
end

* check: prints the paper value next to the Stata value
capture program drop check
program define check
    args label paper stata
    local d = abs(`paper' - `stata')
    local flag = cond(`d' < 0.0015, "same", "DIFFERENT")
    display as text %-60s "`label'" as result "  paper " %9.3f `paper' "   Stata " %9.3f `stata' "   `flag'"
end

* linear-interpolation percentile (the definition used by pandas / Excel PERCENTILE.INC)
capture mata: mata drop qlin()
mata:
real scalar qlin(string scalar v, string scalar touse, real scalar p)
{
    real colvector x
    real scalar n, h, lo, hi
    x = sort(st_data(., v, touse), 1)
    x = select(x, x :< .)
    n = rows(x); h = (n - 1) * p + 1; lo = floor(h); hi = ceil(h)
    return(x[lo] + (h - lo) * (x[hi] - x[lo]))
}
end

*------------------------------------------------------------------------------
* Data and samples
*------------------------------------------------------------------------------
use "$DATA/MSX_Stata_Panel.dta", clear
encode symbol, gen(firm)
encode sub_sector, gen(subsec)
xtset firm year

* main estimation sample (513 firm-years, 81 firms)
gen byte s0 = year >= 2011 & !missing(CSP_TEXT, GI_INDEX, CRE_TEXT_Z, L_CRE_TEXT_Z, L_TLTA, L_SIZE, L_ROA, L_TANG, L_LIQ)
bysort firm: egen n_s0 = total(s0)
gen byte main = s0 & n_s0 > 1
count if main
assert r(N) == 513
assert main == IN_MAIN_SAMPLE

* negative book equity in t-1 (consecutive years only)
sort firm year
gen L_NEG = L.total_equity < 0 if !missing(L.firm)
replace L_NEG = 0 if !missing(L.firm) & missing(L.total_equity)

* source of the lagged statements (first letter of the data-quality code)
gen dq1 = substr(data_quality, 1, 1)
encode dq1, gen(dqn)
gen L_dqn = L.dqn
label values L_dqn dqn

* mean-centred interaction terms (centred on the estimation-sample means)
summarize L_TLTA if main, meanonly
gen Lc = L_TLTA - r(mean)
summarize GI_INDEX if main, meanonly
gen GIc = GI_INDEX - r(mean)
gen LxC = Lc * CRE_IND
gen GxC = GIc * CRE_IND

*==============================================================================
* TABLE 1. Sample selection
*==============================================================================
preserve
    import delimited "$ROOT/1_raw_data/firm_list.csv", clear varnames(1)
    count
    local n_list = r(N)
    count if sector == "Financial"
    local n_fin = r(N)
restore
count if inrange(year, 2010, 2025)
local fy_all = r(N)
count if inrange(year, 2010, 2025) & !missing(total_assets)
local fy_fs = r(N)
count if inrange(year, 2010, 2025) & !missing(total_assets, CSP_TEXT, GI_INDEX)
local fy_txt = r(N)
count if s0
local fy_s0 = r(N)
quietly levelsof firm if main
local firms_main : word count `r(levels)'

matrix T1 = (`n_list', . \ -`n_fin', . \ `n_list'-`n_fin', . \ ., `fy_all' \ ., `fy_fs' \ ., `fy_txt' \ ., `fy_s0' \ ., -(`fy_s0'-513) \ `firms_main', 513)
matrix colnames T1 = Firms Firm_years
matrix rownames T1 = "MSX_company_list" "Less_financial" "Non_financial" "Firm_years_2010_2025" "With_statements" "With_text" "With_lags_2011_2025" "Less_singletons" "Estimation_sample"
matrix list T1
putexcel set "$XLS", sheet("Table1_sample") replace
putexcel A1 = "Table 1. Sample selection"
putexcel A3 = matrix(T1), names
display _n "Panel B: source of the lagged statements"
tab L_dqn if main
display _n "Panel C: observations by year"
tab year if main
display _n "Firms by sector"
preserve
    keep if main
    bysort firm: keep if _n == 1
    tab sector
restore
check "Table 1: non-financial firms" 106 (`n_list'-`n_fin')
check "Table 1: firm-years 2010-2025" 1208 `fy_all'
check "Table 1: with statements" 984 `fy_fs'
check "Table 1: with text" 848 `fy_txt'
check "Table 1: with lags" 522 `fy_s0'

*==============================================================================
* TABLE 3. Descriptive statistics (P10 and P90 instead of min and max)
*==============================================================================
global DVARS "CSP_TEXT GI_INDEX L_TLTA L_LEV L_SIZE L_ROA L_TANG L_LIQ CRE_IND L_CRE_TEXT_Z"
local k : word count $DVARS
matrix T3 = J(`k', 8, .)
local i = 0
foreach v of global DVARS {
    local ++i
    quietly summarize `v' if main
    matrix T3[`i', 1] = r(N)
    matrix T3[`i', 2] = r(mean)
    matrix T3[`i', 3] = r(sd)
    local j = 4
    foreach p in 0.10 0.25 0.50 0.75 0.90 {
        mata: st_numscalar("q", qlin("`v'", "main", `p'))
        matrix T3[`i', `j'] = scalar(q)
        local ++j
    }
}
matrix colnames T3 = N Mean SD P10 P25 Median P75 P90
matrix rownames T3 = $DVARS
matrix list T3, format(%9.3f)
putexcel set "$XLS", sheet("Table3_descriptives") modify
putexcel A1 = "Table 3. Descriptive statistics"
putexcel A3 = matrix(T3), names nformat(0.000)
check "Table 3: mean CSP" 6.2443 T3[1,2]
check "Table 3: P90 LEV" 0.8451 T3[3,8]

*==============================================================================
* TABLE 4. Pearson correlations
*==============================================================================
quietly correlate $DVARS if main
matrix T4 = r(C)
matrix list T4, format(%5.2f)
putexcel set "$XLS", sheet("Table4_correlations") modify
putexcel A1 = "Table 4. Pearson correlations (N = 513)"
putexcel A3 = matrix(T4), names nformat(0.00)

*==============================================================================
* TABLE 5. Fixed-effects mediation and moderation models
*==============================================================================
eststo clear
eststo m1: feg CSP_TEXT L_TLTA $CTRL if main
check "Table 5 (1): LEV -> CSP (total effect)" -3.6738 _b[L_TLTA]
check "Table 5 (1): standard error" 1.1844 _se[L_TLTA]
eststo m2: feg GI_INDEX L_TLTA $CTRL if main
check "Table 5 (2): LEV -> GI (a-path)" -0.0563 _b[L_TLTA]
eststo m3: feg CSP_TEXT L_TLTA GI_INDEX $CTRL if main
check "Table 5 (3): LEV -> CSP (direct effect)" -2.9715 _b[L_TLTA]
check "Table 5 (3): GI -> CSP (b-path)" 12.4851 _b[GI_INDEX]
eststo m4: feg GI_INDEX Lc LxC $CTRL if main
check "Table 5 (4): LEV x CRE_IND -> GI" 0.0840 _b[LxC]
eststo m5: feg CSP_TEXT Lc GIc GxC $CTRL if main
check "Table 5 (5): GI x CRE_IND -> CSP" -6.1971 _b[GxC]
esttab m1 m2 m3 m4 m5, b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) keep(L_TLTA Lc LxC GI_INDEX GIc GxC $CTRL) ///
    stats(N firms r2_within, fmt(0 0 3) labels("Observations" "Firms" "Within R-squared")) ///
    mtitles("CSP" "GI" "CSP" "GI" "CSP") title("Table 5. Fixed-effects models")
esttab m1 m2 m3 m4 m5 using "$OUT/Table5_main.csv", replace b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) ///
    keep(L_TLTA Lc LxC GI_INDEX GIc GxC $CTRL) stats(N firms r2_within, fmt(0 0 3)) mtitles("CSP" "GI" "CSP" "GI" "CSP")

*==============================================================================
* TABLE 6. Bootstrap mediation and moderated mediation (2,000 firm-cluster draws)
*==============================================================================
capture program drop medboot
program define medboot, rclass
    syntax [, ID(varname)]
    if "`id'" == "" local id firm
    quietly {
        feg CSP_TEXT L_TLTA $CTRL, id(`id')
        scalar t_ = _b[L_TLTA]
        feg GI_INDEX L_TLTA $CTRL, id(`id')
        scalar a_ = _b[L_TLTA]
        feg CSP_TEXT L_TLTA GI_INDEX $CTRL, id(`id')
        scalar c_ = _b[L_TLTA]
        scalar b_ = _b[GI_INDEX]
        feg GI_INDEX Lc LxC $CTRL, id(`id')
        scalar a0 = _b[Lc]
        scalar a1 = _b[LxC]
        feg CSP_TEXT Lc GIc GxC $CTRL, id(`id')
        scalar b1 = _b[GxC]
    }
    return scalar total    = scalar(t_)
    return scalar direct   = scalar(c_)
    return scalar a_path   = scalar(a_)
    return scalar b_path   = scalar(b_)
    return scalar indirect = scalar(a_) * scalar(b_)
    return scalar ind_low  = scalar(a0) * scalar(b_)
    return scalar ind_high = (scalar(a0) + scalar(a1)) * scalar(b_)
    return scalar imm_1    = scalar(a1) * scalar(b_)
    return scalar imm_2    = scalar(a_) * scalar(b1)
end

preserve
    keep if main
    medboot
    check "Table 6: indirect effect" -0.7023 r(indirect)
    check "Table 6: indirect effect, low-carbon" -1.1395 r(ind_low)
    check "Table 6: index of moderated mediation (first stage)" 1.0491 r(imm_1)
    bootstrap total=r(total) direct=r(direct) a_path=r(a_path) b_path=r(b_path) indirect=r(indirect) ///
        ind_low=r(ind_low) ind_high=r(ind_high) imm_1=r(imm_1) imm_2=r(imm_2), ///
        reps(2000) seed(11) cluster(firm) idcluster(bid) nodots: medboot, id(bid)
    estat bootstrap, percentile
    matrix T6 = (e(b) \ e(ci_percentile))'
    matrix colnames T6 = Estimate CI_lower CI_upper
    matrix list T6, format(%9.3f)
restore
putexcel set "$XLS", sheet("Table6_mediation") modify
putexcel A1 = "Table 6. Bootstrap mediation (2,000 firm-cluster resamples, 95% percentile intervals)"
putexcel A3 = matrix(T6), names nformat(0.000)

*==============================================================================
* TABLE 7. Net effect of leverage, by industry (1,000 firm-cluster draws)
*==============================================================================
capture program drop netboot
program define netboot, rclass
    syntax [, ID(varname)]
    if "`id'" == "" local id firm
    quietly {
        feg CSP_TEXT Lc LxC $CTRL, id(`id')
        scalar t0 = _b[Lc]
        scalar t1 = _b[LxC]
        feg GI_INDEX Lc LxC $CTRL, id(`id')
        scalar a0 = _b[Lc]
        scalar a1 = _b[LxC]
        feg CSP_TEXT Lc LxC GI_INDEX $CTRL, id(`id')
        scalar d0 = _b[Lc]
        scalar d1 = _b[LxC]
        scalar bb = _b[GI_INDEX]
    }
    return scalar low_net      = scalar(t0)
    return scalar low_direct   = scalar(d0)
    return scalar low_indirect = scalar(a0) * scalar(bb)
    return scalar hi_net       = scalar(t0) + scalar(t1)
    return scalar hi_direct    = scalar(d0) + scalar(d1)
    return scalar hi_indirect  = (scalar(a0) + scalar(a1)) * scalar(bb)
end

preserve
    keep if main
    netboot
    check "Table 7: low-carbon net effect" -4.0119 r(low_net)
    check "Table 7: carbon-intensive net effect" -3.2006 r(hi_net)
    bootstrap low_net=r(low_net) low_direct=r(low_direct) low_indirect=r(low_indirect) ///
        hi_net=r(hi_net) hi_direct=r(hi_direct) hi_indirect=r(hi_indirect), ///
        reps(1000) seed(5) cluster(firm) idcluster(bid) nodots: netboot, id(bid)
    estat bootstrap, percentile
    matrix T7 = (e(b) \ e(ci_percentile))'
    matrix colnames T7 = Estimate CI_lower CI_upper
    matrix list T7, format(%9.3f)
restore
putexcel set "$XLS", sheet("Table7_net_effect") modify
putexcel A1 = "Table 7. Net effect by industry (Panel A, all firms, is Table 6 rows total, direct, indirect)"
putexcel A3 = matrix(T7), names nformat(0.000)

*==============================================================================
* TABLE 8. Within-firm and between-firm effects (Mundlak correlated random effects)
*==============================================================================
foreach v in L_TLTA $CTRL {
    bysort firm: egen m_`v' = mean(cond(main, `v', .))
}
eststo clear
regress CSP_TEXT L_TLTA $CTRL m_L_TLTA m_L_SIZE m_L_ROA m_L_TANG m_L_LIQ i.subsec i.year if main, vce(cluster firm)
lincom L_TLTA + m_L_TLTA
estadd scalar between = r(estimate)
estadd scalar between_se = r(se)
eststo k1
check "Table 8 (1): within effect" -3.4799 _b[L_TLTA]
check "Table 8 (1): between effect" 3.0001 e(between)
regress GI_INDEX L_TLTA $CTRL m_L_TLTA m_L_SIZE m_L_ROA m_L_TANG m_L_LIQ i.subsec i.year if main, vce(cluster firm)
lincom L_TLTA + m_L_TLTA
estadd scalar between = r(estimate)
estadd scalar between_se = r(se)
eststo k2
check "Table 8 (2): within effect" -0.0529 _b[L_TLTA]
regress CSP_TEXT GI_INDEX L_TLTA $CTRL m_L_TLTA m_L_SIZE m_L_ROA m_L_TANG m_L_LIQ i.subsec i.year if main, vce(cluster firm)
lincom L_TLTA + m_L_TLTA
estadd scalar between = r(estimate)
estadd scalar between_se = r(se)
eststo k3
check "Table 8 (3): within effect" -2.6867 _b[L_TLTA]
check "Table 8 (3): between effect" 2.1032 e(between)
esttab k1 k2 k3, b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) keep(L_TLTA GI_INDEX m_L_TLTA $CTRL) ///
    stats(between between_se N r2, fmt(3 3 0 3) labels("Between effect (LEV + mean LEV)" "  s.e." "Observations" "R-squared")) ///
    mtitles("CSP" "GI" "CSP") title("Table 8. Mundlak within and between effects")
esttab k1 k2 k3 using "$OUT/Table8_mundlak.csv", replace b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) ///
    keep(L_TLTA GI_INDEX m_L_TLTA $CTRL) stats(between between_se N r2, fmt(3 3 0 3)) mtitles("CSP" "GI" "CSP")

*==============================================================================
* TABLE 9. Robustness: leverage coefficient in the total, a-path and direct models
*==============================================================================
* same-year sample
gen byte sy0 = year >= 2010 & !missing(CSP_TEXT, GI_INDEX, CRE_TEXT_Z, TLTA, SIZE, ROA, TANG, LIQ)
bysort firm: egen n_sy = total(sy0)
gen byte sy = sy0 & n_sy > 1
gen byte ext = main & !missing(L_DIV_PAYER, L_DIV_TA, L_GROWTH, L_SALES_GROWTH, L_CFO_TA, L_ASSET_TURN, L_NPM)

matrix T9 = J(6, 8, .)
matrix colnames T9 = Total_b Total_se a_b a_se Direct_b Direct_se GI_b N
matrix rownames T9 = Debt_TA No_neg_equity Market_cap_size Extended_controls Same_year Pre_2020
local r = 0
foreach spec in 1 2 3 4 5 6 {
    local ++r
    if `spec' == 1 {
        local lev L_LEV
        local cc  $CTRL
        local cond main
    }
    if `spec' == 2 {
        local lev L_TLTA
        local cc  $CTRL
        local cond main & L_NEG != 1
    }
    if `spec' == 3 {
        local lev L_TLTA
        local cc  L_SIZE_MCAP L_ROA L_TANG L_LIQ
        local cond main & !missing(L_SIZE_MCAP)
    }
    if `spec' == 4 {
        local lev L_TLTA
        local cc  $CTRL L_DIV_PAYER L_DIV_TA L_GROWTH L_SALES_GROWTH L_CFO_TA L_ASSET_TURN L_NPM
        local cond ext
    }
    if `spec' == 5 {
        local lev TLTA
        local cc  SIZE ROA TANG LIQ
        local cond sy
    }
    if `spec' == 6 {
        local lev L_TLTA
        local cc  $CTRL
        local cond main & year <= 2019
    }
    quietly feg CSP_TEXT `lev' `cc' if `cond'
    matrix T9[`r', 1] = _b[`lev']
    matrix T9[`r', 2] = _se[`lev']
    matrix T9[`r', 8] = e(N)
    quietly feg GI_INDEX `lev' `cc' if `cond'
    matrix T9[`r', 3] = _b[`lev']
    matrix T9[`r', 4] = _se[`lev']
    quietly feg CSP_TEXT `lev' GI_INDEX `cc' if `cond'
    matrix T9[`r', 5] = _b[`lev']
    matrix T9[`r', 6] = _se[`lev']
    matrix T9[`r', 7] = _b[GI_INDEX]
}
matrix list T9, format(%9.3f)
putexcel set "$XLS", sheet("Table9_robustness") modify
putexcel A1 = "Table 9. Robustness: leverage coefficient (total, a-path, direct), GI coefficient and N"
putexcel A3 = matrix(T9), names nformat(0.000)
check "Table 9: debt / TA, total effect" -2.6204 T9[1,1]
check "Table 9: excluding negative equity, total effect" -2.5949 T9[2,1]
check "Table 9: excluding negative equity, N" 490 T9[2,8]
check "Table 9: market-cap size, total effect" -4.0402 T9[3,1]
check "Table 9: extended controls, total effect" -4.4383 T9[4,1]
check "Table 9: extended controls, N" 430 T9[4,8]
check "Table 9: same-year, total effect" -3.1039 T9[5,1]
check "Table 9: same-year, N" 619 T9[5,8]
check "Table 9: pre-2020, total effect" 1.0223 T9[6,1]

*==============================================================================
* TABLE 10. System GMM (two-step, collapsed instruments, Windmeijer-corrected SEs)
*==============================================================================
* lags of the outcomes (consecutive years only, as in the Python code)
sort firm year
xtset firm year
gen L_CSP  = L_CSP_TEXT
gen L_GI   = L_GI_INDEX
gen L2_CSP = L2.CSP_TEXT if !missing(L.firm)
gen L2_GI  = L2.GI_INDEX if !missing(L.firm)
forvalues y = 2012/2025 {
    gen byte d`y' = year == `y'
}
preserve
    keep if year >= 2010
    xtset firm year
    eststo clear
    eststo g1: xtabond2 CSP_TEXT L_CSP L_TLTA $CTRL L2_CSP d2012-d2025, ///
        gmm(CSP_TEXT, lag(2 3) collapse) gmm(L_TLTA, lag(1 2) collapse) ///
        iv($CTRL L2_CSP d2012-d2025) twostep robust h(2)
    check "Table 10 (1): LEV -> CSP" 0.1879 _b[L_TLTA]
    eststo g2: xtabond2 GI_INDEX L_GI L_TLTA $CTRL L2_GI d2012-d2025, ///
        gmm(GI_INDEX, lag(2 3) collapse) gmm(L_TLTA, lag(1 2) collapse) ///
        iv($CTRL L2_GI d2012-d2025) twostep robust h(2)
    check "Table 10 (2): LEV -> GI" 0.0225 _b[L_TLTA]
    eststo g3: xtabond2 CSP_TEXT L_CSP GI_INDEX L_TLTA $CTRL L2_CSP d2012-d2025, ///
        gmm(CSP_TEXT, lag(2 3) collapse) gmm(GI_INDEX, lag(2 3) collapse) gmm(L_TLTA, lag(1 2) collapse) ///
        iv($CTRL L2_CSP d2012-d2025) twostep robust h(2)
    check "Table 10 (3): LEV -> CSP" -0.0209 _b[L_TLTA]
    check "Table 10 (3): GI -> CSP" 8.3260 _b[GI_INDEX]
    esttab g1 g2 g3, b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) keep(L_CSP L_GI L2_CSP L2_GI GI_INDEX L_TLTA $CTRL) ///
        stats(N N_g j ar2p hansenp, fmt(0 0 0 3 3) labels("Observations" "Firms" "Instruments" "AR(2) p-value" "Hansen p-value")) ///
        mtitles("CSP" "GI" "CSP") title("Table 10. System GMM")
    esttab g1 g2 g3 using "$OUT/Table10_gmm.csv", replace b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) ///
        keep(L_CSP L_GI L2_CSP L2_GI GI_INDEX L_TLTA $CTRL) stats(N N_g j ar2p hansenp, fmt(0 0 0 3 3)) mtitles("CSP" "GI" "CSP")
restore

display _n "Done. Tables are in $XLS and the CSV files in $OUT."
log close
