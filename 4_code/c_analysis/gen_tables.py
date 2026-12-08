import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import pandas as pd, numpy as np
from scipy.stats import norm
R=pd.read_pickle(WORK+'final_tlta.pkl'); T=OUT+'latex_tables/'
st=lambda p:'^{***}' if p<.01 else '^{**}' if p<.05 else '^{*}' if p<.1 else ''
def c(b,se): p=2*(1-norm.cdf(abs(b/se))); return f'${b:.3f}{st(p)}$', f'({se:.3f})'
def wrap(cap,lab,colspec,body,note,head):
    return ('\\begin{table}[!htbp]\n\\centering\n\\caption{'+cap+'}\\label{'+lab+'}\n\\tablefont\\setlength{\\tabcolsep}{2pt}\n\\begin{adjustbox}{max width=\\textwidth}\n'
            '\\begin{tabular*}{\\textwidth}{@{\\extracolsep{\\fill}}'+colspec+'}\n\\toprule\n'+head+'\\midrule\n'+body+'\\bottomrule\n\\end{tabular*}\n\\end{adjustbox}\n\\tabnote{'+note+'}\n\\end{table}\n')
# T1 sample
fun=R['funnel']; b=''
for lab,firms,fy in fun:
    b+=f"{lab} & {'' if firms is None else int(firms)} & {'' if fy is None else int(fy)} \\\\\n"
dq=R['dq']; yrs=R['years']
b+='\\midrule\n\\multicolumn{3}{l}{\\textit{Panel B: source of the lagged financial statements}} \\\\\n'
for k,lab in [('M','MSX electronic filing (FY2019 onward)'),('A','Own filing, balanced and confirmed by next-year comparative'),('B','Own filing, balanced, no comparative available'),('C','Comparative column of the next-year filing'),('O','Optical character recognition of a scanned filing, identity verified')]:
    b+=f"{lab} & & {dq.get(k,0)} \\\\\n"
b+='\\midrule\n\\multicolumn{3}{l}{\\textit{Panel C: observations by year}} \\\\\n'
yl=list(yrs.items()); 
for i in range(0,len(yl),5):
    b+=' \\multicolumn{3}{l}{'+'; '.join(f'{y}: {n}' for y,n in yl[i:i+5])+'} \\\\\n'
open(T+'t1_sample.tex','w').write(wrap('Sample selection and data sources','tab:sample','p{11cm}rr',b,
 'Panel A traces the hand-collected sample from the MSX company list to the estimation sample. Firm counts are reported at each stage where they are defined; firm-years cover 2010 to 2025 (2010 provides lags only). Panel B classifies the 513 estimation observations by the source of their lagged financial statements. Panel C reports observations by year; 2019 and 2020 are thin because most FY2018 to FY2020 annual reports on msx.om are scanned images, from which the text-based measures cannot be scored.',
 '\\multicolumn{3}{l}{\\textit{Panel A: sample construction}} \\\\\n & Firms & Firm-years \\\\\n'))
