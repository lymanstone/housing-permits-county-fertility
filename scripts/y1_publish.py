"""Turns the result tables in output/ into the JSON files behind the results page, and writes the public county-year CSV."""
import pandas as pd, numpy as np, json, os, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); O='output/'; P='publish/'
from scipy.stats import t as T
def star(p): return '***' if p<.01 else '**' if p<.05 else '*' if p<.1 else ''
def save(n,df,code,inp):
    rows=json.loads(df.to_json(orient='records',double_precision=4)); meta=[{'label':c,'value':open('scripts/'+c,encoding='utf8').read(),'type':'code','lang':'python'} for c in code]+[{'label':'Input','value':i} for i in inp]
    json.dump({'rows':rows,'meta':meta},open(P+n+'.json','w',encoding='utf8')); print(n,len(rows),os.path.getsize(P+n+'.json')//1024,'KB')
ci=lambda b,s,G:(b-T.ppf(.975,G-1)*s,b+T.ppf(.975,G-1)*s)
F=[]; fact=lambda k,v,w: F.append(dict(key=k,value=round(float(v),2),what=w))
OY=['lgfr','lcbr','lbirths','lsfr']; NM={'lgfr':'GFR','lcbr':'crude birth rate','lbirths':'births','lsfr':'age-standardized fertility'}  # the four outcomes a reader can pick
# 1 IRFs
a=pd.read_csv(O+'x8_irf.csv'); a=a[a.grp=='size'].copy(); a['lo'],a['hi']=ci(a.b,a.se,a.G); z=a[a.h==1].assign(h=0,b=0.,lo=0.,hi=0.); a=pd.concat([a,z]).sort_values(['y','fe','v','h'])
a=a.rename(columns={'y':'outcome','v':'type','h':'years'}); a['fe']=a.fe.map({'st#year':'state','cz#year':'cz'}); irf=a[['outcome','fe','type','years','b','lo','hi']]; save('irf',irf,['x8_irf.py','lib.py'],['data/panel.parquet'])
# 2 scaled table
x=pd.read_csv(O+'x3_scaled.csv'); x=x[x.x.isna()&(x.v!='utot')]; N={'u1':'Single-family','u2':'Duplex','u34':'3–4 units','u5':'5+ units'}; FE={'st-yr':'state','cz-yr':'cz','st-yr+cty':'trend'}; R=[]
for (y,fe,v),g in x.groupby(['y','fe','v'],sort=False):
    r=dict(id=f'{y}-{FE[fe]}-{v}',outcome=y,fe=FE[fe],type=N[v]); 
    for q in g.itertuples(): r[f'y{q.h}']=f'{q.b:.2f}{star(q.p)} ({q.se:.2f})'; r[f'b{q.h}']=q.b; r[f'se{q.h}']=q.se
    R.append(r)
save('scaled',pd.DataFrame(R),['x3_scaled.py','lib.py'],['data/panel.parquet'])
q=x[(x.fe=='st-yr')].set_index(['y','v','h']).b
fact('birth4',q['lbirths','u1',4],'% births per 1% of stock, single-family, year 4'); fact('birthmf4',q['lbirths','u5',4],'% births per 1% of stock, 5+ units, year 4'); fact('cbr4',q['lcbr','u1',4],'% crude birth rate per 1% of stock, single-family, year 4'); S4=q.copy()
for h in (3,4,10): fact(f'sf{h}',q['lgfr','u1',h],f'% GFR per 1% of stock, single-family, year {h}')
fact('sfr4',q['lsfr','u1',4],'age-standardized, single-family, year 4'); fact('wom4',q['lwom','u1',4],'% women 15-49 per 1% of stock, single-family, year 4'); fact('mf4',q['lgfr','u5',4],'5+ units, year 4'); fact('bpu4',100*q['bpu','u1',4],'extra births a year per 100 houses, year 4')
# 3 robustness
r=pd.read_csv(O+'x7_robust.csv'); L=[]
grp={'Baseline: state x year FE':'Comparison group','CZ x year FE':'Comparison group','Year FE only':'Comparison group','State x year + county trends':'Comparison group','CZ x year + county trends':'Comparison group','Unweighted':'Sample','Cluster by CZ':'Comparison group','Counties with 20,000+ women':'Sample','All counties with 1,000+ women':'Sample','Drop Katrina and Camp Fire areas':'Sample','Drop CA, FL, AZ, NV':'Sample','Drop Texas':'Sample','Permits 1991-2000':'Period','Permits 2001-2010':'Period','Permits 2011-2021':'Period','Drop 2004-2011 permits':'Period','Drop years with provisional births':'Period','Placebo outcome: age-standardized deaths':'Placebo'}
def spec_name(sp):
    n=sp.replace(' x ',' × ').replace('Control: prior 3-yr GFR change','Control for prior 3-year change in the outcome').replace('Control: GFR level','Control for the outcome’s level').replace('Control: ','Control for ').replace('Placebo outcome: ','Placebo: ').replace('pct','percentile').replace('income, earnings, UI, house prices','income, jobless benefits, and prices'); n=__import__('re').sub(r'(\d)-(\d)',r'\1–\2',n); return n[0].upper()+n[1:]
s=r[r.set=='spec']
for y in OY:
  for sp in s.spec.unique():
    if sp.startswith('Outcome: '): continue                                   # the reader picks the outcome instead
    src=s if y=='lgfr' or sp.startswith('Placebo') else r[r.set=='spec:'+y]; d=src[src.spec==sp].set_index('v'); o=dict(outcome=y,group=grp.get(sp,'Controls'),spec=spec_name(sp))
    for v,k in (('u1','sf'),('u5','mf')): l,h=ci(d.b[v],d.se[v],d.G[v]); o.update({k:d.b[v],k+'_lo':l,k+'_hi':h})
    L.append(o)
h=pd.read_csv(O+'x8_het.csv'); h=h[(h.h==4)]
for (y,k,g),d in h.groupby(['y','kind','grp'],sort=False):
    d=d.set_index('v'); o=dict(outcome=y,group='Type of county',spec=g.replace('15-49','15–49'))
    for v,kk in (('u1','sf'),('u5','mf')): l,hh=ci(d.b[v],d.se[v],50); o.update({kk:d.b[v],kk+'_lo':l,kk+'_hi':hh})
    L.append(o)
b=r[(r.set=='bartik')]
for y,sp,n in [(y,f'{f}|{y}|h4',n) for y in OY for f,n in (('st#year','Shift-share, state × year FE'),('st#year+fips','Shift-share, plus county FE'))]:
    d=b[b.spec==sp].set_index('v'); o=dict(outcome=y,group='Shift-share instrument',spec=n)
    for v,k in (('u1','sf'),('uM','mf')): l,hh=ci(d.b[v],d.se[v],d.G[v]); o.update({k:d.b[v],k+'_lo':l,k+'_hi':hh})
    L.append(o)
rb=pd.DataFrame(L); G=['Comparison group','Sample','Period','Controls','Placebo','Type of county','Shift-share instrument']; rb['g']=rb.group.map(G.index); rb['o']=rb.outcome.map(OY.index); rb=rb.sort_values(['o','g'],kind='stable').drop(columns=['o','g']); rb.insert(0,'id',rb.outcome+'|'+rb.spec); assert rb.id.is_unique and (rb.groupby('outcome').size()==rb.groupby('outcome').size().iloc[0]).all(); save('robust',rb,['x7_robust.py','x8_irf.py','lib.py'],['data/panel.parquet']); print(rb.round(2).to_string())
for y,k in (('lbirths','births'),): d=b[b.spec==f'st#year|{y}|h4'].set_index('v'); fact('bartik_births',d.b['u1'],'shift-share estimate for births, single-family, year 4')
fact('bartik',b[(b.spec=='st#year|lgfr|h4')&(b.v=='u1')].b.iloc[0],'shift-share estimate, single-family, year 4'); fact('placebo',s[(s.spec.str.startswith('Placebo'))&(s.v=='u1')].b.iloc[0],'deaths placebo, single-family')
bs=r[r.set=='bsize'].set_index(['spec','v']).b; k2,k3='st#year|lgfr|h7|cut15','st#year|lgfr|h7|cut15-30'
for k,i,n in (('lo7',(k2,'u5_0-14'),'5+ buildings averaging under 15 units, year 7'),('hi7',(k2,'u5_15+'),'5+ buildings averaging 15 or more units, year 7'),('mid7',(k3,'u5_15-29'),'5+ buildings averaging 15-29 units, year 7'),('big7',(k3,'u5_30+'),'5+ buildings averaging 30 or more units, year 7')): fact(k,bs[i],n)
z=pd.read_parquet('data/panel.parquet',columns=['fips','year','main','u5','b5']); z=z[z.main&(z.year>=1990)&(z.u5>0)&(z.b5>0)]; z['L']=z.u5/z.b5>=15; g=z.groupby('fips').L.agg(['mean','size']); g=g[g['size']>=10]
fact('sz_both',100*g['mean'].between(0,1,inclusive='neither').mean(),'percent of counties with 10+ years of 5+ permits that are in both size groups at some point')
for k,a,e in (('sz_1990s',1990,1999),('sz_2020s',2020,2025)): q=z[z.year.between(a,e)]; fact(k,100*q.u5[q.L].sum()/q.u5.sum(),f'percent of 5+ units permitted {a}-{e} in county-years averaging 15 or more units per 5+ building')
fact('cz4',pd.read_csv(O+'x4_agg.csv').query("lev=='cz' and y=='lgfr' and fe=='st#year' and v=='u1' and h==4").b.iloc[0],'commuting-zone level, single-family, year 4')
# 4 shocks
e=pd.read_csv(O+'x5b_es.csv'); sm=pd.read_csv(O+'x5b_summary.csv').rename(columns={'nev':'events'}); e=e[~((e.ty=='TOT')&e.grp.isin(['demand-like','supply-like']))].merge(sm[['ty','sign','grp','y','events','G']],on=['ty','sign','grp','y']); e['lo'],e['hi']=ci(e.b,e.se,e.G)
e=e[e.y.isin(['r','lhu']+OY)]; e=e.rename(columns={'ty':'shock','grp':'subset','y':'outcome','k':'years'}); z=e[e.years==0].assign(years=-1,b=0.,lo=0.,hi=0.); e=pd.concat([e,z]).sort_values(['shock','subset','outcome','years']); save('shocks',e[['shock','subset','outcome','years','b','lo','hi','events']],['x5_shocks.py','x5b_nodisaster.py','lib.py'],['data/panel.parquet'])
m=sm[(sm.grp=='all')&(sm.y=='lgfr')].set_index('ty')
for k in m.index: fact('ev_'+k,m.p25[k],f'GFR, years 2-5 after {k} shock'); fact('nev_'+k,m.events[k],f'{k} shocks')
st=sm[(sm.y=='lhu')&(sm.grp=='all')].set_index('ty').p25; fact('ev_SF_births',sm[(sm.grp=='all')&(sm.ty=='SF')&(sm.y=='lbirths')].p25.iloc[0],'births, years 2-5 after SF surge'); fact('hu_SF',st['SF'],'housing stock, years 2-5, SF surge'); w=sm[(sm.y=='lgfr')&(sm.ty=='SF')].set_index('grp').p25; fact('ev_SF_sup',w['supply-like'],'supply-like SF surges')
w=sm[(sm.y=='lgfr')&(sm.ty=='MF5')].set_index('grp').p25; fact('ev_MF_early',w['events 1992-2006'],'GFR, years 2-5 after apartment surges of 1992-2006'); fact('ev_MF_late',w['events 2007-2020'],'GFR, years 2-5 after apartment surges of 2007-2020')
# 5 reforms
CN={'NYC 421-a tightening (same boroughs)':'NYC 421-a tightening (Bronx, Kings, New York, Queens)','NYC 421-a rush + lapse (Bronx, Kings, New York, Queens)':'NYC 421-a deadline rush (same boroughs)'}; c=pd.read_csv(O+'x6_sc.csv'); c['case']=c.case.replace(CN); MG={'s_utot':'All permits','s_u5':'Apartments (5+)','s_mm':'2–4 units'}; R=[]
for cs,g in c.groupby('case',sort=False):
    g=g.set_index('y'); mg=g.margin.iloc[0]; pm=g.loc[mg]; tt=g.loc['s_utot']; R+=[dict(id=y+'|'+cs,outcome=y,case=cs,year=int(pm.year),margin=MG[mg],permits=pm.est,permits_p=pm.p_abs,total=tt.est,total_p=tt.p_abs,est=g.est[y],est_p=g.p_abs[y],band=g.placebo90[y]) for y in OY]
rf=pd.DataFrame(R); rf['o']=rf.outcome.map(OY.index); rf=rf.sort_values(['o','year','case']).drop(columns='o'); save('reforms',rf,['x6_reforms.py','x6b_late.py','lib.py'],['data/panel.parquet','data/reform_events.csv']); print(rf.round(2).to_string())
RA=rf; rf=rf[rf.outcome=='lgfr'].rename(columns={'est':'gfr','est_p':'gfr_p'}); NG={y:int(((g.est>0)&(g.est_p<.1)).sum()) for y,g in RA.groupby('outcome')}; print('gains by outcome',NG); fact('n_gain_all',sum(NG.values()),'gains at p<0.10 across all four outcomes'); fact('n_ref',len(rf),'cases'); fact('band_med',rf.band.median(),'median placebo band'); fact('n_perm',((rf.permits>0)&(rf.permits_p<.1)).sum(),'cases with a permit rise at p<0.10'); fact('n_gain',((rf.gfr>0)&(rf.gfr_p<.1)).sum(),'cases with a GFR gain at p<0.10')
la=pd.read_csv(O+'x6b_late.csv'); print(la.round(2).to_string()); fact('n_late_gain_all',((la.est>0)&(la.p<.1)).sum(),'later-window gains at p<0.10 across all four outcomes'); lt=la[la.y=='lgfr'].rename(columns={'est':'gfr'}); q=lt[lt.case.str.startswith('Nash')].iloc[0]; fact('nash_late',q.gfr,'Nashville GFR gap, 2019-2025'); fact('nash_late_p',q.p,'placebo p, Nashville 2019-2025'); nc=la[la.case.str.startswith('Nash')&(la.y=='lcbr')].iloc[0]; fact('nash_cbr',nc.est,'Nashville crude birth rate gap, 2019-2025'); fact('nash_cbr_p',nc.p,'placebo p, Nashville crude birth rate 2019-2025'); fact('n_late_all',len(la),'later-window tests across all four outcomes'); fact('n_late',len(lt),'reforms from 2014 or earlier'); fact('n_late_gain',((lt.gfr>0)&(lt.p<.1)).sum(),'later-window GFR gains at p<0.10'); fact('denver',rf.set_index('case').gfr['Denver zoning code rewrite'],'Denver GFR change, years 2-8')
p=pd.read_csv(O+'x6_pooled.csv').query("cohorts=='2007-2021' and share==.25 and ctrl=='state'").set_index('y'); fact('pool_n',p.n.iloc[0],'counties with a tracked reform, 2007-2021'); fact('pool_tot',p.post['s_utot'],'change in total permits after a tracked reform, % of stock a year'); fact('pool_gfr',p.post['lgfr'],'GFR after a tracked reform, %'); fact('pool_pre',p.pre['lgfr'],'GFR before a tracked reform, relative to the year before, %')
k=pd.read_csv(O+'x6_paths.csv'); k['case']=k.case.replace(CN); k=k[k.y.isin(['s_utot','s_u5']+OY)].rename(columns={'y':'outcome'}); print(k[(k.outcome=='lgfr')&k.case.str.startswith('Denver')].tail(3)); save('paths',k[['case','policy_year','outcome','year','gap']],['x6_reforms.py'],['data/panel.parquet'])
# 6 microdata
a=pd.read_parquet('data/pums_births.parquet'); u=pd.read_parquet('data/pums_units.parquet'); r0=a.groupby('ag')[['b','PWGTP']].sum(); r0=r0.b/r0.PWGTP; a['exp']=a.ag.map(r0)*a.PWGTP; gb=1000*a.b.sum()/a.PWGTP.sum(); wb=a.PWGTP.sum()/u.units.sum(); R=[]
ty={'Single-family detached':'Single-family detached','Single-family attached':'Single-family attached','Duplex':'Duplex','3-4 units':'3–4 units','5-19 units':'5–19 units','20-49 units':'20–49 units','50+ units':'50+ units','Mobile home':'Mobile home'}
def cell(A,U): 
    g=1000*A.b.sum()/A.PWGTP.sum(); w=A.PWGTP.sum()/U.units.sum(); f=.01*w/wb; q=A.b.sum()/A.exp.sum(); return g,w,100*np.log(1+f*(g/gb-1)/(1+f)),100*np.log(1+f*(q-1)/(1+f)),int(A.n.sum())
for k0,n in ty.items():
    A=a[a.type==k0]; U=u[u.type==k0]; nw=['0-2','3-5']; g,w,bm,bs_,nn=cell(A[A.ba.isin(nw)],U[U.ba.isin(nw)]); g1,w1,b1,s1,n1=cell(A[A.ba=='older'],U[U.ba=='older']); R.append(dict(type=n,new=g,old=g1,new_n=nn,old_n=n1,women_per_unit_new=w,women_per_unit_old=w1,benchmark_new=bm,benchmark_new_agestd=bs_,benchmark_old=b1))
mc=pd.DataFrame(R); save('homes',mc,['x9_pums.py'],['ACS PUMS 2015–2019 person and housing files']); print(mc.round(3).to_string())
sf=['Single-family detached','Single-family attached']; A=a[a.type.isin(sf)&a.ba.isin(['0-2','3-5'])]; U=u[u.type.isin(sf)&u.ba.isin(['0-2','3-5'])]; g,w,bm,bs_,n=cell(A,U); fact('bench_sf',bm,'expected % GFR per 1% of stock if new houses fill from outside'); fact('bench_sfr',bs_,'same, age-standardized'); fact('gfr_us',gb,'U.S. household women 15-49, ACS 2015-19')
g2=cell(a[a.type.isin(sf)&(a.ba=='6-10')],u[u.type.isin(sf)&(u.ba=='6-10')]); fact('bench_sf610',g2[2],'same, houses 6-10 years old'); m=mc.set_index('type'); fact('gfr_sfnew',m.new['Single-family detached'],'births per 1,000 women, detached houses built in past 5 years'); fact('gfr_50new',m.new['50+ units'],'births per 1,000 women, 50+ unit buildings built in past 5 years'); fact('bench_50',m.benchmark_new['50+ units'],'expected % GFR per 1% of stock, new 50+ unit buildings')
# 6b what the gap between new houses and new apartment buildings is made of
x=pd.read_csv(O+'x10_typegap.csv'); LV=pd.read_csv(O+'x10_levels.csv').set_index(['women','t','ba']); tg=x.set_index(['women','held_constant','contrast']); C={'house_apt':'new SFD - new 50+','house_new_old':'new SFD - old SFD','apt_new_old':'new 50+ - old 50+'}
HC={'none':'Nothing','age':'Age','age+marriage':'Age and marriage','demographics+area':'Those, plus race, education, birthplace, and local area','demographics+area+bedrooms':'All of those, plus bedrooms'}; R=[]
for h_,n in HC.items():
    o=dict(id=h_,held=n)
    for k,c in C.items(): q=tg.loc[('all',h_,c)]; o[k]=f'{q.b:.1f} ({q.se:.1f})'
    for k,c in C.items(): q=tg.loc[('all',h_,c)]; o[k+'_b']=q.b; o[k+'_se']=q.se
    R.append(o)
save('typegap',pd.DataFrame(R),['x10_typegap.py','lib.py'],['ACS PUMS 2015–2019 person and housing files'])
for k,h_ in (('gap_raw','none'),('gap_age','age'),('gap_dem','demographics+area'),('gap_bd','demographics+area+bedrooms')): fact(k,tg.b['all',h_,C['house_apt']],f'births per 1,000 women, new detached houses minus new 50+ unit buildings, matched on: {h_}')
fact('mv_newold',tg.b['movers','age+marriage',C['house_new_old']],'women who moved in the past year: new minus old detached houses, matched on age and marriage'); fact('mv_newold_se',tg.se['movers','age+marriage',C['house_new_old']],'standard error of that difference'); fact('mv_gap',tg.b['movers','age+marriage',C['house_apt']],'women who moved in the past year: new detached houses minus new 50+ unit buildings, matched on age and marriage')
fact('small_50new',LV.pct_studio_or_1br['all','50+','new'],'percent of women in new 50+ unit buildings living in a studio or one-bedroom'); fact('mv_50new',LV.pct_moved_last_year['all','50+','new'],'percent of women in new 50+ unit buildings who moved in the past year')
# 7 decade changes in stock
s=pd.read_csv(O+'x4_agg.csv'); s=s[(s.lev=='LD-stock-dec')&s.y.isin(OY)&(s.fe=='st#year')].copy(); nm={'sfd':'Single-family detached','sfa':'Single-family attached','duplex':'Duplex','mf34':'3–4 units','mf59':'5–9 units','mf1019':'10–19 units','mf2049':'20–49 units','mf50':'50+ units','mobile':'Mobile home'}; s['lo'],s['hi']=ci(s.b,s.se,s.G); s['type']=s.v.map(nm); s['o']=s.y.map(OY.index); s['k']=s.v.map(list(nm).index); s=s.sort_values(['o','k']); s['outcome']=s.y; s['id']=s.y+'|'+s['type']; save('stock',s[['id','outcome','type','b','lo','hi','n']],['x4_agg.py','lib.py'],['1990 and 2000 census, ACS 2006–10, 2015–19, and 2020–24'])
o=pd.read_csv(O+'x9_ahs_stock.csv').set_index('BLD').WEIGHT/1e6; fact('ahs_total',o.sum(),'AHS 2023 housing units, millions'); fact('ahs_sfd',o['SF detached'],'AHS 2023 detached houses, millions'); fact('ahs_50',o['50+'],'AHS 2023 homes in 50+ unit buildings, millions')
# 8 summary table: one row per test and outcome
bk=r[r.set=='bartik'].set_index(['spec','v']).b; e25=sm[sm.grp=='all'].set_index(['ty','y']).p25; sb=s.set_index(['y','v']).b; U=[]
SAY={'permits':{'rate':'Strong for houses, nothing for apartments as a group','lbirths':'Births rise most with houses, and a little with apartments'},
 'surges':{'rate':'Same pattern, with little trend before house surges','lbirths':'More births after both, though these counties were already growing'},
 'decade':{'lgfr':'No lasting gain from detached houses, a decline with 50+ unit buildings','lcbr':'No lasting gain from detached houses or 50+ unit buildings','lsfr':'No lasting gain from detached houses, a decline with 50+ unit buildings','lbirths':'Places that add houses have more births ten years on, because they have more people'},
 'shift':{'rate':'National building booms pushed onto local markets do not move the rate','lbirths':'National building booms do bring births, because they bring people'},
 'reforms':{'rate':'Permits rose in some places, but the test can only see large changes','lbirths':'Permits rose in some places, but the test can only see large changes'}}
for y in OY:
    say=lambda k: SAY[k].get(y) or SAY[k]['rate']; sg=lambda v: ('+' if round(v,2)>0 else '−' if round(v,2)<0 else '')+f'{abs(v):.2f}%'
    for k,t,a,bb in (('permits','Permits, per 1% of stock added, year 4',S4[y,'u1',4],S4[y,'u5',4]),('surges','Detected permit surges, years 2–5',e25['SF',y],e25['MF5',y]),('decade','Decade change in stock, per 1% (detached, 50+ units)',sb[y,'sfd'],sb[y,'mf50']),('shift','Shift-share instrument, year 4',bk[f'st#year|{y}|h4','u1'],bk[f'st#year|{y}|h4','uM'])): U.append(dict(id=y+'|'+k,outcome=y,test=t,sf=sg(a),mf=sg(bb),says=say(k)))
    U.append(dict(id=y+'|reforms',outcome=y,test='Named reforms and tax deadlines',sf='Few to test',mf=f'{NG[y]} of {len(rf)} with a gain',says=say('reforms')))
U=pd.DataFrame(U); print(U.to_string()); save('summary',U,['y1_publish.py'],['output/*.csv'])
f=pd.DataFrame(F); print(f.to_string()); save('facts',f,['y1_publish.py'],['output/*.csv'])
if '--csv' in sys.argv:
    d=pd.read_parquet('data/panel.parquet'); d=d.sort_values(['fips','year']); c=['fips','name','state','st','cz','year','births','deaths','x_pop','x_w1549','x_w15','x_w20','x_w25','x_w30','x_w35','x_w40','x_w45','gfr','cbr','tfr_ind','sfr','smr','hu','u1','u2','u34','u5','utot','b1','b2','b34','b5','s_u1','s_u2','s_u34','s_u5','s_utot','hpi','inc_pc','main']
    d=d[c].rename(columns={'st':'state_fips','cz':'cz1990','x_pop':'population','x_w1549':'women_15_49',**{f'x_w{a}':f'women_{a}_{a+4}' for a in range(15,50,5)},'tfr_ind':'tfr_indirect','sfr':'age_std_fertility_ratio','smr':'age_std_mortality_ratio','hu':'housing_units','u1':'permits_1unit','u2':'permits_2unit','u34':'permits_3_4unit','u5':'permits_5plus','utot':'permits_total','b1':'bldgs_1unit','b2':'bldgs_2unit','b34':'bldgs_3_4unit','b5':'bldgs_5plus','s_u1':'pct_stock_1unit','s_u2':'pct_stock_2unit','s_u34':'pct_stock_3_4unit','s_u5':'pct_stock_5plus','s_utot':'pct_stock_total','inc_pc':'income_pc','main':'in_main_sample'})
    num=d.select_dtypes('float').columns; d[num]=d[num].round(4); d=d[d.year.between(1980,2025)]; d.to_csv('data/county_year_panel.csv',index=False,encoding='utf-8-sig'); print(d.shape, d.year.min(), d.year.max(), d.fips.nunique()); print(d[d.fips.eq(48201)&d.year.isin([1991,2010,2025])].T.to_string())
