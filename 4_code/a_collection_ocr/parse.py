import re,glob,os,io,json
import pandas as pd, numpy as np
FIX=str.maketrans({'O':'0','o':'0','l':'1','I':'1','S':'5','B':'8','€':'','$':'5'})
def num(t):
    s=t.strip().strip('“”"\'«»‘’~_|:;!*^`')
    if s in ('-','—','–','--','_','=','.'): return 0.0
    neg=s.startswith('(') or s.endswith(')')
    s=s.strip('()[]{}').rstrip('.,')
    if not re.fullmatch(r'[\dOolISB,\.]+',s) or not re.search(r'\d',s): return None
    s=s.translate(FIX)
    if s.count('.')>1 or (s.count('.')==1 and len(s.split('.')[1])==3 and ',' not in s and not s.startswith('0')): s=s.replace('.',',')
    if not re.fullmatch(r'\d{1,3}(,\d{3})*(\.\d+)?|\d+(\.\d+)?',s): 
        s2=s.replace(',','')
        if not re.fullmatch(r'\d+(\.\d+)?',s2): return None
        s=s2
    v=float(s.replace(',',''))
    return -v if neg else v
YR=re.compile(r'^\(?(19|20)\d\d\)?[,.]?$')
def rows_tsv(fn):
    d=pd.read_csv(fn,sep='\t',quoting=3,dtype={'text':str}).dropna(subset=['text'])
    d=d[d.text.str.strip()!='']
    d['r']=d.left+d.width
    lines=[g.sort_values('left') for _,g in d.groupby(['block_num','par_num','line_num'])]
    lines.sort(key=lambda g:g.top.median())
    out=[]
    for g in lines:
        ws=[(w.text,w.left,w.r) for w in g.itertuples()]
        m=[]
        for w in ws:
            if m and re.fullmatch(r'\(?[\d,\.]+',m[-1][0]) and re.fullmatch(r'[\d,\.]+\)?',w[0]) and (INC.match(m[-1][0]) or re.fullmatch(r'\(?\d{1,3}([\.,]\d{3})*[\.,]?\d{0,2}',m[-1][0]) and re.fullmatch(r'\d{3}\)?',w[0]) and w[1]-m[-1][2]<25):
                m[-1]=(m[-1][0]+w[0],m[-1][1],w[2])
            else: m.append(w)
        out.append(m)
    return out
INC=re.compile(r'^\(?\d{1,3}(,\d{3})*,\d{0,2}$|^\(?\d{1,3}(,\d{3})*,$')
def mergefrag(ws):
    out=[]; i=0
    while i<len(ws):
        w=ws[i]
        if re.fullmatch(r'\(?[\d,\.]*\)?',w) and re.search(r'\d|\(',w):
            acc=w; j=i+1
            while j<len(ws):
                nx=ws[j]
                if not re.fullmatch(r'[\d,\.\)]+',nx): break
                if INC.match(acc) or acc.endswith(',') or nx.startswith(',') or (acc.startswith('(') and not acc.endswith(')')) or (acc=='(' ):
                    acc+=nx; j+=1
                else: break
            out.append(acc); i=j
        else: out.append(w); i+=1
    return out
def rows_txt(fn):
    out=[]
    for ln in open(fn).read().splitlines():
        ln=re.sub(r'\b(20[0-2])\s(\d)\b',r'\1\2',ln); ws=mergefrag(ln.replace('( ','(').split()); x=0; r=[]
        for w in ws: r.append((w,x,x+len(w))); x+=len(w)+1
        out.append(r)
    return out
