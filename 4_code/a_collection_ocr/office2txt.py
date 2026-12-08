import glob,os,re,datetime,docx,openpyxl
def fmt(v):
    if isinstance(v,(datetime.datetime,datetime.date)): return str(v.year)
    if isinstance(v,float) or isinstance(v,int):
        if 1990<=v<=2030 and float(v).is_integer(): return str(int(v))
        if abs(v)<1 and v!=0: return f'{v:.3f}'
        s=f'{abs(v):,.0f}'; return f'({s})' if v<0 else s
    return str(v).replace('\n',' ').strip()
for f in sorted(glob.glob('rawf/conv/*')):
    base=os.path.basename(f).rsplit('.',1)[0]; out=f'txt/{base}_p1.txt'
    lines=[]
    try:
        if f.endswith('.docx'):
            d=docx.Document(f)
            for p in d.paragraphs[:15]:
                if p.text.strip(): lines.append(p.text.strip())
            for t in d.tables:
                for r in t.rows:
                    cells=[]; prev=None
                    for c in r.cells:
                        if c._tc is prev: continue
                        prev=c._tc; cells.append(c.text.replace('\n',' ').strip())
                    lines.append(' '.join(x for x in cells if x))
        else:
            wb=openpyxl.load_workbook(f,data_only=True)
            for ws in wb.worksheets[:1]:
                for r in ws.iter_rows(values_only=True):
                    cells=[fmt(v) for v in r if v is not None and str(v).strip()!='']
                    if cells: lines.append(' '.join(cells))
    except Exception as e: print('ERR',f,e); continue
    open(out,'w').write('\n'.join(lines))
print('ok')
