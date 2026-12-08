import json,sys,base64,zlib,os,subprocess
import numpy as np
from PIL import Image
def load(fn):
    a=json.load(open(fn)); t=a[0]['text'].split("\n\n(captured at origin")[0]
    while isinstance(t,str): t=json.loads(t)
    return t
os.makedirs('txt',exist_ok=True)
for fn in sys.argv[1:]:
    try: recs=load(fn)
    except Exception as e: print('SKIP',fn,e); continue
    for rec in recs:
        for k,p in enumerate(rec['pages']):
            base=f"txt/{rec['f']}_p{k+1}"
            if os.path.exists(base+'.txt') or os.path.exists(base+'.tsv'): continue
            if 'txt' in p:
                if isinstance(p['txt'],str): open(base+'.txt','w').write(p['txt'])
                continue
            W,H=p['W'],p['H']; raw=zlib.decompress(base64.b64decode(p['d'])); rb=(W+7)//8
            bits=np.unpackbits(np.frombuffer(raw,np.uint8).reshape(H,rb),axis=1)[:,:W]
            png=f"work/{rec['f']}_p{k+1}.png"
            Image.fromarray(((1-bits)*255).astype(np.uint8)).save(png)
            t=subprocess.run(['tesseract',png,'-','--psm','6','tsv'],capture_output=True,text=True).stdout
            open(base+'.tsv','w').write(t)
        print(rec['f'],len(rec['pages']))
