"""Merge components into the analysis panel: data/panel.parquet (county x year) and data/panel_public.csv"""
import numpy as np, pandas as pd, zipfile, io
O='data/'; W=['w15','w20','w25','w30','w35','w40','w45']
bi=pd.read_parquet(O+'c_births.parquet'); de=pd.read_parquet(O+'c_deaths.parquet'); wo=pd.read_parquet(O+'c_women.parquet')
pe=pd.read_parquet(O+'c_permits.parquet'); hu=pd.read_parquet(O+'c_hu.parquet'); us=pd.read_parquet(O+'c_usac.parquet')
c20=pd.read_parquet(O+'c_hu2020c.parquet').set_index('fips').hu; hp=pd.read_parquet(O+'c_hpi.parquet'); be=pd.read_parquet(O+'c_bea_CAINC1.parquet').merge(pd.read_parquet(O+'c_bea_CAINC30.parquet'),on=['fips','year'],how='outer')
# ---- housing stock, July 1 each year 1980-2025 ----
U=us.set_index('fips'); P=hu.pivot_table(index='fips',columns=['v','year'],values='hu'); S=pd.DataFrame(index=P.index)
h80=U.hu1980.reindex(S.index); h90=U.hu1990.reindex(S.index); i00=P['I00'][2000]
for y in range(1980,1990): S[y]=h80+(h90-h80)*(y-1980)/10
for y in range(1990,2000): S[y]=h90+(i00-h90)*(y-1990)/10.25
for y in range(2000,2010): S[y]=P['I00'][y]
b10=P['V2020'][2010]; e20=P['V2020'][2020]; t20=P['V2025'][2020]
for y in range(2010,2020): S[y]=P['V2020'][y]*(1+(t20/e20-1)*(y-2010)/10)      # rebased to hit the 2020 census-based level
for y in range(2020,2026): S[y]=P['V2025'][y]
S[S<=0]=np.nan
for y in range(1989,1979,-1): S[y]=S[y].fillna(S[1990])
hu_l=S.stack().rename('hu').reset_index(); hu_l.columns=['fips','year','hu']
# ---- fertility ----
w=wo.copy(); w['w1549']=w[W].sum(axis=1); w=w.sort_values(['fips','year'])
base=w[['fips','year','pop','w1549','m1549','p0014','p5064','p6574','p7584','p85']+W]
nx=base.copy(); nx['year']+=1; e=base.merge(nx,on=['fips','year'],suffixes=('','_p'),how='left')
for c in ['pop','w1549','m1549','p0014','p5064','p6574','p7584','p85']+W: e['x_'+c]=e[[c,c+'_p']].mean(axis=1,skipna=False)   # mean of the two July-1 populations = exposure in fy
e=e[['fips','year']+[c for c in e if c.startswith('x_')]]
a=pd.read_parquet(O+'c_asfr_us.parquet'); 
a5=a.pivot(index='year',columns='final_age',values='births'); p5=a.pivot(index='year',columns='final_age',values='pop')
a5[15]=a5[15]+a5[10]; r=(a5[[15,20,25,30,35,40,45]]/p5[[15,20,25,30,35,40,45]]); r.columns=W; r.loc[2026]=r.loc[2025]
rf=((r+r.shift(1))/2).dropna()                                                                    # fiscal-year national ASFR
d=bi.rename(columns={'fy':'year'}).merge(de.rename(columns={'fy':'year'}),on=['fips','year'],how='outer').merge(e,on=['fips','year'],how='left')
d=d[d.year.between(1991,2025)]
R=rf.reindex(d.year)[W].values; d['exp_births']=(d[['x_'+c for c in W]].values*R).sum(axis=1)
R0=rf.loc[2005,W].values; d['exp_births05']=(d[['x_'+c for c in W]].values*R0).sum(axis=1)
d['gfr']=1000*d.births/d.x_w1549; d['cbr']=1000*d.births/d.x_pop; d['sfr']=d.births/d.exp_births
d['tfr_ind']=d.sfr*(5*rf.sum(axis=1)).reindex(d.year).values                                       # indirectly standardized TFR
# expected deaths (US 2000 rates by broad age, fixed)
m=dict(x_p0014=0.0009,x_adult=0.0024,x_p5064=0.0068,x_p6574=0.0241,x_p7584=0.0567,x_p85=0.1552)
d['x_adult']=d.x_pop-d[['x_p0014','x_p5064','x_p6574','x_p7584','x_p85']].sum(axis=1); d['exp_deaths']=sum(d[k]*v for k,v in m.items()); d['smr']=d.deaths/d.exp_deaths
# ---- full frame 1980-2025 so permits lags exist ----
fr=hu_l.merge(pe.drop(columns=['src']),on=['fips','year'],how='outer').merge(d,on=['fips','year'],how='outer')
fr=fr.merge(hp,on=['fips','year'],how='left')
# BEA pools some Virginia/Hawaii counties
V={51901:(3,540),51903:(5,580),51907:(15,790,820),51911:(31,680),51913:(35,640),51918:(53,570,730),51919:(59,600,610),51921:(69,840),51923:(81,595),51929:(89,690),51931:(95,830),51933:(121,750),51939:(143,590),51941:(149,670),51942:(153,683,685),51944:(161,775),51945:(163,530,678),51947:(165,660),51949:(175,620),51951:(177,630),51953:(191,520),51955:(195,720),51958:(199,735)}
ex=[be[~be.fips.isin(list(V)+[15901])]]
for k,t in V.items():
    for q in t: x=be[be.fips==k].copy(); x['fips']=51000+q; ex.append(x)
