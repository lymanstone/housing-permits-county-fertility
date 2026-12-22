"""Final IRFs (h=-6..10) for single-family, 2-4 units and 5+ units by building size; supply- vs demand-like split; heterogeneity."""
import sys; sys.path.insert(0,'scripts')
from lib import *
from x7_robust import build, Sm
from concurrent.futures import ProcessPoolExecutor
VS=['u1','u2','u34','u5']; CUT=15  # county-years split by average units per permitted 5+ building
def irf(a):
    y,fe,h,grp=a; d=panel(); b=d.bsize5
    if grp=='size':
        d['u24']=d.u2+d.u34; V=['u1','u24','uS','uL']; d['uS']=np.where(b<CUT,d.u5,0.0); d['uL']=np.where(b>=CUT,d.u5,0.0)
        for v in V: d['s_'+v]=(100*d[v]/d.hu_l1).where(d.year>=1990)
    else: V=VS
    d['dy']=100*(shift(d,y,-h)-d[y]); ct=[]
    for v in V:
        for j in range(1,5): d[f'{v}_l{j}']=shift(d,'s_'+v,j); ct.append(f'{v}_l{j}')
    r=fit(d[Sm(d)],'dy',['s_'+v for v in V],fe=fe,ctrl=ct); cum=np.nan
    return [(y,'+'.join(fe),grp,h,v,r['b']['s_'+v],r['se']['s_'+v],r['G']) for v in V]
def split(a):
    kind,h,y=a; d=panel(); V=['u1','u5']; d['u5x']=d.u5
    if kind=='hpi':
        d['g']=shift(d,'lhpi',-3)-shift(d,'lhpi',1); q=d[Sm(d)&d.g.notna()]; m=q.assign(gw=q.g*q.wt).groupby(['st','year'])[['gw','wt']].sum(); mm=(m.gw/m.wt).rename('mg').reset_index(); d=d.merge(mm,on=['st','year'],how='left').sort_values(['fips','year']).reset_index(drop=True); d['hi']=np.where(d.g.isna()|d.mg.isna(),np.nan,(d.g>d.mg)*1.0); lab=('Relative prices fell (supply-like)','Relative prices rose (demand-like)')
    if kind=='density': d['hi']=(d.fips.map(d[d.year==1991].set_index('fips').x_w1549)>=50000)*1.0; lab=('Under 50,000 women 15-49','50,000+ women 15-49')
    if kind=='gfr0': 
        g=d[d.year.isin([1991,1992,1993])].groupby('fips').gfr.mean(); q=g[d[d.main].fips.unique()].median(); d['hi']=(d.fips.map(g)>q)*1.0; lab=('Low initial GFR','High initial GFR')
    if kind=='price':
        g=d[d.year==2000].set_index('fips').inc_pc; q=g[d[d.main].fips.unique()].median(); d['hi']=(d.fips.map(g)>q)*1.0; lab=('Lower-income counties (2000)','Higher-income counties (2000)')
    d,en,ins,ct=build(d,y,VS,h=h); E,I=[],[]
    for v in VS:
        for s in (0,1): d[f'c_{v}_{s}']=d['c_'+v]*(d.hi==s); d[f's_{v}_{s}']=d['s_'+v]*(d.hi==s); E.append(f'c_{v}_{s}'); I.append(f's_{v}_{s}')
    d['hi1']=d.hi; r=fitiv(d[Sm(d)&d.hi.notna()],'dy',E,I,fe=('st#year',),ctrl=ct+['hi1']); V=r['V']; out=[]
    for v in VS:
        df=r['b'][f'c_{v}_1']-r['b'][f'c_{v}_0']; sd=np.sqrt(V.loc[f'c_{v}_1',f'c_{v}_1']+V.loc[f'c_{v}_0',f'c_{v}_0']-2*V.loc[f'c_{v}_1',f'c_{v}_0'])
        out+=[(kind,y,h,v,lab[s],r['b'][f'c_{v}_{s}'],r['se'][f'c_{v}_{s}'],pval(df,sd,r['G']),r['n']) for s in (0,1)]
    return out
if __name__=='__main__':
    HZ=[-6,-5,-4,-3,-2,-1,1,2,3,4,5,6,7,8,9,10]; J=[(y,f,h,g) for y in ('lgfr','lcbr','lbirths','lsfr') for f in (('st#year',),('cz#year',)) for h in HZ for g in ('size',)]
    with ProcessPoolExecutor(8) as ex:
        A=ex.map(irf,J,chunksize=4); B=ex.map(split,[(k,h,y) for k in ('hpi','density','gfr0','price') for h,y in ((4,'lgfr'),(4,'lcbr'),(4,'lbirths'),(4,'lsfr'),(7,'lgfr'))]); A=sum(A,[]); B=sum(B,[])
    a=pd.DataFrame(A,columns=['y','fe','grp','h','v','b','se','G']); a['p']=[pval(x,s,g) for x,s,g in zip(a.b,a.se,a.G)]; a.to_csv('output/x8_irf.csv',index=False); a['t']=[f'{x:.2f}{star(p)}' for x,p in zip(a.b,a.p)]; print(a[a.grp=='size'].pivot_table(index=['y','fe','v'],columns='h',values='t',aggfunc='first').to_string())
    b=pd.DataFrame(B,columns=['kind','y','h','v','grp','b','se','p_diff','n']); b.to_csv('output/x8_het.csv',index=False); print(b[b.v.isin(['u1','u5'])].round(3).to_string(index=False))
