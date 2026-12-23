"""Chance baby booms: in counties with 300-3,000 women, nearly all of a one-year departure of births from their recent path is luck. Homes permitted per 100 extra babies, cumulated over the following years."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
def base(): d=rpanel(); d['bph']=100*d.births/d.hu_l1; d['wph']=100*d.x_w1549/d.hu_l1; return d
def smp(d,lo,hi): return d.x_w1549.between(lo,hi)&(d.permyrs>=.5)&(d.nyr==35)&d.year.between(1995,2025)
def share(a):
    lo,hi=a; d=base(); ct=lags(d,['bph'],4)+lags(d,['wph'],5,0); s=d[smp(d,lo,hi)].dropna(subset=['bph']+ct).copy(); F=[codes(s.st.values,s.year.values)]; k=np.bincount(F[0])[F[0]]>1; s=s[k]; F=[codes(s.st.values,s.year.values)]
    M=absorb(s[['bph']+ct].values.astype(float),F,np.ones(len(s))); B=np.linalg.lstsq(M[:,1:],M[:,0],rcond=None)[0]; e=M[:,0]-M[:,1:]@B; ch=(1e4*s.births/s.hu_l1**2).mean()*(1+(B[:4]**2).sum())   # Poisson variance of births per 100 homes, in year t and in the four past years it is compared with
    df=len(s)-F[0].max()-1-len(ct); return ('share',lo,hi,s.fips.nunique(),len(s),s.births.median(),ch/(e@e/df))
def cum(a):
    lo,hi,v,h,past=a; d=base(); ct=lags(d,['bph'],4)+lags(d,['wph'],5,0); 
    if past: ct+=lags(d,['s_u1','s_u24','s_u5'],4)
    if h>=0: d['dy']=100*sum(shift(d,v,-j) for j in range(0,h+1))/d.hu_l1
    else: d['dy']=-100*sum(shift(d,v,j) for j in range(1,-h+1))/d.hu_l1            # running total backward from year 0
    r=fit(d[smp(d,lo,hi)],'dy',['bph'],fe=('st#year',),ctrl=ct,w=None); return (lo,hi,v,h,int(past),100*r['b']['bph'],100*r['se']['bph'],r['n'],r['nc'],r['G'])
def scaled(a):
    from r8_robust import est
    y,v,lo,hi=a; d=base(); return (y,v,lo,hi)+est(d,y,v,smp(d,lo,hi)&(d.births>0),w=None,x=lags(d,['lwom'],5,0))
if __name__=='__main__':
    C=[(300,3000),(3000,10000),(10000,1e9)]; J=[(lo,hi,v,h,True) for lo,hi in C for v in ('u1','u5','utot') for h in range(0,11)]+[(300,3000,v,h,False) for v in ('u1','u5','utot') for h in list(range(-5,0))+list(range(0,11))]
    with ProcessPoolExecutor(WORK) as ex: S=list(ex.map(share,C+[(300,1000),(1000,3000)])); R=list(ex.map(cum,J,chunksize=6))
    with ProcessPoolExecutor(WORK) as ex: Z=list(ex.map(scaled,[(y,v,300,3000) for y in OY for v in ('u1','u5')]))
    z=pd.DataFrame(Z,columns=['y','v','lo','hi','b','se','F','n','G']); z.to_csv('output/r5_scaled.csv',index=False); print(z.round(3).to_string())
    s=pd.DataFrame(S,columns=['t','lo','hi','counties','n','med_births','chance']); print(s.round(3).to_string()); s.to_csv('output/r5_share.csv',index=False); o=pd.DataFrame(R,columns=['lo','hi','v','h','past','b','se','n','counties','G']); o.to_csv('output/r5_luck.csv',index=False); o['t']=[f'{b:.0f}{star(pval(b,s,g))}({s:.0f})' for b,s,g in zip(o.b,o.se,o.G)]; print(o.pivot_table(index=['past','lo','v'],columns='h',values='t',aggfunc='first').to_string())
