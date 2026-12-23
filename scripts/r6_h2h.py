"""Head to head: does past building predict births once past births are known, and do past births predict building once past building is known? Same counties, same lags, same comparison, both scaled to standard deviations."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
def job(a):
    direction,B,H,fe,L=a; d=rpanel(); d['zu']=np.log(d.gfr.where(d.gfr>0)) if B=='lgfr' else d[B]; d['P']=d[H]
    # growth form: births enter as levels with L lags; building as rates with L lags
    if direction=='h2b': y,x='zu','P'
    else: y,x='P','zu'
    cy=lags(d,[y],L); cx=lags(d,[x],L); m=Sm(d); r=fit(d[m],y,cx,fe=fe,ctrl=cy); r0=fit(d[m].dropna(subset=cx),y,cy[:1],fe=fe,ctrl=cy[1:]); 
    b=np.array([r['b'][c] for c in cx]); V=r['V'].loc[cx,cx].values; W=float(b@np.linalg.pinv(V)@b)/L; from scipy.stats import f as Fd; p=float(Fd.sf(W,L,r['G']-1)); s,ss=lin(r,{c:1 for c in cx})
    # partial R2 of the block of lags of x
    q=d[m].dropna(subset=[y]+cx+cy+['wt']).copy(); F=[codes(*[q[k].values for k in f.split('#')]) for f in fe]; w=q.wt.values/q.wt.mean(); M=absorb(q[[y]+cy+cx].values.astype(float),F,w); sw=np.sqrt(w)[:,None]; M=M*sw
    def rss(k): X=M[:,1:1+k]; e=M[:,0]-X@np.linalg.lstsq(X,M[:,0],rcond=None)[0]; return float(e@e)
    e1,e2=rss(L),rss(2*L); X=M[:,1:1+L]; rx=M[:,1+L:]-X@np.linalg.lstsq(X,M[:,1+L:],rcond=None)[0]; ry=np.sqrt(e1/len(q)); sdx=np.sqrt((M[:,1+L:]**2).sum(0)/len(q)).mean()
    # what one typical one-year surprise in x is followed by, h years later
    ctl=lags(d,[y],L)+lags(d,[x],L); mean=np.average(d[m].dropna(subset=['P']).P,weights=d[m].dropna(subset=['P']).wt); out=[]
    for h in (1,2,3,4,5,7,10):
        d['lead']=shift(d,y,-h); z=d[m].dropna(subset=['lead',x]+ctl+['wt']); rr=fit(z,'lead',[x],fe=fe,ctrl=ctl); FF=[codes(*[z[k].values for k in f.split('#')]) for f in fe]; ww=z.wt.values/z.wt.mean(); MM=absorb(z[[x]+ctl].values.astype(float),FF,ww)*np.sqrt(ww)[:,None]; sd=(MM[:,0]-MM[:,1:]@np.linalg.lstsq(MM[:,1:],MM[:,0],rcond=None)[0]).std()
        k=100*sd/(1 if direction=='h2b' else mean); out.append((h,k*rr['b'][x],k*rr['se'][x],sd,mean))                     # percent of the birth measure, or percent of average permits
    return (direction,B,H,'+'.join(fe),L,W,p,s,ss,100*(1-e2/e1),r['n'],r['G']),out
if __name__=='__main__':
    J=[(dr,B,H,fe,L) for dr in ('h2b','b2h') for B in OY for H in ('s_u1','s_u5') for fe in (('st#year',),('st#year','fips'),('cz#year',)) for L in (4,)]+[(dr,B,'s_u1',('st#year',),8) for dr in ('h2b','b2h') for B in OY]
    with ProcessPoolExecutor(WORK) as ex: R=list(ex.map(job,J,chunksize=1))
    a=pd.DataFrame([r[0] for r in R],columns=['dir','B','H','fe','L','F','p','sum','sum_se','partR2','n','G']); print(a.round(4).to_string()); a.to_csv('output/r6_granger.csv',index=False)
    b=pd.DataFrame([r[0][:5]+q for r in R for q in r[1]],columns=['dir','B','H','fe','L','h','pct','pct_se','surprise_sd','mean_permits']); b.to_csv('output/r6_sd.csv',index=False); b['t']=[f'{x:.2f}{star(pval(x,s,49))}' for x,s in zip(b.pct,b.pct_se)]; print(b[b.L==4].pivot_table(index=['fe','H','B','dir'],columns='h',values='t',aggfunc='first').to_string()); print(b[(b.L==4)&(b.h==4)&(b.fe=='st#year')][['dir','B','H','surprise_sd','mean_permits']].round(4).to_string())
