"""Shock event studies re-run without hurricane/fire counties (Katrina parishes and counties, Butte CA), both as events and as controls."""
import sys; sys.path.insert(0,'scripts')
import x5_shocks as X; from lib import *; import lib
from concurrent.futures import ProcessPoolExecutor
DIS=[22071,22087,22075,22051,22103,22023,28045,28047,28059,6007]
def job(a):
    ty,sg,yy=a; P=lib.panel(); X.panel=lambda: P[~P.fips.isin(DIS)].reset_index(drop=True); ev=X.detect(ty,sg); s=X.stack(ev,ty)
    h=s.pivot_table(index=['coh','fips','st','tr','wt'],columns='k',values='lhpi').reset_index(); h['g']=100*(h[3]-h[-1]); c=h[h.tr==0].dropna(subset=['g']).groupby(['coh','st']).apply(lambda q:np.average(q.g,weights=q.wt),include_groups=False).rename('cg'); h=h[h.tr==1].merge(c.reset_index(),on=['coh','st'],how='left'); h['rel']=h.g-h.cg
    K=h.coh.astype(str)+'_'+h.fips.astype(str); sup=set(K[h.rel<=0]); dem=set(K[h.rel>0]); out=[]
    for n,mk in {'all':np.ones(len(s),bool),'supply-like':(s.tr==0)|s.cf.isin(sup),'demand-like':(s.tr==0)|s.cf.isin(dem),'events 1992-2006':(s.coh<=2006),'events 2007-2020':(s.coh>=2007)}.items():
        for y in yy:
            pts,su=X.es(s[mk],y); nt=s[mk&(s.tr==1)].cf.nunique(); out.append((ty,sg,n,y,nt,*su['pre'],*su['post25'],*su['post68'],su['G'],pts))
    return out
if __name__=='__main__':
    J=[(t,g,y) for t,g in (('SF',1),('MF5',1),('MM',1),('TOT',-1)) for y in (('r','lhu'),('lgfr','lcbr'),('lbirths','lsfr'))]
    with ProcessPoolExecutor(7) as ex: R=sum(ex.map(job,J),[])
    t=pd.DataFrame([r[:-1] for r in R],columns=['ty','sign','grp','y','nev','pre','pre_se','p25','p25_se','p68','p68_se','G']); t.to_csv('output/x5b_summary.csv',index=False)
    pd.DataFrame([(r[0],r[1],r[2],r[3],k,b,s) for r in R for k,b,s in r[-1]],columns=['ty','sign','grp','y','k','b','se']).to_csv('output/x5b_es.csv',index=False)
    for q in ('pre','p25','p68'): t[q+'_t']=[f'{b:.2f}{star(pval(b,s,g))}({s:.2f})' for b,s,g in zip(t[q],t[q+'_se'],t.G)]
    print(t[['ty','sign','grp','y','nev','pre_t','p25_t','p68_t']].sort_values(['ty','sign','y','grp']).to_string(index=False))