# T2 definitions
defs=[('CSP','Corporate sustainability performance: disclosure score on the 30 MSX ESG metrics (E1--E10, S1--S11, G1--G9). Each metric scores 0 (absent), 1 (mentioned) or 2 (mentioned with a figure); CSP = total score / 60 $\\times$ 100.','Board report, MD\\&A, governance report'),
('GI','Green innovation: mean of eight 0/1 items for green product (eco-materials, green products, recyclability, renewable-energy products) and green process innovation (emission reduction, energy and water efficiency, waste treatment, cleaner production).','As CSP'),
('LEV','Total liabilities / total assets, year $t-1$.','Audited balance sheet'),
('DEBT','Interest-bearing debt (bank borrowings, bonds, sukuk, Islamic financing) plus lease liabilities / total assets, year $t-1$ (robustness).','Audited balance sheet and notes'),
('CRE\\_IND','1 if the firm belongs to a carbon-intensive MSX sub-sector (oil and gas, power and water, cement, petrochemicals, mining, chemicals, construction materials), 0 otherwise.','MSX classification'),
('CRE\\_TEXT','Climate-change attention: transition, physical and general climate keywords per 10,000 words, standardised.','Annual report text'),
('SIZE','Natural logarithm of total assets, $t-1$; ln(market capitalisation) in robustness.','Balance sheet; MSX prices'),
('ROA','Net profit / total assets, $t-1$.','Financial statements'),
('TANG','Property, plant and equipment / total assets, $t-1$.','Balance sheet'),
('LIQ','Current assets / current liabilities, $t-1$.','Balance sheet')]
b=''.join(f'{a} & {d} & {s} \\\\\n' for a,d,s in defs)
open(T+'t2_definitions.tex','w').write(wrap('Variable definitions','tab:defs','lp{10.5cm}p{3.5cm}',b,'All ratios are winsorised at the 1st and 99th percentiles of the 2010 to 2025 pooled sample. Keyword dictionaries for CSP, GI and CRE\\_TEXT are listed in the online data appendix.','Variable & Definition & Source \\\\\n'))
# T3 descriptives
nm={'CSP_TEXT':'CSP','GI_INDEX':'GI','L_TLTA':'LEV (TL/TA)','L_LEV':'DEBT','L_SIZE':'SIZE','L_ROA':'ROA','L_TANG':'TANG','L_LIQ':'LIQ','CRE_IND':'CRE\\_IND','L_CRE_TEXT_Z':'CRE\\_TEXT (z)'}
d=pd.read_pickle(WORK+'final2.pkl')['desc']; b=''
for k,r in d.iterrows(): b+=f"{nm[k]} & {int(r['count'])} & {r['mean']:.3f} & {r['std']:.3f} & {r['10%']:.3f} & {r['25%']:.3f} & {r['50%']:.3f} & {r['75%']:.3f} & {r['90%']:.3f} \\\\\n"
open(T+'t3_desc.tex','w').write(wrap('Descriptive statistics','tab:desc','lrrrrrrrr',b,'The sample contains 513 firm-years for 81 non-financial MSX firms, 2011 to 2025. Explanatory variables are measured at $t-1$. Variables are defined in Table~\\ref{tab:defs}. P10 and P90 are the 10th and 90th percentiles.','Variable & N & Mean & SD & P10 & P25 & Median & P75 & P90 \\\\\n'))
# T4 correlations
cr=R['corr']; keys=list(nm); b=''
for i,k in enumerate(keys):
    b+=f"({i+1}) {nm[k]} & "+' & '.join((f"{cr.loc[k,j]:.2f}" if jj<=i else '') for jj,j in enumerate(keys))+' \\\\\n'
open(T+'t4_corr.tex','w').write(wrap('Pearson correlations','tab:corr','l'+'r'*len(keys),b,'Pearson correlation coefficients for the estimation sample (N = 513). Absolute values above 0.09 are significant at the 5\\% level.',' & '+' & '.join(f'({i+1})' for i in range(len(keys)))+' \\\\\n'))
# T5 main + moderation
M=R['main']; MD=R['mod']
rows=[('L_TLTA','LEV$_{t-1}$'),('Lc','LEV$_{t-1}$ (centred)'),('LxC','LEV$_{t-1}$ $\\times$ CRE\\_IND'),('GI_INDEX','GI$_t$'),('GIc','GI$_t$ (centred)'),('GxC','GI$_t$ $\\times$ CRE\\_IND'),('L_SIZE','SIZE$_{t-1}$'),('L_ROA','ROA$_{t-1}$'),('L_TANG','TANG$_{t-1}$'),('L_LIQ','LIQ$_{t-1}$')]
cols=[M['total'],M['a'],M['b'],MD['a'],MD['b']]; b=''
for v,lab in rows:
    bb=[];ss=[]
    for r in cols:
        if v in r['b']: x,y=c(r['b'][v],r['se'][v]); bb.append(x); ss.append(y)
        else: bb.append(''); ss.append('')
    if any(bb): b+=lab+' & '+' & '.join(bb)+' \\\\\n & '+' & '.join(ss)+' \\\\\n'
b+='\\midrule\nFirm and year fixed effects & Yes & Yes & Yes & Yes & Yes \\\\\n'
b+='Observations & '+' & '.join(str(r['n']) for r in cols)+' \\\\\nFirms & '+' & '.join(str(r['firms']) for r in cols)+' \\\\\nWithin $R^2$ & '+' & '.join(f"{r['r2w']:.3f}" for r in cols)+' \\\\\n'
open(T+'t5_main.tex','w').write(wrap('Capital structure, green innovation and sustainability performance','tab:main','lccccc',b,'Columns (1) to (3) estimate Equations (1) to (3); columns (4) and (5) add the climate-exposure interactions of Equations (4) and (5). CRE\\_IND is time-invariant and is absorbed by the firm fixed effects. LEV and GI are mean-centred in columns (4) and (5). Standard errors clustered by firm are in parentheses. *, ** and *** denote significance at the 10\\%, 5\\% and 1\\% levels.',' & (1) & (2) & (3) & (4) & (5) \\\\\nDependent variable & CSP$_t$ & GI$_t$ & CSP$_t$ & GI$_t$ & CSP$_t$ \\\\\n'))
# T6 bootstrap
b=''
for n,e,lo,hi in R['boot']:
    sig='Yes' if (lo>0 or hi<0) else 'No'
    b+=f"{n} & {e:.3f} & [{lo:.3f}, {hi:.3f}] & {sig} \\\\\n"
