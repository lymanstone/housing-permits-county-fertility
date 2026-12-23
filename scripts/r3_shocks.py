"""Birth surges and collapses: level shifts in a county's fertility rate relative to state peers (mirror of x5_shocks.py), then permits before and after."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
PRE,POST=5,8
def detect(sign,y='lgfr',thr=.06,t0=2.5):
    d=rpanel(); d=d[d.main&d.year.between(1991,2025)].copy(); d['z']=d[y]-(d.assign(a=d[y]*d.wt).groupby(['st','year']).a.transform('sum')-d[y]*d.wt)/(d.groupby(['st','year']).wt.transform('sum')-d.wt).replace(0,np.nan)
    Z=d.pivot(index='year',columns='fips',values='z'); B=d.groupby('fips').births.mean(); ev=[]
    for f in Z.columns:
        z=Z[f]; best=[]
        for e in range(1996,2022):
            a=z.loc[e-5:e-1]; b=z.loc[e:e+2]
            if a.isna().any() or b.isna().any(): continue
            j=(b.mean()-a.mean())*sign; sd=max(a.std(),1/np.sqrt(B[f]))
            if j>=thr and j/(sd*np.sqrt(1/5+1/3))>=t0 and (z[e]-a.mean())*sign>=.4*j: best.append((j,e))
        best.sort(reverse=True); used=[]
        for j,e in best:
            if all(abs(e-u)>=9 for u in used): used.append(e); ev.append((f,e,j*sign))
    return pd.DataFrame(ev,columns=['fips','e','jump'])
def stack(ev):
    d=rpanel(); d=d[d.main&d.year.between(1986,2025)]; keep=d[['fips','year','st','wt','s_u1','s_u5','s_utot','lgfr','lcbr','lbirths','lsfr']]; evy=ev.groupby('fips').e.apply(list).to_dict(); L=[]
    for e,g in ev.groupby('e'):
        tr=set(g.fips); bad={f for f,ys in evy.items() if any(-PRE-3<=y-e<=POST for y in ys)}; sts=set(d[d.fips.isin(tr)].st)
        s=keep[keep.year.between(e-PRE,e+POST)&keep.st.isin(sts)&(keep.fips.isin(tr)|~keep.fips.isin(bad))].copy(); s['tr']=s.fips.isin(tr)*1; s['coh']=e; s['k']=s.year-e; L.append(s)
    s=pd.concat(L); s['cf']=s.coh.astype(str)+'_'+s.fips.astype(str); s['cy']=s.coh.astype(str)+'_'+s.st.astype(str)+'_'+s.year.astype(str); return s
def es(s,y):
    s=s.copy(); xs=[]
    for k in range(-PRE,POST+1):
        if k!=-1: s[f'k{k}']=((s.k==k)&(s.tr==1)).astype(float); xs.append(f'k{k}')
    s['yy']=(100. if y[0]=='l' else 1.)*s[y]; r=fit(s,'yy',xs,fe=('cf','cy')); p=lambda ks: lin(r,{f'k{k}':1/len(ks) for k in ks})
    return [(k,r['b'][f'k{k}'],r['se'][f'k{k}']) for k in range(-PRE,POST+1) if k!=-1],dict(pre=p([-5,-4,-3,-2]),y0_3=p([0,1,2,3]),y4_8=p([4,5,6,7,8]),G=r['G'],n=r['n'])
def job(a):
    sg,m=a; ev=detect(sg,m); s0=stack(ev); out=[]
    for sub,s in (('all',s0),('1996-2006',s0[s0.coh<=2006]),('2007-2021',s0[s0.coh>=2007])):
        for y in (m,'s_u1','s_u5','s_utot'): pts,su=es(s,y); out.append((sg,m,'births' if y==m else y,sub,s[s.tr==1].cf.nunique(),pts,su))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(WORK) as ex: R=sum(ex.map(job,[(sg,m) for m in OY for sg in (1,-1)],chunksize=1),[])
    S=[];P=[]
    for sg,m,y,sub,n,pts,su in R: S.append((sg,m,sub,y,n)+tuple(q for k in ('pre','y0_3','y4_8') for q in su[k])+(su['G'],)); P+=[(sg,m,sub,y,k,b,se,n,su['G']) for k,b,se in pts]
    S=pd.DataFrame(S,columns=['sign','measure','subset','y','events','pre','pre_se','p03','p03_se','p48','p48_se','G']); S.to_csv('output/r3_summary.csv',index=False); P=pd.DataFrame(P,columns=['sign','measure','subset','y','k','b','se','events','G']); P.to_csv('output/r3_es.csv',index=False)
    print(S.round(3).to_string()); q=P[P.subset=='all'].copy(); q['t']=[f'{b:.2f}{star(pval(b,s,g))}' for b,s,g in zip(q.b,q.se,q.G)]; print(q.pivot_table(index=['sign','measure','y'],columns='k',values='t',aggfunc='first').to_string())
