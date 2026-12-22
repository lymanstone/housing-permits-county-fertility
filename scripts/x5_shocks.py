"""Discrete construction shocks: detect level shifts in county permit rates relative to state-year peers, stack against clean controls, split by relative house-price response."""
import sys; sys.path.insert(0,'scripts')
from lib import *
from concurrent.futures import ProcessPoolExecutor
PRE,POST=6,8
def series(d,ty):
    c={'SF':['u1'],'MF5':['u5'],'TOT':['utot'],'MM':['u2','u34']}[ty]; r=100*d[c].sum(axis=1)/d.hu_l1; return r
def detect(ty,sign=1,main_only=True):
    d=panel(); d=d[d.main&d.year.between(1980,2025)].copy(); d['r']=series(d,ty); d['w']=d.wt
    g=d.assign(rw=d.r*d.w).groupby(['st','year'])[['rw','w']].transform('sum'); d['peer']=(g.rw-d.r*d.w)/(g.w-d.w).replace(0,np.nan); d['e']=d.r-d.peer.fillna(d.r.mean())
    R=d.pivot(index='year',columns='fips',values='r'); Z=d.pivot(index='year',columns='fips',values='e'); ev=[]
    thr={'SF':.75,'MF5':.5,'TOT':1.0,'MM':.12}[ty]
    for f in Z.columns:
        z=Z[f]; r=R[f]; best=[]
        for e in range(1992,2021):
            a=z.loc[e-5:e-1]; b=z.loc[e:e+2]; ra,rb=r.loc[e-5:e-1].mean(),r.loc[e:e+2].mean()
            if a.isna().any() or b.isna().any(): continue
            j=(b.mean()-a.mean())*sign; sd=max(a.std(),.05)
            ok=j>=thr and j/(sd*np.sqrt(1/5+1/3))>=3 and ((rb>=1.5*ra) if sign>0 else (rb<=.6*ra)) and (z[e]-a.mean())*sign>=.4*j
            if ok: best.append((j,e,ra,rb))
        best.sort(reverse=True); used=[]
        for j,e,ra,rb in best:
            if all(abs(e-u)>=9 for u in used): used.append(e); ev.append((f,e,j*sign,ra,rb))
    return pd.DataFrame(ev,columns=['fips','e','jump','pre_rate','post_rate'])
def stack(ev,ty):
    d=panel(); d=d[d.main].copy(); d['r']=series(d,ty); d['rt']=d.s_utot; d['lhu100']=100*d.lhu
    keep=d[['fips','year','st','cz','wt','r','rt','lgfr','lsfr','lcbr','lwom','lbirths','lhpi','linc','lsmr','lhu']]; evy=ev.groupby('fips').e.apply(list).to_dict(); L=[]
    for e,g in ev.groupby('e'):
        tr=set(g.fips); bad={f for f,ys in evy.items() if any(-PRE-3<=y-e<=POST for y in ys)}; sts=set(d[d.fips.isin(tr)].st)
        s=keep[keep.year.between(e-PRE,e+POST)&keep.st.isin(sts)&(keep.fips.isin(tr)|~keep.fips.isin(bad))].copy(); s['tr']=s.fips.isin(tr).astype(int); s['coh']=e; s['k']=s.year-e; L.append(s)
    s=pd.concat(L); s['cf']=s.coh.astype(str)+'_'+s.fips.astype(str); s['cy']=s.coh.astype(str)+'_'+s.st.astype(str)+'_'+s.year.astype(str); return s
def es(s,y,mask=None):
    if mask is not None: s=s[mask]
    s=s.copy(); xs=[]
    for k in range(-PRE,POST+1):
        if k==-1: continue
        s[f'k{k}']=((s.k==k)&(s.tr==1)).astype(float); xs.append(f'k{k}')
    m=100. if y.startswith('l') else 1.; s['yy']=m*s[y]; r=fit(s,'yy',xs,fe=('cf','cy')); 
    p=lambda ks: lin(r,{f'k{k}':1/len(ks) for k in ks}); po=p([2,3,4,5]); po2=p([6,7,8]); pr=p([-6,-5,-4,-3,-2])
    return [(k,r['b'][f'k{k}'],r['se'][f'k{k}']) for k in range(-PRE,POST+1) if k!=-1],dict(post25=po,post68=po2,pre=pr,G=r['G'],n=r['n'])
