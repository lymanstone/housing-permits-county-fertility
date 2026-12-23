"""Long lags: permits up to 28 years after a rise in births (births 1995-2025, permits to 2025), and cohorts born 1970-2015 against permits up to 39 years later."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
def lp(a):
    y,h,wom=a; d=rpanel(); ct=lags(d,[y],4)+lags(d,['s_u1','s_u24','s_u5'],4)+(lags(d,['lwom'],5,0) if wom else []); out=[]
    for v in ('u1','u5','utot'):
        d['dy']=shift(d,'s_'+v,-h); r=fit(d[Sm(d)],'dy',[y],fe=('st#year',),ctrl=ct); out.append(('annual, women held constant' if wom else 'annual',y,h,v,r['b'][y]*.1,r['se'][y]*.1,r['n'],r['G'],int(d[Sm(d)].dropna(subset=['dy',y]+ct).year.nunique())))
    return out
def cohort(a):
    """births per 1,000 people in the cohort's year, given the rate five years before; permits averaged over five-year windows"""
    lag,cbr=a; h=pd.read_parquet('data/c_birthhist.parquet'); d=rpanel(); m=d[d.main].drop_duplicates('fips').set_index('fips'); b=h.pivot(index='fips',columns='year',values='births'); p=h.pivot(index='fips',columns='year',values='pop'); q=d.pivot(index='fips',columns='year',values='births'); x_=d.pivot(index='fips',columns='year',values='x_pop'); R={}
    r7=pd.read_parquet('data/c_birthrate7075.parquet').set_index('fips')
    for y in (1970,1975): R[y]=r7[f'cbr{y}']
    for y in (1980,1985): R[y]=1000*b[y]/p[y]
    R[1990]=1000*b[1990]/x_[1991]
    for y in range(1995,2016,5): R[y]=1000*q[[y,y+1]].sum(axis=1)/x_[[y,y+1]].sum(axis=1)
    R={y:v.where(v.between(5,45)) for y,v in R.items()}                 # a few printed rates for 1970 and 1975 are impossible
    C=sorted(R); S={v:d.pivot(index='fips',columns='year',values='s_'+v) for v in ('u1','u5','utot')}; L=[]
    for i,c in enumerate(C):
        ys=[c+lag+j for j in range(5)]
        if i==0 or ys[0]<1981 or ys[-1]>2025: continue
        z=pd.DataFrame({v:S[v][ys].mean(axis=1) for v in S}); z['x']=np.log(R[c].where(R[c]>0)); z['x1']=np.log(R[C[i-1]].where(R[C[i-1]]>0)); z['fips']=z.index; z['year']=c; L.append(z)
    z=pd.concat(L); z=z[z.fips.isin(m.index)].reset_index(drop=True); z['st']=z.fips.map(m.st); z['wt']=z.fips.map(m.wt); out=[]
    for v in S: r=fit(z,v,['x'],fe=('st#year',),ctrl=['x1']); out.append(('cohort','lcbr',lag,v,r['b']['x']*.1,r['se']['x']*.1,r['n'],r['G'],z.year.nunique()))
    return out
def rate7075():
    p='data/c_birthrate7075.parquet'
    if os.path.exists(p): return
    import xlrd, importlib.util; sp=importlib.util.spec_from_file_location('c','scripts/01_components.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c); o={}
    for f in ('VST01','VST02'):
        if not os.path.exists(f'raw/births80/{f}.xls'): continue
        b=xlrd.open_workbook(f'raw/births80/{f}.xls',on_demand=True)
        for n in b.sheet_names():
            s=b.sheet_by_name(n); h=[str(x) for x in s.row_values(0)]
            for y in ('70','75'):
                if f'VST0201{y}D' in h: j,k=h.index(f'VST0201{y}D'),h.index('STCOU'); o['cbr19'+y]={int(s.cell_value(i,k)):float(s.cell_value(i,j) or 0) for i in range(1,s.nrows)}
            b.unload_sheet(n)
    d=pd.DataFrame(o); d.index.name='fips'; d=d.reset_index(); d=d[(d.fips%1000>0)&(d.fips<57000)]; d['fips']=c.H(d.fips); d=d.groupby('fips',as_index=False).mean(); print(d.describe().round(1).to_string()); d.to_parquet(p)
if __name__=='__main__':
    rate7075()
    with ProcessPoolExecutor(WORK) as ex: A=ex.map(lp,[(y,h,0) for y in OY for h in range(0,29)]+[('lbirths',h,1) for h in range(0,29)],chunksize=3); B=ex.map(cohort,[(l,0) for l in range(0,40,5)]); R=sum(A,[])+sum(B,[])
    o=pd.DataFrame(R,columns=['kind','y','h','v','b','se','n','G','years']); o.to_csv('output/r2_long.csv',index=False); o['t']=[f'{b:.3f}{star(pval(b,s,g))}' for b,s,g in zip(o.b,o.se,o.G)]; q=o[(o.kind!='cohort')&(o.h%2==0)]; print(q.pivot_table(index=['kind','y','v'],columns='h',values='t',aggfunc='first').to_string()); q=o[o.kind=='cohort']; print(q.pivot_table(index='v',columns='h',values='t',aggfunc='first').to_string()); print(q.groupby('h')[['n','years']].first().T.to_string())
