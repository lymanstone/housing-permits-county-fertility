"""Births -> building by lag: permits 0-10 years after births run 10% above their recent path, by type of housing. Holds four years of past births and past permits constant. Also years -8 to -5 as a check."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
def flex(d,ct):                                             # let each control matter differently in every year
    yrs=sorted(d.year.unique()); X=d[ct].values; Y=d.year.values; out={f'{c}@{q}':np.where(Y==q,X[:,i],0.0) for i,c in enumerate(ct) for q in yrs}; return pd.concat([d,pd.DataFrame(out,index=d.index)],axis=1),list(out)
def multi(s,ys,x,ct,F,w,g):
    """several outcomes on the same sample and regressors: coefficient on x with state-clustered SEs"""
    W=w/w.mean(); M=absorb(s[ys+[x]+ct].values.astype(float),F,W); k=len(ys); X=M[:,k:]; X=X[:,np.r_[True,X[:,1:].std(0)>1e-10]]; A=np.linalg.pinv((X*W[:,None]).T@X,rcond=1e-12); B=A@((X*W[:,None]).T@M[:,:k]); E=M[:,:k]-X@B; G=g.max()+1; n=len(s); nf=sum(f.max()+1 for f in F if not nested(f,g)); adj=G/(G-1)*(n-1)/(n-X.shape[1]-nf); se=[]
    for j in range(k): sc=np.zeros((G,X.shape[1])); np.add.at(sc,g,X*(W*E[:,j])[:,None]); v=A[0]@sc.T; se.append(np.sqrt(adj*(v@v)))
    return B[0],np.array(se),n,G
def job(a):
    y,kind,h=a; d=rpanel(); ct=lags(d,[y],4); pc=lags(d,['s_u1','s_u24','s_u5'],4); ys=[]
    for v in PT+['u5','utot']: d['o_'+v]=shift(d,'s_'+v,-h); ys.append('o_'+v)
    if h>=0: d['o_y']=shift(d,y,-h); ys.append('o_y')
    fe='cz' if kind=='cz' else 'st'; s=d[Sm(d)].dropna(subset=ys+[y,'wt']+ct+pc).reset_index(drop=True); c=codes(s[fe].values,s.year.values); s=s[np.bincount(c)[c]>1].reset_index(drop=True)
    if kind=='flex': s,pc=flex(s,pc)
    b,se,n,G=multi(s,ys,y,ct+pc,[codes(s[fe].values,s.year.values)],s.wt.values,codes(s.st.values)); return [(y,kind,h,o[2:],q*.1*(1000 if o=='o_y' else 1),e*.1*(1000 if o=='o_y' else 1),n,G) for o,q,e in zip(ys,b,se)]
if __name__=='__main__':
    J=[(y,k,h) for k in ('flex','state','cz') for y in OY for h in list(range(-8,-4))+list(range(0,11))]
    with ProcessPoolExecutor(WORK) as ex: R=sum(ex.map(job,J,chunksize=1),[])
    o=pd.DataFrame(R,columns=['y','fe','h','v','b','se','n','G']); o['p']=[pval(b,s,g) if s>0 else np.nan for b,s,g in zip(o.b,o.se,o.G)]; o.to_csv('output/r1_irf.csv',index=False); o['t']=[f'{b:.3f}{star(p)}' for b,p in zip(o.b,o.p)]; pd.set_option('display.width',250); print(o.pivot_table(index=['fe','y','v'],columns='h',values='t',aggfunc='first').to_string())
