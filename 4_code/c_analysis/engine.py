import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import numpy as np, pandas as pd
def fe(df, y, xs, lev=None):
    d=df.dropna(subset=[y]+xs)
    d=d[d.groupby('symbol').symbol.transform('size')>1]
    if len(d)<50: return None
    f=pd.factorize(d.symbol)[0]; t=pd.factorize(d.year)[0]; nf=f.max()+1; nt=t.max()+1; n=len(d)
    X=d[xs].to_numpy(float); Y=d[y].to_numpy(float)
    D=np.zeros((n,nf+nt-1)); D[np.arange(n),f]=1
    tt=t>0; D[np.where(tt)[0],nf+t[tt]-1]=1
    # partial out FE (Frisch-Waugh)
    Q,_=np.linalg.qr(D)
    Xr=X-Q@(Q.T@X); Yr=Y-Q@(Q.T@Y)
    XtX=np.linalg.pinv(Xr.T@Xr); b=XtX@(Xr.T@Yr); e=Yr-Xr@b
    k=X.shape[1]+np.linalg.matrix_rank(D); 
    U=np.zeros((nf,X.shape[1])); np.add.at(U,f,Xr*e[:,None])
    c=nf/(nf-1)*(n-1)/(n-k) if n>k else 1
    V=c*XtX@(U.T@U)@XtX; se=np.sqrt(np.diag(V))
    rss=e@e
    return dict(b=dict(zip(xs,b)),se=dict(zip(xs,se)),n=n,firms=nf,r2w=1-rss/(Yr@Yr),bic=n*np.log(rss/n)+np.log(n)*k)
