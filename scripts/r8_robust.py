"""Births -> building, one number per specification: extra permits in years 0-4 (% of stock) when births run 10% higher over the same five years. 2SLS: the five-year average is instrumented with year-t births, given four years of past births and past permits."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
from x4_agg import aggp, DIV
from r1_irf import flex
from r7_forward import proj,W as WA
DIS=[22071,22087,22075,22051,22103,22023,28045,28047,28059,6007]; H=4
def est(d,y,v,m,fe=('st#year',),w='wt',cl='st',nl=4,x=(),past=True,z=None,h=H,win=False,fl=False):
    ct=lags(d,[y],nl)+(lags(d,['s_u1','s_u24','s_u5'],nl) if past else [])+list(x)
    d['e']=sum(shift(d,y,-j) for j in range(0,h+1))/(h+1); d['dy']=100*sum(shift(d,v,-j) for j in range(0,h+1))/d.hu_l1
    if win: d['dy']=d.dy.clip(upper=d.loc[d.main,'dy'].quantile(.99))
    if fl: pc=[c for c in ct if c.startswith('s_')]; q=d[m].dropna(subset=['dy','e']+ct).reset_index(drop=True); q,fc=flex(q,pc); r=fitiv(q,'dy',['e'],[y],fe=fe,ctrl=[c for c in ct if c not in pc]+fc,w=w,cl=cl); return r['b']['e']*.1,r['se']['e']*.1,r['F']['e'],r['n'],r['G']
    r=fitiv(d[m],'dy',['e'],[z or y],fe=fe,ctrl=ct if z is None else list(x),w=w,cl=cl); return r['b']['e']*.1,r['se']['e']*.1,r['F']['e'],r['n'],r['G']
def yr(a,b): return lambda d:d.year.between(a,b)
SP={'Baseline: state x year FE':{},'CZ x year FE':dict(fe=('cz#year',)),'Year FE only':dict(fe=('year',)),'State x year + county FE':dict(fe=('st#year','fips')),'CZ x year + county FE':dict(fe=('cz#year','fips')),'Cluster by CZ':dict(cl='cz'),
 'Unweighted':dict(w=None),'Counties with 20,000+ women':dict(f=lambda d:d.w1991>=20000),'All counties with 1,000+ women':dict(m=lambda d:(d.w1991>=1000)&(d.permyrs>=.8)&(d.nyr==35)),'Drop Katrina and Camp Fire areas':dict(f=lambda d:~d.fips.isin(DIS)),'Drop CA, FL, AZ, NV':dict(f=lambda d:~d.st.isin([6,12,4,32])),'Drop Texas':dict(f=lambda d:d.st!=48),
 'Births 1995-2004':dict(f=yr(1995,2004)),'Births 2005-2012':dict(f=yr(2005,2012)),'Births 2013-2021':dict(f=yr(2013,2021)),'Drop 2004-2011 births':dict(f=lambda d:~d.year.between(2004,2011)),
 'Control: number of women 15-49':dict(c=['lwom']),'Control: past income, earnings, UI, house prices':dict(c=['linc','learn','lui','lhpi']),'Eight lags of births and permits':dict(nl=8),'Past permits weighted separately for each year':dict(fl=True),'Past permits weighted by year, CZ x year FE':dict(fl=True,fe=('cz#year',)),'No control for past permits':dict(past=False),'Winsorize permits at 99th pct':dict(win=True)}
def spec(a):
    n,y,v=a; k=dict(SP[n]); d=rpanel(); m=k.pop('m',lambda d:d.main)(d)&d.year.between(1991,2025); f=k.pop('f',None); c=k.pop('c',[])
    if f: m&=f(d)
    x=lags(d,c,4,0 if c==['lwom'] else 1); return ('spec',n,y,v)+est(d,y,v,m,x=x,**k)
def placebo(a):
    n,y,v=a; d=rpanel(); m=Sm(d)
    if n.startswith('Placebo: deaths'): return ('spec',n,y,v)+est(d,'lsmr',v,m)
    d['proj']=proj(d); ct=lags(d,['s_u1','s_u24','s_u5'],4)+lags(d,[y],5,0); d['dy']=100*sum(shift(d,v,-j) for j in range(0,5))/d.hu_l1; r=fit(d[m],'dy',['proj'],fe=('st#year',),ctrl=ct); return ('fore','Births forecastable from the ages of women already there',y,v,r['b']['proj']*.1,r['se']['proj']*.1,np.nan,r['n'],r['G'])
def het(a):
    kind,y,v=a; d=rpanel(); L={'density':('Under 50,000 women 15-49','50,000+ women 15-49'),'gfr0':('Low initial GFR','High initial GFR'),'price':('Lower-income counties (2000)','Higher-income counties (2000)')}[kind]
    if kind=='density': q=d.fips.map(d[d.year==1991].set_index('fips').x_w1549)>=50000
    if kind=='gfr0': g=d[d.year.isin([1991,1992,1993])].groupby('fips').gfr.mean(); q=d.fips.map(g)>g[d[d.main].fips.unique()].median()
    if kind=='price': g=d[d.year==2000].set_index('fips').inc_pc; q=d.fips.map(g)>g[d[d.main].fips.unique()].median()
    return [('het',L[s],y,v)+est(d.copy(),y,v,Sm(d)&(q==bool(s))) for s in (0,1)]
def cz(a):
    y,v=a; d=aggp('cz'); d['lcbr']=np.log(d.births/d.x_pop); d['lbirths']=np.log(d.births); d['u24']=d.u2+d.u34; d['s_u24']=100*d.u24/d.hu_l1; return ('cz','Whole commuting zones',y,v)+est(d,y,v,d.main&d.year.between(1991,2025))
def natl():
    p='data/natl_gfr_group.csv'
    if not os.path.exists(p):                                          # national births per 1,000 women 15-49 by group: NCHS births over SEER/Census women
        T='raw/births_by_group/'; b=pd.read_parquet(T+'births_race.parquet'); b=b[b.version=='allocated']; q=pd.read_parquet(T+'pop_female_single_age.parquet'); q=q[q.age.between(15,49)]; q=q.groupby(['scheme','year','group'])['pop'].sum().unstack()
        B=b.assign(g=np.where(b.group=='HISP','h',np.where(b.group=='NHB','b','o'))).groupby(['scheme','year','g']).births.sum().unstack(); G=pd.DataFrame({'hispanic':1000*B.h/q.hisp,'black':1000*B.b/q.nhb,'other':1000*B.o/(q.total-q.hisp-q.nhb)}).dropna().reset_index(); G=G[((G.scheme=='bridged')&(G.year<=2014))|((G.scheme=='single')&(G.year>=2015))].drop(columns='scheme').round(3); G.to_csv(p,index=False)
    return pd.read_csv(p).set_index('year')
def shift_share(a):
    """instrument = county's 1990 population shares by group x national birth rates of those groups (mean of the two calendar years in each fiscal year), county FE + state x year FE"""
    kind,y,v,fe=a; d=rpanel(); w=pd.read_parquet('data/c_women.parquet',columns=['fips','year','pop','black','hisp']+['w%d'%k for k in range(15,50,5)]); s=w[w.year.between(1990,1991)].groupby('fips')[['pop','black','hisp']].sum(); G=natl(); G=(G+G.shift(1))/2
    if kind=='group': h=d.fips.map(s.hisp/s['pop']); b=d.fips.map(s.black/s['pop']); d['z']=np.log(h*d.year.map(G.hispanic)+b*d.year.map(G.black)+(1-h-b).clip(lower=0)*d.year.map(G.other))
    if kind=='age':                                             # ages of the women who lived there ten years before, each ten years older, at fixed 2005 rates
        a=pd.read_parquet('data/c_asfr_us.parquet'); a=a[a.year==2005].set_index('final_age'); a=a.births/a['pop']; L=lambda c: shift(d,c,10); P=[L('x_p0014')/6]*2+[L(WA[i]) for i in range(5)]; d['z']=np.log(sum(p*a[q] for p,q in zip(P,range(15,50,5)))/sum(P))
    return ('ss',{'group':'National birth trends by ethnic group','age':'Ages of the women who lived there ten years before'}[kind]+(' (CZ x year)' if 'cz#year' in fe else ''),y,v)+est(d,y,v,Sm(d),fe=fe,z='z')