def parse_page(fn,fy):
    rows=rows_tsv(fn) if fn.endswith('.tsv') else rows_txt(fn)
    # header: line with >=2 year tokens
    cols=None
    for r in rows[:25]:
        ys=[(int(re.sub(r'\D','',w)),x,rr) for w,x,rr in r if YR.match(w)]
        if len(ys)>=2 and sum(y in (fy,fy-1,fy+1) for y,_,_ in ys)>=1:
            pres={y for y,_,_ in ys}
            ys=[((fy if fy not in pres else fy-1) if y not in (fy-2,fy-1,fy,fy+1) else y,a,b) for y,a,b in ys]
            cols=ys; break
    if cols is None and fn.endswith('.tsv'):
        R=[]
        for r in rows:
            nn=[rr for w,x,rr in r if num(w) is not None and re.search(r'\d{3}',w)]
            if len(nn)>=2: R+=nn
        if len(R)>=10:
            R=sorted(R); cl=[[R[0]]]
            for v in R[1:]:
                if v-cl[-1][-1]<40: cl[-1].append(v)
                else: cl.append([v])
            cl=[c for c in cl if len(c)>=5]
            cen=[int(np.median(c)) for c in cl]
            if len(cen)==2: cols=[(fy,0,cen[0]),(fy-1,0,cen[1])]
            elif len(cen)==4: cols=[(fy,0,cen[0]),(fy,0,cen[1]),(fy-1,0,cen[2]),(fy-1,0,cen[3])]
    if cols is None: return None
    istext=fn.endswith('.txt')
    head=' '.join(w for r in rows[:15] for w,_,_ in r)
    mult=1000 if re.search(r"(RO|R\.O\.?|OMR|Rial|RO\.)\s*'?\(?['’]?000|'000|’000|\(000\)|000s|thousands",head,re.I) else 1
    out=[]
    for r in rows:
        # merge split numeric tokens like '28,' '769,964'
        m=[]
        r=[w for w in r if re.search(r'[A-Za-z0-9]',w[0]) or w[0].strip() in ('-','—','–')]
        for w in r:
            if m and m[-1][0].endswith(',') and re.match(r'^\d{3}',w[0]): m[-1]=(m[-1][0]+w[0],m[-1][1],w[2])
            else: m.append(w)
        nums=[(num(w),x,rr) for w,x,rr in m]
        # label = words before the first numeric run that ends the line
        k=len(m)
        while k>0 and (nums[k-1][0] is not None or m[k-1][0] in ('RO','R.O','RO.')): k-=1
        lab=' '.join(w for w,_,_ in m[:k]); lab=re.sub(r'\s+\d{1,2}(\([a-z]\))?$','',lab).strip()
        vals=[v for v in nums[k:] if v[0] is not None]
        if not vals: out.append((lab,{})); continue
        res={}
        if istext:
            yl=[c[0] for c in cols]; vv=[v[0] for v in vals]
            if len(vv)>len(yl): vv=vv[-len(yl):]
            if len(vv)==len(yl):
                for y,v in zip(yl,vv): res.setdefault(y,v*mult)
        else:
            W=max(c[2] for c in cols)
            for v,x,rr in vals:
                dist=[abs(rr-c[2]) for c in cols]; j=int(np.argmin(dist))
                if dist[j]<0.09*W:
                    y=cols[j][0]
                    first=[i for i,c in enumerate(cols) if c[0]==y][0]
                    if j==first and y not in res: res[y]=v*mult
        out.append((lab,res))
    return out

