"""Specification battery for the scaled LP-IV estimate at h=4 (permits p..p+2, births fy p -> p+4), plus building size, Bartik IV, permutation test."""
import sys; sys.path.insert(0,'scripts')
from lib import *
from concurrent.futures import ProcessPoolExecutor
VS=['u1','u2','u34','u5']; DIS=[22071,22087,22075,22051,22103,22023,28045,28047,28059,6007]
def build(d,y,vs,h=4,nl=4,den='hu_l1'):
    d['dy']=100*(shift(d,y,-h)-d[y]); en,ins,ct=[],[],[]
    for v in vs:
        d['c_'+v]=100*sum(shift(d,v,-j) for j in range(0,max(h-1,1)))/d.hu_l1; en.append('c_'+v); ins.append('s_'+v)
        for j in range(1,nl+1): d[f'{v}_l{j}']=shift(d,'s_'+v,j); ct.append(f'{v}_l{j}')
    return d,en,ins,ct
Sm=lambda d:d.main&d.year.between(1991,2025)
SPEC={
 'Baseline: state x year FE':{},'CZ x year FE':dict(fe=('cz#year',)),'Year FE only':dict(fe=('year',)),'State x year + county trends':dict(fe=('st#year','fips')),'CZ x year + county trends':dict(fe=('cz#year','fips')),
 'Unweighted':dict(w=None),'Cluster by CZ':dict(cl='cz'),'Counties with 20,000+ women':dict(f=lambda d:d.w1991>=20000),'All counties with 1,000+ women':dict(m=lambda d:(d.w1991>=1000)&(d.permyrs>=.8)&(d.nyr==35)),
 'Drop Katrina and Camp Fire areas':dict(f=lambda d:~d.fips.isin(DIS)),'Drop CA, FL, AZ, NV':dict(f=lambda d:~d.st.isin([6,12,4,32])),'Drop Texas':dict(f=lambda d:d.st!=48),
 'Permits 1991-2000':dict(f=lambda d:d.year<=2000),'Permits 2001-2010':dict(f=lambda d:d.year.between(2001,2010)),'Permits 2011-2021':dict(f=lambda d:d.year>=2011),'Drop 2004-2011 permits':dict(f=lambda d:~d.year.between(2004,2011)),
 'Drop years with provisional births':dict(f=lambda d:~d.year.isin([1999,2000,2009,2010,2019,2020,2024,2025])&~(d.year+4).isin([1999,2000,2009,2010,2019,2020,2024,2025])),
 'Control: prior 3-yr GFR change':dict(x='pre'),'Control: income, earnings, UI, house prices':dict(x='econ'),'Control: GFR level':dict(x='lev'),'Eight permit lags':dict(nl=8),'Winsorize permits at 99th pct':dict(win=1),
 'Outcome: crude birth rate':dict(y='lcbr'),'Outcome: age-standardized fertility':dict(y='lsfr'),'Placebo outcome: age-standardized deaths':dict(y='lsmr')}
def spec(n,y0='lgfr'):
    k=SPEC[n]; d=panel(); y=k.get('y',y0)
    if k.get('win'):
        for v in VS: d['s_'+v]=d['s_'+v].clip(upper=d.loc[d.main,'s_'+v].quantile(.99)); d[v]=d['s_'+v]*d.hu_l1/100
    d,en,ins,ct=build(d,y,VS,nl=k.get('nl',4))
    if k.get('x')=='pre': d['g']=shift(d,y,1)-shift(d,y,4); ct.append('g')
    if k.get('x')=='lev': d['g']=(shift(d,y,1)+shift(d,y,2)+shift(d,y,3))/3; ct.append('g')
    if k.get('x')=='econ':
        for q in ('linc','learn','lui','lhpi'): d['d_'+q]=shift(d,q,-3)-d[q]; d['dl_'+q]=d[q]-shift(d,q,3); ct+=['d_'+q,'dl_'+q]
    m=k['m'](d)&d.year.between(1991,2025) if 'm' in k else Sm(d); d=d[m]; 
    if 'f' in k: d=d[k['f'](d)]
    r=fitiv(d,'dy',en,ins,fe=k.get('fe',('st#year',)),ctrl=ct,w=k.get('w','wt'),cl=k.get('cl','st')); return [('spec' if y0=='lgfr' else 'spec:'+y0,n,v,r['b']['c_'+v],r['se']['c_'+v],r['F']['c_'+v],r['n'],r['G']) for v in VS]
def bsize(a):
    fe,y,h,cuts=a; d=panel(); b=d.bsize5; d['u24']=d.u2+d.u34; V=['u1','u24']; e=(0,)+cuts+(1e9,)  # cuts in average units per permitted 5+ building
    for lo,hi in zip(e[:-1],e[1:]): nm=f'u5_{lo}+' if hi==1e9 else f'u5_{lo}-{hi-1}'; V.append(nm); d[nm]=np.where((b>=lo)&(b<hi),d.u5,0.0)
    for v in V: d['s_'+v]=(100*d[v]/d.hu_l1).where(d.year>=1990)
    d,en,ins,ct=build(d,y,V,h=h); r=fitiv(d[Sm(d)],'dy',en,ins,fe=fe,ctrl=ct); return [('bsize',f'{"+".join(fe)}|{y}|h{h}|cut{"-".join(map(str,cuts))}',v,r['b']['c_'+v],r['se']['c_'+v],r['F']['c_'+v],r['n'],r['G']) for v in V]