open(T+'t6_mediation.tex','w').write(wrap('Mediation and moderated mediation','tab:med','lccc',b,f"Estimates come from Equations (1) to (5). Confidence intervals are percentile intervals from {R['B']:,} firm-cluster bootstrap resamples. The indirect effect is $a \\times b$; conditional indirect effects evaluate $a$ at CRE\\_IND = 0 and 1. The index of moderated mediation follows \\citet{{Hayes2015}}.",'Effect & Estimate & 95\\% CI & CI excludes zero \\\\\n'))
# T7 Mundlak
U=R['mund']; b=''
for v,lab in [('GI_INDEX','GI$_t$'),('L_TLTA','LEV$_{t-1}$ (within-firm)'),('m_L_TLTA','$\\overline{\\text{LEV}}_i$ (contextual)'),('L_SIZE','SIZE$_{t-1}$'),('L_ROA','ROA$_{t-1}$'),('L_TANG','TANG$_{t-1}$'),('L_LIQ','LIQ$_{t-1}$')]:
    bb=[];ss=[]
    for k in ['total','a','b']:
        if v in U[k]['params']: x,y=c(U[k]['params'][v],U[k]['bse'][v]); bb.append(x); ss.append(y)
        else: bb.append('');ss.append('')
    b+=lab+' & '+' & '.join(bb)+' \\\\\n & '+' & '.join(ss)+' \\\\\n'
bb=[];ss=[]
for k in ['total','a','b']: x,y=c(U[k]['btot'],U[k]['btot_se']); bb.append(x); ss.append(y)
b+='Between-firm effect (within + contextual) & '+' & '.join(bb)+' \\\\\n & '+' & '.join(ss)+' \\\\\n'
b+='\\midrule\nFirm means of controls & Yes & Yes & Yes \\\\\nSub-sector and year effects & Yes & Yes & Yes \\\\\nObservations & '+' & '.join(str(U[k]['n']) for k in ['total','a','b'])+' \\\\\n$R^2$ & '+' & '.join(f"{U[k]['r2']:.3f}" for k in ['total','a','b'])+' \\\\\n'
open(T+'t7_mundlak.tex','w').write(wrap('Within-firm and between-firm effects of leverage','tab:mundlak','lccc',b,'Correlated random effects (Mundlak) regressions that add the firm means of LEV and of each control to a pooled model with sub-sector and year effects. The within-firm coefficient equals the fixed-effects estimate; the between-firm effect is the sum of the within and contextual coefficients. Standard errors clustered by firm are in parentheses. *, ** and *** denote significance at the 10\\%, 5\\% and 1\\% levels.',' & (1) & (2) & (3) \\\\\nDependent variable & CSP$_t$ & GI$_t$ & CSP$_t$ \\\\\n'))
# T8 robustness
RB=R['rob']; b=''
base={'total':M['total'],'a':M['a'],'b':M['b'],'lev':'L_TLTA'}
for lab,v in [('Baseline (Table~\\ref{tab:main})',base)]+list(RB.items()):
    lev=v['lev']; cells=[]
    for e in ['total','a','b']: x,y=c(v[e]['b'][lev],v[e]['se'][lev]); cells.append(f'{x} {y}')
    x,y=c(v['b']['b']['GI_INDEX'],v['b']['se']['GI_INDEX']); cells.append(f'{x} {y}')
    b+=lab+' & '+' & '.join(cells)+f" & {v['total']['n']} \\\\\n"