x=be[be.fips==15901].copy(); x['fips']=15009; ex.append(x); be=pd.concat(ex).drop_duplicates(['fips','year'])
be['inc_pc']=be.inc/be.beapop*1000; be['earn_pc']=be.netearn/be.beapop*1000; be['ui_pc']=be.ui/be.beapop*1000; fr=fr.merge(be[['fips','year','inc_pc','earn_pc','ui_pc']],on=['fips','year'],how='left')
# geography
cz=pd.read_stata(io.BytesIO(zipfile.ZipFile('raw/geo/cw_cty_czone.zip').read('cw_cty_czone.dta'))); print('cz cols',list(cz.columns)); cz=cz.rename(columns={'cty_fips':'fips','czone':'cz'})[['fips','cz']]; cz['fips']=cz.fips.astype(int).replace({12025:12086,46113:46102}); cz=cz.drop_duplicates('fips').set_index('fips').cz
fr['cz']=fr.fips.map(cz); fr['st']=fr.fips//1000
print('no CZ:',[int(q) for q in sorted(fr[fr.cz.isna()].fips.unique())][:60])
U90=U[['sfd_1990','sfa_1990','duplex_1990','mf34_1990','mf59_1990','mf1019_1990','mf2049_1990','mf50_1990','mobile_1990']]; 
fr=fr[fr.st<=56].sort_values(['fips','year'])
ty=['u1','u2','u34','u5']; anyp=fr[ty].notna().any(axis=1)
for c in ty: fr[c]=fr[c].astype(float).where(fr[c].notna(),np.where(anyp,0.0,np.nan))      # HUD leaves zero cells blank (types sum exactly to the total)
fr=fr.sort_values(['fips','year'])
fr['utot']=fr[['u1','u2','u34','u5']].sum(axis=1,min_count=1); fr['rep']=fr[['r1','r2','r34','r5']].sum(axis=1,min_count=1)
fr['hu_l1']=fr.groupby('fips').hu.shift(1).fillna(fr.hu)
for c in ['u1','u2','u34','u5','utot']: fr['s_'+c]=100*fr[c]/fr.hu_l1        # permits as % of the existing stock
# large vs small apartment buildings: allocate 5+ units by the county-year's mean building size
fr['bsize5']=fr.u5/fr.b5.replace(0,np.nan)
nm=pd.read_csv('raw/births/co-est2020-alldata.csv',encoding='latin1',usecols=['SUMLEV','STATE','COUNTY','STNAME','CTYNAME']); nm=nm[nm.SUMLEV==50]; nm['fips']=nm.STATE*1000+nm.COUNTY; nm=nm.drop_duplicates('fips').set_index('fips')
fr['name']=fr.fips.map(nm.CTYNAME); fr['state']=fr.fips.map(nm.STNAME)
# coverage: do permits explain the change in the census housing count?
def cov(y0,y1,a,b): 
    s=fr[fr.year.between(y0,y1)].groupby('fips').utot.sum(); g=(b-a); return pd.DataFrame({'perm':s,'dhu':g,'base':a})
C90=cov(1990,1999,U.hu1990,U.hu2000); C20=cov(2010,2019,pd.read_parquet(O+'c_hu2010c.parquet').set_index('fips').hu,c20); C00=cov(2000,2009,U.hu2000,pd.read_parquet(O+'c_hu2010c.parquet').set_index('fips').hu)
for n,C in (('90s',C90),('00s',C00),('10s',C20)):
    C=C.dropna(); x=C.perm/C.base; y=C.dhu/C.base; k=C.base>20000; b=np.polyfit(x[k],y[k],1,w=np.sqrt(C.base[k])); print(n,'permits',int(C.perm.sum()),'dHU',int(C.dhu.sum()),'corr(all)',round(x.corr(y),3),'corr(>20k units)',round(x[k].corr(y[k]),3),'slope,int',b.round(3))
fr['cov30']=fr.fips.map(((C90.perm+C00.perm+C20.perm)/(c20-U.hu1990)))
z=fr[fr.year.between(1985,2025)].groupby('fips').utot.agg(lambda s:(s.fillna(0)>0).mean()); fr['permyrs']=fr.fips.map(z)
av=fr.groupby('fips')[['x_w1549','x_pop']].mean(); fr['wt']=fr.fips.map(av.x_w1549); fr['w1991']=fr.fips.map(fr[fr.year==1991].set_index('fips').x_w1549); fr['nyr']=fr.fips.map(fr[fr.gfr.notna()].groupby('fips').size())
for c in ty+['utot']+['s_'+q for q in ty+['utot']]: 
    k=(fr.year<1990)&fr[c].isna()&(fr.permyrs>=0.9); fr.loc[k,c]=0.0
fr['main']=(fr.w1991>=5000)&(fr.permyrs>=0.9)&(fr.nyr==35)&fr.cz.notna()
fr.to_parquet(O+'panel.parquet')
g=fr[fr.year==2020]; print('counties',len(g),'main',int(g.main.sum()),'share of births in main',round(g[g.main].births.sum()/g.births.sum(),3))
q=fr[fr.year.between(1991,2025)]; T=q.groupby('year').agg(births=('births','sum'),w=('x_w1549','sum'),pop=('x_pop','sum'),u=('utot','sum'),hu=('hu_l1','sum'),n=('gfr','count')); T['gfr']=1000*T.births/T.w; T['cbr']=1000*T.births/T['pop']; T['s']=100*T.u/T.hu; print(T[['gfr','cbr','s','hu','n']].round(2).to_string())
print(q[q.main][['gfr','cbr','tfr_ind','s_utot','s_u1','s_u2','s_u34','s_u5','smr','hpi','inc_pc','earn_pc','ui_pc','cov30']].describe(percentiles=[.01,.05,.5,.95,.99]).round(3).to_string())
