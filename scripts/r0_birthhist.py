"""Long-run birth cohorts: county births in 1970, 1975, 1980, 1985, 1990 (calendar years, USA Counties VST01) and women by age 1980-89 (Census intercensal file pe-02)."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import numpy as np, pandas as pd, xlrd, importlib.util
R='raw/births80/'
sp=importlib.util.spec_from_file_location('c','scripts/01_components.py'); c=importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
b=xlrd.open_workbook(R+'VST01.xls',on_demand=True); L=[]
for n in b.sheet_names():
    s=b.sheet_by_name(n); h=[str(x) for x in s.row_values(0)]
    for y in ('70','75','80','85','90','91','95'):
        k=f'VST0101{y}D'
        if k in h:
            j,f=h.index(k),h.index('STCOU'); L+=[(int(s.cell_value(i,f)),1900+int(y),float(s.cell_value(i,j) or 0)) for i in range(1,s.nrows)]
    b.unload_sheet(n)
v=pd.DataFrame(L,columns=['fips','year','births']); v=v[(v.fips%1000>0)&(v.fips<57000)]; v=c.agg(v,['year'],['births']); print((v.groupby('year').births.sum()/1e6).round(3).to_dict())
p=pd.read_csv(R+'pe-02.csv',skiprows=5,header=0); p.columns=['year','fips','rs']+['a%d'%a for a in range(0,90,5)]; p['year']=pd.to_numeric(p.year,errors='coerce'); p=p[p.year.notna()&p.rs.notna()].copy(); p['fips']=pd.to_numeric(p.fips,errors='coerce'); p=p[p.fips.notna()&(p.fips%1000>0)]
A=[q for q in p if q[0]=='a']; p[A]=p[A].apply(lambda s:pd.to_numeric(s.astype(str).str.replace(',',''),errors='coerce'))
fem=p.rs.str.lower().str.contains('female'); p['pop']=p[A].sum(axis=1); p['w1549']=np.where(fem,p[['a15','a20','a25','a30','a35','a40','a45']].sum(axis=1),0.0)
w=p.groupby(['fips','year'],as_index=False)[['pop','w1549']].sum(); w=c.agg(w.astype({'year':int}),['year'],['pop','w1549']); print((w.groupby('year')[['pop','w1549']].sum()/1e6).round(2).to_string())
o=v.merge(w,on=['fips','year'],how='outer'); o.to_parquet('data/c_birthhist.parquet')
f=pd.read_parquet('data/panel.parquet',columns=['fips','year','births','x_w1549']); q=v[v.year.isin([1991,1995])].merge(f,on=['fips','year'],suffixes=('','_fy')).dropna(); print('calendar vs fiscal births corr',round(np.log(q.births.clip(1)).corr(np.log(q.births_fy.clip(1))),5),len(q)); print('counties',o.fips.nunique())
