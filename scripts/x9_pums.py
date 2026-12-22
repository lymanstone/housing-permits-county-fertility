"""ACS PUMS 2015-2019: births, women and household size by structure type and building age (mechanism / accounting benchmark). AHS 2023: national stock by type."""
import sys, zipfile; import pandas as pd, numpy as np
from concurrent.futures import ProcessPoolExecutor
RP='../remote_work_fertility/raw/pums/'; HP='../bedroom_elasticity/data/hu_%d.parquet'
def one(y):
    z=zipfile.ZipFile(f'{RP}{y}/csv_pus.zip'); L=[]
    for n in [n for n in z.namelist() if n.lower().endswith('.csv')]:
        L.append(pd.read_csv(z.open(n),usecols=['SERIALNO','SEX','AGEP','FER','PWGTP','MIG','MAR'],dtype={'SERIALNO':str},engine='c'))
    p=pd.concat(L); z=zipfile.ZipFile(f'{RP}{y}/csv_hus.zip')
    h=pd.concat([pd.read_csv(z.open(n),usecols=['SERIALNO','BLD','YBL','NP','WGTP','MV'],dtype={'SERIALNO':str}) for n in z.namelist() if n.lower().endswith('.csv')]).rename(columns={'SERIALNO':'serial','BLD':'bld','YBL':'built','NP':'np','WGTP':'wgtp','MV':'mvd'}); h=h[h.bld.notna()]

    if p.SERIALNO.isin(h.serial).mean()<.5: p['SERIALNO']=p.SERIALNO.str.lstrip('0'); h['serial']=h.serial.str.lstrip('0')
    m=p.merge(h[['serial','bld','built','np','wgtp','mvd']],left_on='SERIALNO',right_on='serial',how='inner')
    b0=h.built.value_counts().sort_index().to_dict()
    def grp(d): 
        t=pd.cut(d.bld.astype(float),[0,1,2,3,4,5,7,8,9,10],labels=['Mobile home','Single-family detached','Single-family attached','Duplex','3-4 units','5-19 units','20-49 units','50+ units','Other']); return t
    m['type']=grp(m); h['type']=grp(h); yb=lambda c: np.where(c>=9,c+1996,np.where(c==8,2002,1980)); m['age']=y-yb(m.built.astype(float)); h['age']=y-yb(h.built.astype(float))
    cut=lambda a: pd.cut(a,[-5,2,5,10,100],labels=['0-2','3-5','6-10','older']); m['ba']=cut(m.age); h['ba']=cut(h.age)
    w=m[(m.SEX==2)&m.AGEP.between(15,49)].copy(); w['ag']=(w.AGEP//5)*5; w['b']=(w.FER==1)*w.PWGTP; w['mv']=(w.MIG!=1)*w.PWGTP; w['mar']=(w.MAR==1)*w.PWGTP
    a=w.groupby(['type','ba','ag'],observed=True)[['b','PWGTP','mv','mar']].sum().reset_index(); a['n']=w.groupby(['type','ba','ag'],observed=True).size().values
    pt=m.groupby(['type','ba'],observed=True).PWGTP.sum().rename('pop').reset_index(); hh=h[h.np>0].groupby(['type','ba'],observed=True).wgtp.sum().rename('occ').reset_index(); al=h.groupby(['type','ba'],observed=True).wgtp.sum().rename('units').reset_index()
    return y,a.assign(year=y),pt.merge(hh).merge(al).assign(year=y),b0,len(p),len(m)
def ahs():
    z=zipfile.ZipFile('raw/housing/ahs2023n.zip'); n=[n for n in z.namelist() if n.lower().endswith('.csv')][0]; hd=pd.read_csv(z.open(n),nrows=0).columns; use=[c for c in hd if c in('BLD','WEIGHT','YRBUILT','INTSTATUS','NUMYNGKIDS','NUMOLDKIDS','NUMPEOPLE')]
    d=pd.read_csv(z.open(n),usecols=use,dtype=str); 
    for c in d: d[c]=pd.to_numeric(d[c].str.strip("'"),errors='coerce')
    return d
if __name__=='__main__':
    with ProcessPoolExecutor(6) as ex:
        A=ex.submit(ahs); R=list(ex.map(one,range(2015,2020))); d=A.result()
    for r in R: print(r[0],'persons',r[4],'matched',r[5],'built codes',list(r[3].items())[-3:])
    a=pd.concat([r[1] for r in R]); u=pd.concat([r[2] for r in R]); a.to_parquet('data/pums_births.parquet'); u.to_parquet('data/pums_units.parquet')
    nat=a.groupby('ag')[['b','PWGTP']].sum(); r0=nat.b/nat.PWGTP; a['exp']=a.ag.map(r0)*a.PWGTP
    def tab(k):
        t=a.groupby(k,observed=True)[['b','PWGTP','exp','mv','mar','n']].sum().join(u.groupby(k,observed=True)[['pop','occ','units']].sum()); t['gfr']=1000*t.b/t.PWGTP; t['age_std_ratio']=t.b/t.exp; t['births_per_100_units']=100*t.b/t.units; t['women_per_unit']=t.PWGTP/t.units; t['moved_last_yr']=t.mv/t.PWGTP; t['married']=t.mar/t.PWGTP; return t[['gfr','age_std_ratio','births_per_100_units','women_per_unit','moved_last_yr','married','n']].round(3)
    T1=tab(['type']); T2=tab(['type','ba']); T3=tab(['ba']); print(T1.to_string()); print(T2.to_string()); print(T3.to_string()); print('all',1000*a.b.sum()/a.PWGTP.sum(),100*a.b.sum()/u.units.sum()); T2.to_csv('output/x9_pums.csv'); T1.to_csv('output/x9_pums_type.csv')
    lab={1:'Mobile',2:'SF detached',3:'SF attached',4:'2',5:'3-4',6:'5-9',7:'10-19',8:'20-49',9:'50+',10:'Other'}; NA=dict(g=1000*a.b.sum()/a.PWGTP.sum(),w=a.PWGTP.sum()/u.units.sum()); B=T2.reset_index(); B['bench']=100*np.log(1+.01*B.women_per_unit/NA['w']*0+(.01*B.women_per_unit/NA['w'])*(B.gfr/NA['g']-1)/(1+.01*B.women_per_unit/NA['w'])); print('Accounting benchmark: % change in GFR if stock rises 1% with units of this type/age, all occupants from outside'); print(B.pivot(index='type',columns='ba',values='bench').round(3).to_string()); B.to_csv('output/x9_bench.csv',index=False)
    k=d.BLD.map(lab); print('AHS 2023 stock (000s)',(d.WEIGHT.groupby(k).sum()/1e3).round(0).to_dict(),'total',round(d.WEIGHT.sum()/1e6,2)); d['kid']=d.NUMYNGKIDS>0
    o=d[d.NUMPEOPLE>0]; print('AHS share of occupied units with a child under 6, by type x built 2015+'); q=o.assign(t=o.BLD.map(lab),new=o.YRBUILT>=2015); print(q.groupby(['t','new']).apply(lambda s:pd.Series(dict(share=np.average(s.kid,weights=s.WEIGHT),n=len(s))),include_groups=False).unstack().round(3).to_string()); (d.WEIGHT.groupby(k).sum()).to_csv('output/x9_ahs_stock.csv')