L=lambda s:re.sub(r'[^a-z&]','',s.lower())
_re_search=re.search
def SR(p,l,*a): return _re_search(p.replace(' ','').replace("'?",'').replace(',?','').replace('-',''),l)
def pick(pages_bs,pages_is,pages_cf,fy):
    res={}
    for y in (fy,fy-1):
        R={}; sec=None; debt_st=0; debt_lt=0; lst=0; llt=0; nd=0
        for lab,v in pages_bs:
            l=L(lab)
            if SR(r'non.?current (l|h|ll)[il]ab|long.?term (l|h)[il]ab',l) and not v: sec='lt'
            elif SR(r'current (l|h|ll)[il]ab',l) and not v: sec='st'
            elif SR(r'^(equity|capital and reserves|shareholders)',l) and not v: sec='eq'
            if y not in v: continue
            x=v[y]
            def put(k):
                if k not in R: R[k]=x
            if SR(r'^totalassets$',l): put('total_assets')
            elif SR(r'^total (equity and|liabilities and|equity &|shareholders.? funds and|shareholders.? equity and)',l): put('TEL')
            elif SR(r'^total non.?current assets',l): put('NCA')
            elif SR(r'^total current assets',l): put('current_assets')
            elif SR(r'^total non.?current (l|h|ll)[il]ab',l): put('noncurrent_liabilities')
            elif SR(r'^total current (l|h|ll)[il]ab',l): put('current_liabilities')
            elif SR(r'^total(l|ll|h)[il]?[ae]?bilities$',l): put('total_liabilities')
            elif SR(r"^(total (shareholders'?|share ?holders'?|stockholders'?)? ?(equity|funds)|total capital and reserves|net assets$)",l) and 'liab' not in l: put('total_equity')
            elif SR(r'^property,? plant',l): put('ppe')
            elif SR(r'^share capital',l): put('share_capital')
            elif SR(r'(cash and (bank|cash)|bank balances and cash|cash at bank)',l) and sec is None: put('cash_bs')
            if sec in ('st','lt') and not l.startswith('total'):
                isl=SR(r'lease',l)
                isd=SR(r'l.an|borrow|overdraft|murabah|sukuk|bond|islamic financ|term financ|credit facilit|notes payable|short.?term financ|bank financ|ijara|tawarruq|wakala|musharak|financing',l) and not SR(r'receiv|advance|lease|investment|deferred|cost|interest payable|derivative|swap|related part(y|ies)$',l)
                st = 'st' if (SR(r'current portion|current maturit',l) and not SR(r'non.?current',l)) else ('lt' if SR(r'non.?current',l) else sec)
                if isl:
                    if st=='st': lst+=x
                    else: llt+=x
                elif isd:
                    nd+=1
                    if st=='st': debt_st+=x
                    else: debt_lt+=x
        R['debt_st']=debt_st; R['debt_lt']=debt_lt; R['lease_st']=lst; R['lease_lt']=llt; R['ndebt']=nd
        for lab,v in pages_is:
            l=L(lab)
            if y not in v: continue
            x=v[y]
            if 'revenue' not in R and SR(r'^(revenue|sales|turnover|net sales|operating revenue|contract revenue|income from operations|total revenue|revenues)',l) and not SR(r'cost',l): R['revenue']=x
            if 'net_profit' not in R and SR(r'(profit|loss|income|earnings).*(for the (year|period)|after (income )?tax)|^net (profit|loss|income)',l) and not SR(r'before|other comprehensive|attributable|per share|^total comprehensive income',l): R['net_profit']=x
        for lab,v in pages_cf:
            l=L(lab)
            if y not in v: continue
            x=v[y]
            if 'cfo' not in R and SR(r'net cash.*operating|operating activities',l) and SR(r'net|generated|used',l) and abs(x)>0: R['cfo']=x
            if 'capex' not in R and SR(r'(purchase|acquisition|addition)s? (of|to) (property|plant|fixed)|capital expenditure|capital work',l): R['capex']=x
        res[y]=R
    return res
def validate(R):
    TE=R.get('total_equity'); TL=R.get('total_liabilities')
    if R.get('total_assets') is None and R.get('TEL') is not None and TE is not None and TL is not None and abs(TE+TL-R['TEL'])<=0.005*abs(R['TEL']): R['total_assets']=R['TEL']
    if R.get('total_assets') is None and R.get('NCA') is not None and R.get('current_assets') is not None:
        S=R['NCA']+R['current_assets']
        tgt=[R.get('TEL')]+([TE+TL] if TE is not None and TL is not None else [])
        if any(t is not None and abs(S-t)<=0.005*abs(S) for t in tgt): R['total_assets']=S
    TA=R.get('total_assets')
    if TL is None and R.get('noncurrent_liabilities') is not None and R.get('current_liabilities') is not None: TL=R['noncurrent_liabilities']+R['current_liabilities']; R['total_liabilities']=TL
    ok=lambda a,b: a is not None and b is not None and abs(a-b)<=0.005*max(abs(a),1)
    chk=[]
    if ok(TA,R.get('TEL')): chk.append('TA=TEL')
    if TE is not None and TL is not None and ok(TA,TE+TL): chk.append('TA=TE+TL')
    if R.get('NCA') is not None and R.get('current_assets') is not None and ok(TA,R['NCA']+R['current_assets']): chk.append('TA=NCA+CA')
    if TE is None and TL is not None and TA is not None and chk: R['total_equity']=TA-TL
    if TL is None and TE is not None and TA is not None and chk: R['total_liabilities']=TA-TE
    return chk