def total(a): kd,y,v=a; d=rpanel(); return (kd,y,v)+est(d,y,v,Sm(d),fl=kd!='base',x=lags(d,['lwom'],5,0) if kd=='flex, women held constant' else ())
if __name__=='__main__' and sys.argv[1:]==['total']:               # baseline and year-weighted versions for the third page, all homes included
    with ProcessPoolExecutor(WORK) as ex: R=list(ex.map(total,[(k,y,v) for k in ('base','flex','flex, women held constant') for y in OY for v in ('u1','u5','utot')]))
    o=pd.DataFrame(R,columns=['kind','y','v','b','se','F','n','G']); o.to_csv('output/r8_total.csv',index=False); print(o.round(3).to_string())
elif __name__=='__main__':
    natl(); P=['Placebo: deaths in place of births','fore']; VV=('u1','u5')
    with ProcessPoolExecutor(WORK) as ex:
        F=[ex.submit(spec,(n,y,v)) for n in SP for y in OY for v in VV]+[ex.submit(placebo,(n,y,v)) for n in P for y in OY for v in VV]+[ex.submit(cz,(y,v)) for y in OY for v in VV]+[ex.submit(shift_share,(k,y,v,fe)) for k in ('group','age') for fe in (('st#year','fips'),('cz#year','fips')) for y in OY for v in VV]; Q=[ex.submit(het,(k,y,v)) for k in ('density','gfr0','price') for y in OY for v in VV]
        R=[f.result() for f in F]+sum([q.result() for q in Q],[])
    o=pd.DataFrame(R,columns=['set','spec','y','v','b','se','F','n','G']); o['p']=[pval(b,s,g) for b,s,g in zip(o.b,o.se,o.G)]; o.to_csv('output/r8_robust.csv',index=False); o['t']=[f'{b:.2f}{star(p)}({s:.2f})' for b,p,s in zip(o.b,o.p,o.se)]
    pd.set_option('display.width',250); print(o.pivot_table(index=['set','spec'],columns=['v','y'],values='t',aggfunc='first',sort=False).to_string()); print(o[o.set=='ss'][['spec','y','v','F','n']].round(1).to_string())