open(T+'t8_robust.tex','w').write(wrap('Robustness tests','tab:robust','p{4.6cm}ccccc',b,'Each row re-estimates Equations (1) to (3) with firm and year fixed effects and firm-clustered standard errors (in parentheses). Columns report the leverage coefficient in each equation and the GI coefficient in Equation (3). *, ** and *** denote significance at the 10\\%, 5\\% and 1\\% levels.','Specification & LEV $\\rightarrow$ CSP & LEV $\\rightarrow$ GI & LEV $\\rightarrow$ CSP (direct) & GI $\\rightarrow$ CSP & N \\\\\n'))
# T9 GMM
G=R['gmm']; b=''
for v,lab in [('L_CSP','CSP$_{t-1}$'),('L2_CSP','CSP$_{t-2}$'),('L_GI','GI$_{t-1}$'),('L2_GI','GI$_{t-2}$'),('L_TLTA','LEV$_{t-1}$'),('GI_INDEX','GI$_t$')]:
    bb=[];ss=[]
    for k in ['total','a','b']:
        t=G[k][0]
        if v in t.index: x,y=c(t.loc[v,'Coefficient'],t.loc[v,'Std. error (Windmeijer)']); bb.append(x); ss.append(y)
        else: bb.append('');ss.append('')
    b+=lab+' & '+' & '.join(bb)+' \\\\\n & '+' & '.join(ss)+' \\\\\n'
b+='\\midrule\n'
for key,lab,f in [('obs','Observations','{}'),('groups','Firms','{}'),('instruments','Instruments','{}'),('pAR1','AR(1) $p$-value','{:.3f}'),('pAR2','AR(2) $p$-value','{:.3f}'),('pJ','Hansen $J$ $p$-value','{:.3f}')]:
    b+=lab+' & '+' & '.join(f.format(G[k][1][key]) for k in ['total','a','b'])+' \\\\\n'
open(T+'t9_gmm.tex','w').write(wrap('Dynamic panel estimates (system GMM)','tab:gmm','lccc',b,'Two-step system GMM \\citep{BlundellBond1998} with collapsed instruments and Windmeijer-corrected standard errors \\citep{Windmeijer2005} in parentheses. The dependent variable and GI are instrumented with their own lags 2 and 3; LEV$_{t-1}$ is treated as predetermined; controls (SIZE, ROA, TANG, LIQ) and year dummies instrument themselves and are not reported. *, ** and *** denote significance at the 10\\%, 5\\% and 1\\% levels.',' & (1) & (2) & (3) \\\\\nDependent variable & CSP$_t$ & GI$_t$ & CSP$_t$ \\\\\n'))
# print key numbers
for k in ['total','a','b']: print(k,{v:(round(M[k]['b'][v],3),round(M[k]['se'][v],3)) for v in M[k]['b']},M[k]['r2w'])
for k in ['a','b']: print('mod',k,{v:(round(MD[k]['b'][v],3),round(MD[k]['se'][v],3)) for v in MD[k]['b']})
print('mod hi',round(R['mod_hi']['b']['Lc'],3),round(R['mod_hi']['se']['Lc'],3))
for k in ['total','a','b']: print('mund',k,round(U[k]['params']['L_TLTA'],3),round(U[k]['params']['m_L_TLTA'],3),round(U[k]['btot'],3),round(U[k]['btot_p'],3))
print(d[['mean','std']].round(3))
print(cr.loc['L_TLTA'].round(2).to_dict())

# ---- T net effect
F2=pd.read_pickle(WORK+'final2.pkl'); SDW=0.189; MCSP=6.244
b=''; grp=None
NETROWS=[('All firms: net (total) effect',)+tuple(R['boot'][0][1:]),('All firms: direct effect',)+tuple(R['boot'][1][1:]),('All firms: indirect effect via GI',)+tuple(R['boot'][4][1:])]+F2['net'][3:]
for lab,e,lo,hi in NETROWS:
    g,k=lab.split(': ')
    if g!=grp:
        if grp: b+='\\midrule\n'
        b+='\\multicolumn{6}{l}{\\textit{'+{'All firms':'Panel A: all firms','Low-carbon':'Panel B: low-carbon industries (CRE\\_IND = 0)','Carbon-intensive':'Panel C: carbon-intensive industries (CRE\\_IND = 1)'}[g]+'}} \\\\\n'; grp=g; tot=e
    nm={'net (total) effect':'Net (total) effect','direct effect':'Direct effect','indirect effect via GI':'Indirect effect via GI','net effect':'Net (total) effect','indirect effect':'Indirect effect via GI'}[k]
    sig='Yes' if lo*hi>0 else 'No'
    b+=f"{nm} & ${e:.3f}$ & $[{lo:.3f},\\ {hi:.3f}]$ & {sig} & {100*e/tot:.0f}\\% & ${e*SDW:.2f}$ (${100*e*SDW/MCSP:.1f}$\\%) \\\\\n"
