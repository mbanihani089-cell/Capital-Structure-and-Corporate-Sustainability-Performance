import json,glob,base64,zlib,os
parts={}
for fn in sorted(glob.glob(os.path.join(os.environ.get('MSX_PAGE_EXPORTS', 'page_exports'), '*.txt'))):
    a=json.load(open(fn)); t=a[0]['text'].split("\n\n(captured at origin")[0]
    while isinstance(t,str): t=json.loads(t)
    if isinstance(t,dict) and 'j' in t: parts[t['j']]=t['s']; n=t['n']
print(sorted(parts), n)
allr=''.join(parts[j] for j in range(n))
os.makedirs('rawf',exist_ok=True)
recs=[]
for b in allr.split('\u0001'): recs+=json.loads(b)
json.dump([r for r in recs if 'pages' in r],open('rawpdf.json','w'))
for r in recs:
    if 'raw' in r:
        open(f"rawf/{r['f']}.{r['ext']}",'wb').write(zlib.decompress(base64.b64decode(r['raw'])))
print(len(recs), sum('raw' in r for r in recs))
