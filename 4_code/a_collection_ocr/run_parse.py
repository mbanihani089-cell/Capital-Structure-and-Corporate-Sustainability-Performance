import glob,re,json,parse,pandas as pd
recs=[]
keys=sorted(set(re.match(r'txt/([A-Z]+)_(\d{4})_',f).groups() for f in glob.glob('txt/*')))
for sym,fy in keys:
    fy=int(fy); P={}
    for kind in ('BS','IS','CF'):
        rows=[]
        for f in sorted(glob.glob(f'txt/{sym}_{fy}_{kind}_p*')):
            r=parse.parse_page(f,fy)
            if r: rows+=r
        P[kind]=rows
    res=parse.pick(P['BS'],P['IS'],P['CF'],fy)
    for y,R in res.items():
        chk=parse.validate(R); R.update(symbol=sym,year=y,src_fy=fy,check=';'.join(chk)); recs.append(R)
df=pd.DataFrame(recs); df.to_csv('ocr_values.csv',index=False)
print(df[['symbol','year','total_assets','total_equity','total_liabilities','debt_st','debt_lt','lease_st','lease_lt','ndebt','revenue','net_profit','cfo','check']].to_string())