open(T+'t7_net.tex','w').write(wrap('Net effect of leverage on sustainability performance','tab:net','lccccc',b,
 f"The net (total) effect is the leverage coefficient in Equation (1) and equals the direct effect plus the indirect effect ($c' + a \\times b$). Panels B and C evaluate Equations (1) to (5) with an LEV $\\times$ CRE\\_IND term in every equation, so that the total, direct and indirect effects are all conditional on industry. Confidence intervals are percentile intervals from firm-cluster bootstrap resamples: the 2,000 resamples of Table~\\ref{{tab:med}} in Panel A and {F2['netB']:,} resamples in Panels B and C. The last column multiplies each effect by the within-firm standard deviation of LEV (0.189) and expresses it in CSP points and, in parentheses, as a percentage of mean CSP (6.24).",
 'Effect & Estimate & 95\\% CI & CI excl. zero & Share of net & One within-SD rise in LEV \\\\\n'))
# ---- T XAI
X=F2['xai']; NM={'L_TLTA':'LEV','GI_INDEX':'GI','L_SIZE':'SIZE','L_ROA':'ROA','L_TANG':'TANG','L_LIQ':'LIQ','CRE_IND':'CRE\\_IND','L_CRE_TEXT_Z':'CRE\\_TEXT'}
tags=['CSP (levels)','GI (levels)','CSP (within-firm)']
b='\\multicolumn{4}{l}{\\textit{Panel A: model fit}} \\\\\n'
b+='Observations & '+' & '.join(str(X[t]['n']) for t in tags)+' \\\\\n'
b+='Out-of-sample $R^2$ (firm-grouped 5-fold) & '+' & '.join(f"{X[t]['cv']:.3f}" for t in tags)+' \\\\\n'
b+='In-sample $R^2$ & '+' & '.join(f"{X[t]['ins']:.3f}" for t in tags)+' \\\\\n'
b+='\\midrule\n\\multicolumn{4}{l}{\\textit{Panel B: share of mean $|$SHAP$|$ (\\%) and rank}} \\\\\n'
for k in ['GI_INDEX','L_TLTA','L_SIZE','L_ROA','L_TANG','L_LIQ','CRE_IND','L_CRE_TEXT_Z']:
    cells=[]
    for t in tags:
        sh=X[t]['share']
        if k in sh.index: cells.append(f"{100*sh[k]:.1f} ({list(sh.index).index(k)+1})")
        else: cells.append('')
    b+=NM[k]+' & '+' & '.join(cells)+' \\\\\n'
b+='\\midrule\n\\multicolumn{4}{l}{\\textit{Panel C: how leverage moves the prediction}} \\\\\n'
b+='Slope of LEV SHAP value on LEV, all firms & '+' & '.join(f"{X[t]['slope']:.3f}" for t in tags)+' \\\\\n'
b+='Slope, low-carbon industries & '+' & '.join(f"{X[t]['slopes'][0]:.3f}" for t in tags)+' \\\\\n'
b+='Slope, carbon-intensive industries & '+' & '.join(f"{X[t]['slopes'][1]:.3f}" for t in tags)+' \\\\\n'
for band in ['<0.30','0.30-0.50','0.50-0.70','>0.70']:
    lab={'<0.30':'Mean LEV SHAP value, LEV below 0.30','0.30-0.50':'Mean LEV SHAP value, LEV 0.30 to 0.50','0.50-0.70':'Mean LEV SHAP value, LEV 0.50 to 0.70','>0.70':'Mean LEV SHAP value, LEV above 0.70'}[band]
    b+=lab+' & '+' & '.join(f"${X[t]['bands'][band]:.3f}$" for t in tags)+' \\\\\n'
open(T+'t11_xai.tex','w').write(wrap('Explainable machine learning: XGBoost with SHAP values','tab:xai','p{7cm}ccc',b,
 'Gradient-boosted trees (XGBoost; 400 trees, depth 3, learning rate 0.03) explained with exact tree SHAP values. Column (1) predicts CSP and column (2) GI from the levels of the variables; column (3) predicts CSP after removing firm and year means from every variable, the machine-learning analogue of the fixed-effects model (CRE\\_IND drops out). Out-of-sample $R^2$ comes from five folds that keep each firm in a single fold. In Panel B, ranks are in parentheses. In Panel C, slopes regress each observation\'s LEV SHAP value on its LEV (in column 3, on within-firm LEV) and are in units of the outcome per unit of LEV; band means are in units of the outcome and group observations by raw LEV.',
 ' & (1) & (2) & (3) \\\\\nOutcome & CSP & GI & CSP (within-firm) \\\\\n'))
