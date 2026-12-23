"""Outside shock to births: travel distance to the nearest abortion provider (Myers Abortion Facility Database, county by month, 2009-2026). Used for births to June 2021, before the state bans."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
from x4_agg import DIV
def dist():
    p='data/c_abdist.parquet'
    if os.path.exists(p): return pd.read_parquet(p)
    a=pd.read_csv('raw/abortion/access_countyxmonth.csv',usecols=['origin_fips_code','origin_population','year','month','distance_origintodest']); a.columns=['fips','pop','year','month','dist']
    import importlib.util; sp=importlib.util.spec_from_file_location('c','scripts/01_components.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
    a['fips']=c.H(a.fips); a['x']=a.year*12+a.month-1
    a['fy']=(a.x+7+6)//12; a['w']=a['pop'].fillna(1).clip(lower=1); a['d']=a.dist.clip(upper=300)/100     # births follow abortions sought about 7 months earlier: fiscal year t = December t-2 to November t-1
    a=a[a.dist.notna()]; g=a.assign(dw=a.d*a.w).groupby(['fips','fy'])[['dw','w']].sum(); n=a.groupby(['fips','fy']).x.nunique(); o=pd.DataFrame({'dist':g.dw/g.w,'mo':n}).reset_index(); o=o[o.mo==12].rename(columns={'fy':'year'}); o.to_parquet(p); return o
def job(a):
    y,v,fe,h=a; d=rpanel().merge(dist()[['fips','year','dist']],on=['fips','year'],how='left').sort_values(['fips','year']).reset_index(drop=True); d['div']=d.st.map(DIV); m=d.main&d.year.between(2010,2021); d['ly']=100*d[y]; d['dy']=100*sum(shift(d,v,-j) for j in range(0,h+1))/d.hu_l1; s=d[m].dropna(subset=['dy','ly','dist'])
    f=fit(s,'ly',['dist'],fe=fe); q=fit(s,'dy',['dist'],fe=fe); r=fitiv(s,'dy',['ly'],['dist'],fe=fe); return y,v,'+'.join(fe),h,f['b']['dist'],f['se']['dist'],q['b']['dist'],q['se']['dist'],10*r['b']['ly'],10*r['se']['ly'],r['F']['ly'],r['n'],r['G']
if __name__=='__main__':
    dist()
    with ProcessPoolExecutor(WORK) as ex: R=list(ex.map(job,[(y,v,fe,h) for y in OY for v in ('u1','u5') for fe in (('fips','st#year'),('fips','div#year')) for h in (4,2)],chunksize=2))
    o=pd.DataFrame(R,columns=['y','v','fe','h','first','first_se','rf','rf_se','iv','iv_se','F','n','G']); o.to_csv('output/r4_abortion.csv',index=False); print(o.round(3).to_string())
