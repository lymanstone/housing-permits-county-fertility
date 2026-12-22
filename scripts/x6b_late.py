"""Later-window check for the older reforms: GFR gap from year 9 after the reform to 2025, same synthetic control and placebo rules as x6."""
import sys; sys.path.insert(0,'scripts')
from x6_reforms import *
def late(a):
    i,y=a
    nm,u,yr,mg,sg,note=CASES[i]; d=base(); st=isinstance(u,int); yrs=np.arange(1991,2026); treated_st={34,12,6,41}
    if st:
        U={s:aggu(d,f) for s,f in d[d.permyrs>=.5].groupby('st')}; T=U.pop(u); don={s:q for s,q in U.items() if s not in (treated_st-{u}) and s not in(2,11,15)}
    else:
        T=aggu(d,d[d.fips.isin(u)]); allc={f for c in CASES if not isinstance(c[1],int) for f in c[1]}; q=d[d.main&(d.year==2000)&(d.wt>=40000)&~d.st.isin([f//1000 for f in u])&~d.fips.isin(allc)]; don={f:aggu(d,g) for f,g in d[d.fips.isin(q.fips)].groupby('fips')}
    Y=T[y].reindex(yrs).values.astype(float); D=np.column_stack([don[n][y].reindex(yrs).values.astype(float) for n in don]); D=D[:,~np.isnan(D).any(0)]; pre=(yrs<yr)&(yrs>=yr-18); post=yrs>=yr+9; gap,_=sc(Y,D,pre,.05); est=gap[post].mean()-gap[pre].mean(); rm=np.sqrt((gap[pre]**2).mean()); pl=[]
    for j in range(D.shape[1]): g2,_=sc(D[:,j],np.delete(D,j,1),pre,.05); pl.append((g2[post].mean(),np.sqrt((g2[pre]**2).mean())))
    pl=np.array(pl); good=pl[:,1]<=max(rm*3,np.median(pl[:,1])); e=np.abs(pl[good,0]); last=yrs>=2022; return nm,y,yr,f'{yr+9}-2025',est,(1+(e>=abs(est)).sum())/(1+good.sum()),float(np.quantile(e,.9)),int(good.sum())
if __name__=='__main__':
    I=[i for i,c in enumerate(CASES) if c[2]<=2014]
    with ProcessPoolExecutor(7) as ex: R=list(ex.map(late,[(i,y) for y in ('lgfr','lcbr','lbirths','lsfr') for i in I]))
    t=pd.DataFrame(R,columns=['case','y','year','window','est','p','band','n_placebo']); t.to_csv('output/x6b_late.csv',index=False); print(t.round(2).to_string())
