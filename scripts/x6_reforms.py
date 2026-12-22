"""(1) stacked event study of tracked reforms (>=25% of county population); (2) demeaned synthetic controls for dated policy shocks, permits first stage + GFR, placebo inference."""
import sys; sys.path.insert(0,'scripts')
from lib import *
from scipy.optimize import nnls
from concurrent.futures import ProcessPoolExecutor
OUTS=['s_utot','s_u1','s_mm','s_u5','lgfr','lcbr','lbirths','lsfr','lwom']
DIS=[22071,22087,22075,22051,22103,22023,28045,28047,28059,6007]
CASES=[ # name, unit ('c',fips list) or ('s',state), policy year, main margin, sign, note
 ('Houston lot-size reform (Harris Co.)',[48201],1999,'s_utot',1,'Ch. 42 minimum lots cut from 5,000 to 3,500 sq ft (1,400 average allowed) inside Loop 610'),
 ('NYC 421-a rush + lapse (Bronx, Kings, New York, Queens)',[36005,36047,36061,36081],2014,'s_u5',1,'Abatement deadline pulled permits into 2014-15'),
 ('NYC 421-a tightening (same boroughs)',[36005,36047,36061,36081],2009,'s_u5',-1,'Wider exclusion zone from mid-2008; permits collapsed after the June 2008 rush'),
 ('New Jersey fair-share enforcement (Mount Laurel IV)',34,2015,'s_u5',1,'Courts took over affordable-housing obligations in March 2015'),
 ('Florida growth-management repeal',12,2011,'s_utot',1,'HB 7207 ended state-required concurrency'),
 ('Nashville downtown code (Davidson Co.)',[47037],2010,'s_u5',1,'Form-based downtown code'),
 ('Denver zoning code rewrite',[8031],2010,'s_u5',1,'Citywide form-based code'),
 ('Philadelphia zoning code',[42101],2012,'s_utot',1,'New code, August 2012'),
 ('Philadelphia abatement deadline',[42101],2021,'s_u5',1,'Permits rushed before the Dec. 31, 2021 cut-off'),
 ('Washington DC zoning rewrite',[11001],2016,'s_u5',1,'ZR16'),
 ('Buffalo Green Code (Erie Co.)',[36029],2017,'s_u5',1,'Form-based code, parking minimums removed'),
 ('California statewide ADU laws',6,2017,'s_utot',1,'SB 1069 / AB 2299'),
 ('Minneapolis 2040 (Hennepin Co.)',[27053],2019,'s_u5',1,'Triplexes citywide, corridor upzoning'),
 ('Oregon middle-housing law',41,2019,'s_mm',1,'HB 2001'),
 ('Seattle MHA + ADU reforms (King Co.)',[53033],2019,'s_u5',1,'Upzoning with fees; ADU liberalization'),
 ('Portland infill reforms (Multnomah Co.)',[41051],2021,'s_mm',1,'Residential Infill Project')]
def base():
    d=panel(); d=d[~d.fips.isin(DIS)]; d['s_mm']=d.s_u2+d.s_u34; return d
def aggu(d,f):
    g=f.groupby('year')[['u1','u2','u34','u5','utot','hu_l1','births','x_w1549','x_pop','exp_births']].sum(min_count=1); o=pd.DataFrame(index=g.index)
    for a,b in (('s_utot',['utot']),('s_u1',['u1']),('s_mm',['u2','u34']),('s_u5',['u5'])): o[a]=100*g[b].sum(axis=1)/g.hu_l1
    o['lgfr']=100*np.log(g.births/g.x_w1549); o['lcbr']=100*np.log(g.births/g.x_pop); o['lbirths']=100*np.log(g.births); o['lsfr']=100*np.log(g.births/g.exp_births); o['lwom']=100*np.log(g.x_w1549); return o
def sc(Y,D,pre,lam):
    """demeaned simplex SC with a small ridge penalty; returns full gap path"""
    a=Y[pre].mean(); b=D[pre].mean(0); y=Y[pre]-a; X=D[pre]-b; s=max(y.std(),1e-6); n=X.shape[1]
    A=np.vstack([X/s,np.sqrt(lam)*np.eye(n),1e3*np.ones((1,n))]); w,_=nnls(A,np.r_[y/s,np.zeros(n),1e3]); w/=w.sum(); return (Y-a)-(D-b)@w,w