def bartik(a):
    fe,h,y=a; d=panel(); d['uM']=d.u2+d.u34+d.u5; V=['u1','uM']; d['s_uM']=100*d.uM/d.hu_l1; z=[]
    N=d.groupby('year')[V].sum(); S=d.groupby(['st','year'])[V].sum()
    for v in V:
        ex=d[d.year.between(1980,1989)].groupby('fips')['s_'+v].mean(); loo=d.year.map(N[v])-pd.Series(S[v].reindex(pd.MultiIndex.from_arrays([d.st,d.year])).values,index=d.index); b=loo[d.year.between(1980,1989)].groupby(d.st).mean()
        d['z_'+v]=d.fips.map(ex)*loo/d.st.map(b); z.append('z_'+v)
    d,en,ins,ct=build(d,y,V,h=h); r=fitiv(d[Sm(d)],'dy',en,z,fe=fe,ctrl=[]); return [('bartik',f'{"+".join(fe)}|{y}|h{h}',v,r['b']['c_'+v],r['se']['c_'+v],r['F']['c_'+v],r['n'],r['G']) for v in V]
def perm(seed):
    rng=np.random.default_rng(seed); d=panel(); M=d[d.main].drop_duplicates('fips'); mp={}
    for s,g in M.groupby('st'): mp.update(dict(zip(g.fips,rng.permutation(g.fips.values))))
    q=d[d.main]; W=q.set_index(['fips','year'])[['s_'+v for v in VS]]; d=q.reset_index(drop=True).copy(); new=W.reindex(pd.MultiIndex.from_arrays([d.fips.map(mp),d.year])).values
    for i,v in enumerate(VS): d['s_'+v]=new[:,i]; d[v]=d['s_'+v]*d.hu_l1/100
    d,en,ins,ct=build(d,'lgfr',VS); r=fitiv(d[Sm(d)],'dy',en,ins,fe=('st#year',),ctrl=ct); return [('perm',str(seed),v,r['b']['c_'+v],r['se']['c_'+v],0,r['n'],r['G']) for v in VS]
BS=[(f,y,h,c) for f in (('st#year',),('cz#year',),('st#year','fips')) for y in ('lgfr','lcbr','lbirths','lsfr') for h in (4,7,10) for c in ((15,),(15,30))]
if __name__=='__main__' and sys.argv[1:]==['bsize']:  # rerun only the building-size split
    with ProcessPoolExecutor(8) as ex: out=sum(ex.map(bsize,BS),[])
    n=pd.DataFrame(out,columns=['set','spec','v','b','se','F','n','G']); n['p']=[pval(b,s,g) for b,s,g in zip(n.b,n.se,n.G)]; o=pd.read_csv('output/x7_robust.csv'); pd.concat([o[o.set!='bsize'],n]).to_csv('output/x7_robust.csv',index=False)
    n['t']=[f'{b:.2f}{star(p)}({s:.2f})' for b,p,s in zip(n.b,n.p,n.se)]; print(n.pivot_table(index='spec',columns='v',values='t',aggfunc='first',sort=False).to_string())
elif __name__=='__main__':
    with ProcessPoolExecutor(8) as ex:
        F=[ex.submit(spec,n,y0) for y0 in ('lgfr','lcbr','lbirths','lsfr') for n in SPEC if y0=='lgfr' or 'y' not in SPEC[n]]+[ex.submit(bartik,(f,4,y)) for f in (('st#year','fips'),('st#year',)) for y in ('lcbr','lbirths','lsfr')]+[ex.submit(bsize,j) for j in BS]+[ex.submit(bartik,(f,h,y)) for f in (('year','fips'),('st#year','fips'),('st#year',)) for h in (4,7) for y in ('lgfr',)]+[ex.submit(perm,s) for s in range(200)]
        out=sum([f.result() for f in F],[])
    o=pd.DataFrame(out,columns=['set','spec','v','b','se','F','n','G']); o['p']=[pval(b,s,g) for b,s,g in zip(o.b,o.se,o.G)]; o.to_csv('output/x7_robust.csv',index=False); o['t']=[f'{b:.2f}{star(p)}({s:.2f})' for b,p,s in zip(o.b,o.p,o.se)]
    q=o[o.set=='spec']; print(q.pivot_table(index='spec',columns='v',values='t',aggfunc='first',sort=False).join(q.groupby('spec').n.first()).to_string())
    for s in ('bsize','bartik'): q=o[o.set==s]; print(q.pivot_table(index='spec',columns='v',values='t',aggfunc='first',sort=False).to_string()); 
    print(o[o.set=='bartik'].groupby(['spec','v']).F.first().round(1).to_string())
    b0=o[(o.set=='spec')&o.spec.str.startswith('Baseline')].set_index('v').b; P=o[o.set=='perm']; print('permutation: mean, sd, 2.5,97.5, share |b|>=actual'); print(P.groupby('v').b.agg(['mean','std',lambda x:x.quantile(.025),lambda x:x.quantile(.975)]).round(3).assign(actual=b0,p=[(P[P.v==v].b.abs()>=abs(b0[v])).mean() for v in sorted(VS)]).to_string())
