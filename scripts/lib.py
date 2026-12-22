import os
import warnings; warnings.filterwarnings("ignore")
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'): os.environ.setdefault(k,'1')
import numpy as np, pandas as pd
T={'u1':'Single-family','u2':'Duplex','u34':'3-4 units','u5':'5+ units'}
_P=None
def panel():
    global _P
    if _P is None:
        d=pd.read_parquet(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','panel.parquet')).sort_values(['fips','year']).reset_index(drop=True)
        for a,b in (('gfr','lgfr'),('cbr','lcbr'),('sfr','lsfr'),('births','lbirths'),('x_w1549','lwom'),('x_pop','lpop'),('smr','lsmr'),('inc_pc','linc'),('earn_pc','learn'),('ui_pc','lui'),('hpi','lhpi')):
            d[b]=np.log(d[a].where(d[a]>0))
        d['lhu']=np.log(d.hu)
        _P=d
    return _P.copy()
def shift(d,c,k): return d.groupby('fips')[c].shift(k)
def absorb(M,fes,w,tol=1e-7,it=2000):
    """weighted alternating projections; M (n,k), fes = list of int code arrays or (codes, slope) pairs"""
    M=M.copy(); prep=[]
    for f in fes:
        c,z=(f if isinstance(f,tuple) else (f,None)); n=c.max()+1
        if z is None: prep.append((c,n,None,np.bincount(c,w,n)))
        else: prep.append((c,n,z,np.bincount(c,w*z*z,n)))
    sc=np.sqrt((w[:,None]*M**2).mean(0)); sc[sc==0]=1
    if len(prep)==1: it=1
    for _ in range(it):
        M0=M.copy() if len(prep)>1 else None
        for c,n,z,den in prep:
            for j in range(M.shape[1]):
                num=np.bincount(c,w*M[:,j]*(1 if z is None else z),n); g=np.divide(num,den,out=np.zeros(n),where=den>0); M[:,j]-=g[c]*(1 if z is None else z)
        if M0 is not None and (np.abs(M-M0).max(0)/sc).max()<tol: break
    return M
def codes(*cols): return pd.factorize(pd.MultiIndex.from_arrays(cols) if len(cols)>1 else pd.Index(cols[0]))[0]
def fit(d,y,xs,fe=('fips','st#year'),w='wt',cl='st',trend=False,ctrl=()):
    """WLS with absorbed FE and CR1 cluster SEs. fe items 'a#b' are interactions. returns dict(b,se,V,n,names)"""
    xs=list(xs); allx=xs+list(ctrl); need=[y]+allx+[q for f in fe for q in f.split('#')]+([w] if w else [])
    s=d.dropna(subset=list(dict.fromkeys(need+[cl]))); 
    # drop singletons iteratively
    while True:
        k=np.ones(len(s),bool)
        for f in fe:
            c=codes(*[s[q].values for q in f.split('#')]); k&=np.bincount(c)[c]>1
        if k.all(): break
        s=s[k]
    W=s[w].values.astype(float) if w else np.ones(len(s)); W=W/W.mean()
    F=[codes(*[s[q].values for q in f.split('#')]) for f in fe]; 
    if trend: 
        yr=s.year.values-s.year.mean(); F.append((codes(s.fips.values),yr.astype(float)))
    M=absorb(s[[y]+allx].values.astype(float),F,W); Y=M[:,0]; X=M[:,1:]
    keep=X.std(0)>1e-10; Xk=X[:,keep]; A=np.linalg.pinv((Xk*W[:,None]).T@Xk); b=A@((Xk*W[:,None]).T@Y); e=Y-Xk@b
    g=codes(s[cl].values); G=g.max()+1; sc=np.zeros((G,Xk.shape[1])); np.add.at(sc,g,Xk*(W*e)[:,None])
    n=len(s); K=Xk.shape[1]+sum((f[0] if isinstance(f,tuple) else f).max()+1 for f in F if not nested(f,g)); adj=G/(G-1)*(n-1)/max(n-K,1)
    V=adj*A@(sc.T@sc)@A; B=np.full(len(allx),np.nan); S=B.copy(); B[keep]=b; S[keep]=np.sqrt(np.diag(V)); VV=np.full((len(allx),)*2,np.nan); VV[np.ix_(keep,keep)]=V
    return dict(names=allx,b=dict(zip(allx,B)),se=dict(zip(allx,S)),V=pd.DataFrame(VV,allx,allx),n=n,G=G,nc=s.fips.nunique())
def nested(f,g):
    c=f[0] if isinstance(f,tuple) else f; m=np.full(c.max()+1,-1); m[c]=g; return bool((m[c]==g).all())
def lin(r,wts):
    k=[q for q in wts if not np.isnan(r['b'][q])]; v=np.array([wts[q] for q in k]); b=sum(wts[q]*r['b'][q] for q in k); return b,float(np.sqrt(v@r['V'].loc[k,k].values@v))
def pval(b,se,G): 
    from scipy.stats import t; return float(2*t.sf(abs(b/se),G-1)) if se>0 else np.nan
def star(p): return '***' if p<.01 else '**' if p<.05 else '*' if p<.1 else ''
def fitiv(d,y,endog,inst,fe=('fips','st#year'),w='wt',cl='st',ctrl=()):
    """2SLS with absorbed FE and CR1 cluster SEs; just- or over-identified. Returns coefs plus per-endogenous conditional first-stage F (Sanderson-Windmeijer-lite: cluster Wald on instruments)."""
    allv=[y]+list(endog)+list(inst)+list(ctrl); s=d.dropna(subset=list(dict.fromkeys(allv+[q for f in fe for q in f.split('#')]+[cl]+([w] if w else []))))
    while True:
        k=np.ones(len(s),bool)
        for f in fe: c=codes(*[s[q].values for q in f.split('#')]); k&=np.bincount(c)[c]>1
        if k.all(): break
        s=s[k]
    W=s[w].values.astype(float) if w else np.ones(len(s)); W=W/W.mean(); F=[codes(*[s[q].values for q in f.split('#')]) for f in fe]
    M=absorb(s[allv].values.astype(float),F,W); ne,ni=len(endog),len(inst); Y=M[:,0]; E=M[:,1:1+ne]; Z=M[:,1+ne:1+ne+ni]; C=M[:,1+ne+ni:]
    ok=C.std(0)>1e-10; C=C[:,ok]; g=codes(s[cl].values); G=g.max()+1; n=len(s)
    if C.shape[1]:
        A=np.linalg.pinv((C*W[:,None]).T@C); P=lambda v: v-C@(A@((C*W[:,None]).T@v)); Y=P(Y); E=P(E); Z=P(Z)
    Zi=np.linalg.pinv((Z*W[:,None]).T@Z); pi=Zi@((Z*W[:,None]).T@E); Eh=Z@pi; A=np.linalg.pinv((Eh*W[:,None]).T@E); b=A@((Eh*W[:,None]).T@Y); e=Y-E@b
    sc=np.zeros((G,ne)); np.add.at(sc,g,Eh*(W*e)[:,None]); adj=G/(G-1); V=adj*A@(sc.T@sc)@A.T; Fs={}
    for j,nm in enumerate(endog):
        # partial out other endogenous (2SLS-fitted) -> SW conditional F
        oth=[q for q in range(ne) if q!=j]; ej=E[:,j]
        if oth: Q=Eh[:,oth]; aj=np.linalg.pinv((Q*W[:,None]).T@E[:,oth])@((Q*W[:,None]).T@ej); ej=ej-E[:,oth]@aj
        p=Zi@((Z*W[:,None]).T@ej); u=ej-Z@p; ss=np.zeros((G,ni)); np.add.at(ss,g,Z*(W*u)[:,None]); VV=adj*Zi@(ss.T@ss)@Zi; Fs[nm]=float(p@np.linalg.pinv(VV)@p/max(ni-ne+1,1))
    return dict(b=dict(zip(endog,b)),se=dict(zip(endog,np.sqrt(np.diag(V)))),F=Fs,n=n,G=G,V=pd.DataFrame(V,endog,endog))