def case(i):
    nm,u,yr,mg,sg,note=CASES[i]; d=base(); st=isinstance(u,int); yrs=np.arange(1991,2026)
    treated_st={34,12,6,41}
    if st:
        U={s:aggu(d,f) for s,f in d[d.permyrs>=.5].groupby('st')}; T=U.pop(u); don={s:q for s,q in U.items() if s not in (treated_st-{u}) and s not in(2,11,15)}
    else:
        T=aggu(d,d[d.fips.isin(u)]); w=d[(d.year==2000)].set_index('fips').wt.sum(); tw=d[(d.year==2000)&d.fips.isin(u)].wt.sum(); allc={f for c in CASES if not isinstance(c[1],int) for f in c[1]}
        q=d[d.main&(d.year==2000)&(d.wt>=40000)&~d.st.isin([f//1000 for f in u])&~d.fips.isin(allc)]; don={f:aggu(d,g) for f,g in d[d.fips.isin(q.fips)].groupby('fips')}
    out=[];path=[]
    for y in OUTS:
        fert=y.startswith('l'); Y=T[y].reindex(yrs).values.astype(float); names=list(don); D=np.column_stack([don[n][y].reindex(yrs).values.astype(float) for n in names]); ok=~np.isnan(D).any(0); D=D[:,ok]; names=[n for n,k in zip(names,ok) if k]
        t0=yr if not fert else yr; pre=(yrs<t0)&(yrs>=yr-18); post=((yrs>=yr)&(yrs<=yr+5)) if not fert else ((yrs>=yr+2)&(yrs<=yr+8))
        if nm.startswith('NYC 421-a rush') : post=((yrs>=2014)&(yrs<=2015)) if not fert else ((yrs>=2016)&(yrs<=2022))
        if nm.startswith('Philadelphia abatement'): post=(yrs==2021) if not fert else (yrs>=2023)
        gap,wv=sc(Y,D,pre,.05); est=gap[post].mean()-gap[pre].mean(); rm=np.sqrt((gap[pre]**2).mean()); pl=[]
        for j in range(D.shape[1]):
            g2,_=sc(D[:,j],np.delete(D,j,1),pre,.05); pl.append((g2[post].mean(),np.sqrt((g2[pre]**2).mean())))
        pl=np.array(pl); good=pl[:,1]<=max(rm*3,np.median(pl[:,1])); e=np.abs(pl[good,0]); p=(1+(e>=abs(est)).sum())/(1+good.sum()); pr=(1+((np.abs(pl[:,0])/pl[:,1])>=abs(est)/rm).sum())/(1+len(pl)); top=np.argsort(-wv)[:4]
        out.append((nm,yr,mg,y,est,rm,p,pr,float(np.quantile(e,.9)),int(good.sum()),float(Y[pre][-5:].mean()),'; '.join(f'{names[k]}:{wv[k]:.2f}' for k in top))); path+=[(nm,yr,y,int(a),float(v),float(g)) for a,v,g in zip(yrs,Y,gap)]
    return out,path
def pooled(a):
    lo,hi,shr,ctrl=a; f=pd.read_csv('data/reform_counties.csv'); f=f[f.share>=shr]; d=base(); d=d[d.main].copy(); allr=set(f.fips); t=f[f.y.between(lo,hi)&f.fips.isin(d.fips)]; L=[]
    d['urb']=pd.qcut(d.wt.rank(method='first'),4,labels=False)
    d['div']=d.st.map(lambda s:s//10); d['ym1']=d.year
    for e,g in t.groupby('y'):
        s=d[d.year.between(e-8,min(e+6,2025))&(d.fips.isin(g.fips)|~d.fips.isin(allr))].copy(); s['tr']=s.fips.isin(g.fips).astype(int)
        if ctrl=='big': s=s[(s.tr==1)|(s.wt>=30000)]
        s['coh']=e; s['k']=s.year-e; L.append(s)
    s=pd.concat(L); s['cf']=s.coh.astype(str)+'_'+s.fips.astype(str); s['cy']=s.coh.astype(str)+'_'+s.year.astype(str)+('_'+s.st.astype(str) if ctrl=='state' else ''); res=[]
    for y in OUTS:
        xs=[]; q=s.copy(); q['yy']=(100 if y.startswith('l') else 1)*q[y]
        for k in range(-8,7):
            if k==-1: continue
            q[f'k{k}']=((q.k==k)&(q.tr==1)).astype(float); xs.append(f'k{k}')
        r=fit(q,'yy',xs,fe=('cf','cy')); L1=lambda ks:lin(r,{f'k{k}':1/len(ks) for k in ks}); po=L1([0,1,2,3,4]) if y.startswith('s') else L1([2,3,4,5]); pr=L1([-8,-7,-6,-5,-4,-3,-2])
        res.append((f'{lo}-{hi}',shr,ctrl,y,int(t.fips.nunique()),*pr,pval(*pr,r['G']),*po,pval(*po,r['G']),[(k,r['b'][f'k{k}'],r['se'][f'k{k}']) for k in range(-8,7) if k!=-1]))
    return res
if __name__=='__main__':
    with ProcessPoolExecutor(8) as ex:
        A=[ex.submit(case,i) for i in range(len(CASES))]; B=[ex.submit(pooled,a) for a in [(2007,2021,.25,'state'),(2007,2021,.25,'big'),(2007,2021,.5,'big'),(2007,2019,.25,'big'),(2007,2019,.25,'state')]]
        O=[];P=[]
        for a in A: o,p=a.result(); O+=o; P+=p
        Q=sum([b.result() for b in B],[])
    o=pd.DataFrame(O,columns=['case','year','margin','y','est','pre_rmspe','p_abs','p_ratio','placebo90','n_placebo','pre5_mean','top_donors']); o.to_csv('output/x6_sc.csv',index=False); pd.DataFrame(P,columns=['case','policy_year','y','year','value','gap']).to_csv('output/x6_paths.csv',index=False)
    o['t']=[f'{e:.2f} (p={p:.2f})' for e,p in zip(o.est,o.p_abs)]; print(o.pivot_table(index=['year','case'],columns='y',values='t',aggfunc='first')[OUTS].to_string())
    q=pd.DataFrame(Q,columns=['cohorts','share','ctrl','y','n','pre','pre_se','pre_p','post','post_se','post_p','es']); q.drop(columns='es').to_csv('output/x6_pooled.csv',index=False); q[['cohorts','share','ctrl','y','es']].explode('es').assign(k=lambda z:z.es.str[0],b=lambda z:z.es.str[1],se=lambda z:z.es.str[2]).drop(columns='es').to_csv('output/x6_pooled_es.csv',index=False); print(q.drop(columns='es').round(3).to_string(index=False))