def job(a):
    ty,sg=a; ev=detect(ty,sg); s=stack(ev,ty)
    # relative HPI growth e-1 -> e+3 vs clean controls (same state & cohort)
    h=s.pivot_table(index=['coh','fips','st','tr','wt'],columns='k',values='lhpi').reset_index(); h['g']=100*(h[3]-h[-1]); c=h[h.tr==0].dropna(subset=['g']).groupby(['coh','st']).apply(lambda q:np.average(q.g,weights=q.wt),include_groups=False).rename('cg'); h=h[h.tr==1].merge(c.reset_index(),on=['coh','st'],how='left'); h['rel']=h.g-h.cg
    ev=ev.merge(h[['coh','fips','rel']].rename(columns={'coh':'e'}),on=['fips','e'],how='left'); med=0
    m={'all':None}; key=s.cf; 
    sup=set(ev[ev.rel<=0].e.astype(str)+'_'+ev[ev.rel<=0].fips.astype(str)); dem=set(ev[ev.rel>0].e.astype(str)+'_'+ev[ev.rel>0].fips.astype(str))
    tg=lambda S:(s.tr==0)|key.isin(S); masks={'all':np.ones(len(s),bool),'supply-like':tg(sup),'demand-like':tg(dem),'events 1992-2006':(s.coh<=2006),'events 2007-2020':(s.coh>=2007)}
    out=[]
    for n,mk in masks.items():
        for y in ('rt','r','lhu','lhpi','lgfr','lsfr','lwom','lbirths','linc','lsmr'):
            pts,su=es(s[mk],y); nt=s[mk&(s.tr==1)].cf.nunique(); out.append((ty,sg,n,y,nt,su,pts))
    return ev.assign(ty=ty,sign=sg),out
if __name__=='__main__':
    with ProcessPoolExecutor(7) as ex: R=list(ex.map(job,[('TOT',1),('SF',1),('MF5',1),('MM',1),('TOT',-1),('SF',-1),('MF5',-1)]))
    E=pd.concat([r[0] for r in R]); d=panel(); nm=d.drop_duplicates('fips').set_index('fips'); E['name']=E.fips.map(nm.name)+', '+E.fips.map(nm.state); E['wt']=E.fips.map(nm.wt); E.to_csv('output/x5_events.csv',index=False)
    rows=[];pts=[]
    for _,o in R:
        for ty,sg,n,y,nt,su,p in o:
            rows.append((ty,sg,n,y,nt)+tuple(f"{su[k][0]:.2f}{star(pval(*su[k],su['G']))}({su[k][1]:.2f})" for k in ('pre','post25','post68'))+tuple(su[k][i] for k in ('pre','post25','post68') for i in (0,1))); pts+=[(ty,sg,n,y,k,b,s) for k,b,s in p]
    t=pd.DataFrame(rows,columns=['ty','sign','grp','y','nev','pre','post2_5','post6_8','pre_b','pre_se','p25_b','p25_se','p68_b','p68_se']); t.to_csv('output/x5_summary.csv',index=False); pd.DataFrame(pts,columns=['ty','sign','grp','y','k','b','se']).to_csv('output/x5_es.csv',index=False)
    print(t[t.y.isin(['r','lhu','lhpi','lgfr','lsfr','lwom'])].iloc[:,:8].to_string(index=False)); print(E.groupby(['ty','sign']).agg(n=('e','size'),counties=('fips','nunique'),sup=('rel',lambda x:(x<=0).sum()),dem=('rel',lambda x:(x>0).sum())))
