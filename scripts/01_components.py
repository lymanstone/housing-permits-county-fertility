"""Parse raw files into harmonized county-year components (data/c_*.parquet).
Each component is independent, so they run in parallel processes.
Births/women use 'fy' = 12 months ending June 30 of year fy; permits are calendar years."""
import re, json, zipfile, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
R='raw/'; O='data/'

# ---- county harmonization (stable 1990-2025 units) ----
RE={12025:12086, 46113:46102, 51515:51019, 51560:51005, 51780:51083, 30113:30031, 15005:15009, 8014:8013,
    2231:2105,2232:2105,2282:2105,2230:2105, 2201:2130,2198:2130,2280:2130,2195:2130,2275:2130,
    2063:2261,2066:2261, 2270:2158, 2068:2290, 2164:2070, 2010:2016}
def H(s): return s.astype(int).replace(RE)
def agg(d,keys,cols): 
    d=d.copy(); d['fips']=H(d['fips']); return d.groupby(['fips']+keys,as_index=False)[cols].sum(min_count=1)

# ---- Connecticut: planning region -> legacy county weights from town population (2020 census towns) ----
def ct_weights():
    a=json.load(open(R+'geo/ct_cousub_2020.json'))['response']['data']; b=json.load(open(R+'geo/ct_cousub_acs2024.json'))['response']['data']
    A=pd.DataFrame(a[1:],columns=a[0]); B=pd.DataFrame(b[1:],columns=b[0])
    A['old']=A.GEO_ID.str[9:14].astype(int); A['sub']=A.GEO_ID.str[14:19]; A['pop']=pd.to_numeric(A['P1_001N'])
    B['new']=B.GEO_ID.str[9:14].astype(int); B['sub']=B.GEO_ID.str[14:19]
    m=A[A['pop']>0].merge(B[['new','sub']],on='sub'); 
    assert abs(m['pop'].sum()-A['pop'].sum())<1, (m['pop'].sum(),A['pop'].sum())
    w=m.groupby(['new','old'])['pop'].sum().reset_index(); w['w']=w['pop']/w.groupby('new')['pop'].transform('sum'); return w[['new','old','w']]
def ct_fix(d,cols,keys):
    w=ct_weights(); c=d[d.fips.between(9100,9199)]; o=d[~d.fips.between(9100,9199)]
    if c.empty: return d
    m=c.merge(w,left_on='fips',right_on='new'); 
    for k in cols: m[k]=m[k]*m.w
    m=m.groupby(['old']+keys,as_index=False)[cols].sum().rename(columns={'old':'fips'})
    return pd.concat([o,m],ignore_index=True)

def births(var='BIRTHS',block='4'):
    rows=[]
    for line in open(R+'births/2000c8_00.txt',encoding='latin1'):
        m=re.match(r'^('+block+r')\s+(\d{5})\s+([-\d,\s]+)',line)
        if m:
            v=[int(x.replace(',','')) for x in m[3].split()][:12]
            assert len(v)==12,line
            f=int(m[2]); 
            for i,fy in enumerate(range(2000,1990,-1)): rows.append((f,fy,v[1+i],'CO-2000-8'))
            rows.append((f,1990,v[11],'CO-2000-8 (Apr-Jun 1990 only)'))
    a=pd.DataFrame(rows,columns=['fips','fy','births','src'])
    def al(p,yrs,src):
        d=pd.read_csv(p,encoding='latin1'); d=d[d.SUMLEV==50]; d['fips']=d.STATE*1000+d.COUNTY
        l=d.melt('fips',[f'{var}{y}' for y in yrs],var_name='fy',value_name='births'); l['fy']=l.fy.str[-4:].astype(int); l['src']=src; return l
    b=al(R+'births/co-est2010-alldata.csv',range(2001,2011),'V2010 eval'); b09=al(R+'births/co-est2009-alldata.csv',range(2001,2010),'V2009')
    c=al(R+'births/co-est2020-alldata.csv',range(2011,2021),'V2020'); d=al(R+'births/co-est2025-alldata.csv',range(2021,2026),'V2025')
    ct21=al(R+'births/co-est2021-alldata.csv',[2021],'V2021'); ct21=ct21[ct21.fips//1000==9]
    d=d[~((d.fips//1000==9)&(d.fy==2021))]
    d=pd.concat([ct_fix(d,['births'],['fy','src']),ct21])
    x=pd.concat([a,b,c,d]); x=x[(x.fips//1000)<=56]
    s=x.groupby('fy').births.sum(); print(var,'US',(s/1e6).round(3).to_dict())
    k=b.merge(b09,on=['fips','fy']); print('V2010 vs V2009 births corr',np.corrcoef(k.births_x,k.births_y)[0,1], 'mean abs % diff',(abs(k.births_x-k.births_y)/k.births_y.clip(1)).groupby(k.fy).mean().round(4).to_dict())
    out=agg(x,['fy'],['births']); nm='births' if var=='BIRTHS' else 'deaths'; out.rename(columns={'births':nm}).to_parquet(O+f'c_{nm}.parquet'); return len(out)
def deaths(): return births('DEATHS','5')

W=['w15','w20','w25','w30','w35','w40','w45']
P65={'p0014':[0,1,2,3],'p5064':[11,12,13],'p6574':[14,15],'p7584':[16,17],'p85':[18]}
def w90(y):
    d=pd.read_csv(R+f'women/stch-icen{y}.txt',sep=r'\s+',header=None,names=['yr','fips','age','rs','eth','n'],engine='c')
    p=d.groupby('fips').n.sum(); f=d[(d.rs%2==0)&d.age.between(4,10)].pivot_table(index='fips',columns='age',values='n',aggfunc='sum'); f.columns=W
    m=d[(d.rs%2==1)&d.age.between(4,10)].groupby('fips').n.sum()
    d['bk']=d.rs.isin([3,4]); d['hi']=d.eth==2
    f['pop']=p; f['m1549']=m; f['u18ish']=d[d.age.between(0,3)].groupby('fips').n.sum()
    for nm,ag in P65.items(): f[nm]=d[d.age.isin(ag)].groupby('fips').n.sum()
    f['black']=d[d.bk].groupby('fips').n.sum(); f['hisp']=d[d.hi].groupby('fips').n.sum()
    return f.reset_index().assign(year=y)
def w00():
    d=pd.read_csv(R+'women/co-est00int-agesex-5yr.csv',encoding='latin1'); d['fips']=d.STATE*1000+d.COUNTY
    yc=[f'POPESTIMATE{y}' for y in range(2000,2011)]
    f=d[(d.SEX==2)&d.AGEGRP.between(4,10)].melt(['fips','AGEGRP'],yc,var_name='year',value_name='n'); f['year']=f.year.str[-4:].astype(int)
    f=f.pivot_table(index=['fips','year'],columns='AGEGRP',values='n'); f.columns=W
    p=d[(d.SEX==0)&(d.AGEGRP==0)].melt(['fips'],yc,var_name='year',value_name='pop'); p['year']=p.year.str[-4:].astype(int)
    m=d[(d.SEX==1)&d.AGEGRP.between(4,10)].melt(['fips'],yc,var_name='year',value_name='m1549'); m['year']=m.year.str[-4:].astype(int); m=m.groupby(['fips','year']).m1549.sum()
    o=f.join(p.set_index(['fips','year'])).join(m); P2=dict(P65); P2['p0014']=[1,2,3]
    q=d[(d.SEX==0)].melt(['fips','AGEGRP'],yc,var_name='year',value_name='n'); q['year']=q.year.str[-4:].astype(int)
    for nm,ag in P2.items(): o[nm]=q[q.AGEGRP.isin(ag)].groupby(['fips','year']).n.sum()
    return o.reset_index()
def wax(paths,y0):
    FC=['AGE1519','AGE2024','AGE2529','AGE3034','AGE3539','AGE4044','AGE4549']
    d=pd.concat([pd.read_csv(p,encoding='latin1') for p in paths]); d=d[d.STATE<=56]; d['fips']=d.STATE*1000+d.COUNTY
    for c in FC: d[c+'_FEM']=pd.to_numeric(d[c+'_FEM'],errors='coerce'); d[c+'_MALE']=pd.to_numeric(d[c+'_MALE'],errors='coerce')
    print('YEAR codes',sorted(d.YEAR.unique()), d.groupby('YEAR').POPESTIMATE.sum().round(-3).to_dict())
    f=d[['fips','YEAR','POPESTIMATE']+[c+'_FEM' for c in FC]].copy(); f.columns=['fips','YEAR','pop']+W; f['m1549']=d[[c+'_MALE' for c in FC]].sum(axis=1).values
    num=lambda c: pd.to_numeric(d[c],errors='coerce').values
    f['p0014']=num('AGE04_TOT')+num('AGE59_TOT')+num('AGE1014_TOT'); f['p5064']=num('AGE5054_TOT')+num('AGE5559_TOT')+num('AGE6064_TOT')
    f['p6574']=num('AGE6569_TOT')+num('AGE7074_TOT'); f['p7584']=num('AGE7579_TOT')+num('AGE8084_TOT'); f['p85']=num('AGE85PLUS_TOT')
    f['year']=f.YEAR+y0; return f[f.YEAR>=2].drop(columns='YEAR')
def women_b():
    import glob
    a=w00(); a=a[a.year<=2009]
    b=wax(sorted(glob.glob(R+'women/cc-est2020int-agesex-*.csv')),2008); b=b[b.year.between(2010,2019)]
    c=wax([R+'women/cc-est2025-agesex-all.csv'],2018)
    cols=W+['pop','m1549']+list(P65); c=ct_fix(c,cols,['year'])
    x=agg(pd.concat([a,b,c]),['year'],cols); x.to_parquet(O+'t_women_b.parquet'); return len(x)
def women_a(y): return agg(w90(y),['year'],W+['pop','m1549','black','hisp']+list(P65))

def permits():
    out=[]
    for y in range(1990,2026):
        for ln in open(R+f'permits/co{y}a.txt',encoding='latin1'):
            p=[q.strip() for q in ln.split(',')]
            if len(p)<29 or not re.fullmatch(r'\d{4}',p[0]) or not re.fullmatch(r'\d{1,2}',p[1]): continue
            v=p[-24:]; 
            try: v=[int(float(q or 0)) for q in v]
            except ValueError: print('bad',y,ln[:80]); continue
            out.append([int(p[1])*1000+int(p[2]),y]+[v[i] for i in (0,1,3,4,6,7,9,10)]+[v[i] for i in (13,16,19,22)]+[v[2],v[11]])
    c=['b1','u1','b2','u2','b34','u34','b5','u5','r1','r2','r34','r5','val1','val5']
    d=pd.DataFrame(out,columns=['fips','year']+c); d=d[(d.fips//1000<=56)&(d.fips%1000>0)]
    print('US permits',(d.groupby('year')[['u1','u2','u34','u5']].sum()/1e3).round(0).to_string())
    # Connecticut 2023-25: rebuild legacy counties from town records
    d['ct_new']=d.fips.between(9100,9199)
    a=json.load(open(R+'geo/ct_cousub_2020.json'))['response']['data']; A=pd.DataFrame(a[1:],columns=a[0])
    A['old']=A.GEO_ID.str[9:14].astype(int); A['town']=A.NAME.str.split(' town,').str[0].str.strip().str.lower()
    T=dict(zip(A.town,A.old)); rows=[]; miss=set()
    for y in (2023,2024,2025):
        L=[ [q.strip() for q in l.split(',')] for l in open(R+f'permits/ne{y}a.txt',encoding='latin1')]
        for p in L:
            if len(p)<30 or p[1]!='09': continue
            v=[int(float(q or 0)) for q in p[-24:]]; nm=p[-25].lower() ; nm=re.sub(r'\s+(town|city|borough)$','',nm).strip(); nm=re.sub(r'\s+(town|city)$','',nm)
            o=T.get(nm); 
            if o is None: miss.add((nm,v[1]+v[10])); continue
            rows.append([o,y]+[v[i] for i in (0,1,3,4,6,7,9,10)]+[v[i] for i in (13,16,19,22)]+[v[2],v[11]])
    ct=pd.DataFrame(rows,columns=['fips','year']+c)
    print('CT check planning vs towns',d[d.ct_new].groupby('year')[['u1','u5']].sum().to_dict(), ct.groupby('year')[['u1','u5']].sum().to_dict(),'unmatched',miss)
    x=pd.concat([d[~d.ct_new].drop(columns='ct_new'),ct]); x=agg(x,['year'],c); x['src']='BPS'
    # HUD layer 1980-2022 (positional columns: 6 per year)
    h=pd.read_parquet(R+'hud/hud_permits.parquet'); cols=list(h.columns); i0=cols.index('ALL_PERMITS_1980'); L=[]
    for k,y in enumerate(range(1980,2023)):
        s=cols[i0+6*k:i0+6*k+6]; assert s[0]==f'ALL_PERMITS_{y}' and s[1]==f'SINGLE_FAMILY_PERMITS_{y}',s
        t=h[['GEOID']+s].copy(); t.columns=['fips','all','u1','mf','u2','u34','u5']; t['year']=y; L.append(t)
    h=pd.concat(L); h['fips']=pd.to_numeric(h.fips,errors='coerce'); h=h[h.fips.notna()&(h.fips<57000)]; h=ct_fix(h,['all','u1','mf','u2','u34','u5'],['year'])
    h=agg(h,['year'],['all','u1','mf','u2','u34','u5']); h.to_parquet(O+'c_hud.parquet')
    m=x.merge(h,on=['fips','year'],suffixes=('','_h')); 
    for k in ('u1','u2','u34','u5'): 
        e=(m[k]-m[k+'_h'].fillna(0)); print('HUD vs BPS',k,'share identical',round((e==0).mean(),4),'corr',round(m[k].corr(m[k+'_h']),5))
    print('HUD US by yr',(h.groupby('year')[['all','u1','u2','u34','u5']].sum()/1e3).round(0).loc[[1980,1985,1989,1990,2000,2022]].to_string())
    early=h[h.year<1990][['fips','year','u1','u2','u34','u5']].assign(src='HUD')
    pd.concat([early,x]).sort_values(['fips','year']).to_parquet(O+'c_permits.parquet'); return len(x)

def usac():
    import xlrd
    want={'HSG030180D':'hu1980','HSG030190D':'hu1990','HSG030200D':'hu2000'}
    ty={'060':'sfd','065':'sfa','070':'duplex','075':'mf34','080':'mf59','085':'mf1019','090':'mf2049','095':'mf50','100':'mobile'}
    for k,v in ty.items():
        for y,z in (('190','1990'),('200','2000')): want[f'HSG{k}{y}D']=f'{v}_{z}'
    b=xlrd.open_workbook(R+'housing/HSG01.xls',on_demand=True); out=None
    for s in b.sheet_names():
        sh=b.sheet_by_name(s)
        if sh.nrows<100: continue
        hd=sh.row_values(0); fc=[i for i,q in enumerate(hd) if str(q).upper() in('STCOU','STCOU ')][0]
        k=[(i,want[q]) for i,q in enumerate(hd) if q in want]
        if k:
            t=pd.DataFrame({'fips':[int(float(z)) for z in sh.col_values(fc,1)],**{n:sh.col_values(i,1) for i,n in k}}); out=t if out is None else out.merge(t,on='fips')
        b.unload_sheet(s)
    out=out[(out.fips%1000>0)]; print('USAC cols',list(out.columns),out[['hu1980','hu1990','hu2000']].sum().to_dict()); c=[q for q in out.columns if q!='fips']
    agg(out,[],c).to_parquet(O+'c_usac.parquet'); return len(out)
def housing():
    a=pd.read_csv(R+'housing/hu-est00int-tot.csv',encoding='latin1'); a=a[a.SUMLEV==50]; a['fips']=a.STATE*1000+a.COUNTY
    a=a.melt('fips',[f'HUEST_{y}' for y in range(2000,2011)],var_name='year',value_name='hu'); a['year']=a.year.str[-4:].astype(int); a['v']='I00'
    b=pd.read_csv(R+'housing/HU-EST2020_ALL.csv',encoding='latin1'); b=b[b.SUMLEV==50]; b['fips']=b.STATE*1000+b.COUNTY
    b=b.melt('fips',[f'HUESTIMATE{y}' for y in range(2010,2021)],var_name='year',value_name='hu'); b['year']=b.year.str[-4:].astype(int); b['v']='V2020'
    x=pd.read_excel(R+'housing/CO-EST2025-HU.xlsx',header=None).iloc[5:]; x.columns=['nm','base']+list(range(2020,2026)); x=x[x.nm.astype(str).str.startswith('.')]
    j=json.load(open(R+'housing/acs5_2024_b25024.json'))['response']['data']; J=pd.DataFrame(j[1:],columns=j[0]); N={n:int(g[-5:]) for n,g in zip(J.NAME,J.GEO_ID)}
    fo=lambda q: re.sub(r'[^A-Za-z, .]','',q)
    N={fo(k):v for k,v in N.items()}; x['fips']=x.nm.str[1:].map(fo).map(N); print('HU2025 unmatched',x[x.fips.isna()].nm.tolist()[:10]); x=x[x.fips.notna()]
    c=x.melt('fips',list(range(2020,2026)),var_name='year',value_name='hu'); c['hu']=c.hu.astype(float); c['year']=c.year.astype(int); c=ct_fix(c,['hu'],['year']); c['v']='V2025'
    y=pd.concat([a,b,c]); y=agg(y,['year','v'],['hu']); y.to_parquet(O+'c_hu.parquet')
    def js(n): 
        q=json.load(open(R+f'housing/{n}.json'))['response']['data']; q=pd.DataFrame(q[1:],columns=q[0]); q['fips']=q.GEO_ID.str[-5:].astype(int); return q[q.fips<57000]
    L=[]
    k=['total','sfd','sfa','duplex','mf34','mf59','mf1019','mf2049','mf50','mobile','boat']
    for yr in (2010,2015,2019,2020,2024):
        q=js(f'acs5_{yr}_b25024'); t=pd.DataFrame({n:pd.to_numeric(q[f'B25024_{i+1:03d}E']) for i,n in enumerate(k)}); t['fips']=q.fips; t=ct_fix(t.assign(year=yr),k,['year']); L.append(agg(t,['year'],k))
    q=js('sf3_2000_h030'); t=pd.DataFrame({n:pd.to_numeric(q[f'H0300{i+1:02d}']) for i,n in enumerate(k)}); t['fips']=q.fips; L.append(agg(t.assign(year=2000),['year'],k))
    s=pd.concat(L); print(s.groupby('year')[k].sum().to_string()); s.to_parquet(O+'c_stock_type.parquet')
    d=js('dhc_2020_h1'); d['hu']=pd.to_numeric(d.H1_001N); agg(d,[],['hu']).to_parquet(O+'c_hu2020c.parquet')
    d=js('sf1_2010_h1'); d['hu']=pd.to_numeric(d.H001001); agg(d,[],['hu']).to_parquet(O+'c_hu2010c.parquet')
    return len(y)
def hpi():
    from openpyxl import load_workbook
    ws=load_workbook(R+'controls/hpi_at_county.xlsx',read_only=True).worksheets[0]
    e=pd.DataFrame([r[:8] for r in ws.iter_rows(min_row=7,values_only=True)],columns=['st','cty','fips','year','chg','hpi','hpi90','hpi00'])
    e=e[pd.to_numeric(e.year,errors='coerce').notna()]; e['fips']=pd.to_numeric(e.fips); e['hpi']=pd.to_numeric(e.hpi,errors='coerce'); e['chg']=pd.to_numeric(e.chg,errors='coerce'); e['year']=e.year.astype(int)
    e['fips']=e.fips.astype(int).replace({12025:12086,46113:46102}); e=e[['fips','year','hpi','chg']].drop_duplicates(['fips','year']); e.to_parquet(O+'c_hpi.parquet'); return len(e)
def bea(z,lines):
    f=zipfile.ZipFile(R+f'controls/{z}.zip'); n=[n for n in f.namelist() if 'ALL_AREAS' in n][0]
    yc=[str(y) for y in range(1979,2026)]; d=pd.read_csv(f.open(n),encoding='latin1',usecols=lambda c:c in ['GeoFIPS','LineCode','Description']+yc,dtype=str)
    d['LineCode']=pd.to_numeric(d.LineCode,errors='coerce'); d=d[d.LineCode.isin(list(lines))]; d['fips']=pd.to_numeric(d.GeoFIPS.str.replace('"','').str.strip()); d=d[(d.fips%1000>0)&(d.fips<57000)]
    print(z,d.groupby('LineCode').Description.first().to_dict())
    l=d.melt(['fips','LineCode'],[c for c in yc if c in d.columns],var_name='year'); l['value']=pd.to_numeric(l.value,errors='coerce'); l['year']=l.year.astype(int)
    m=l.pivot_table(index=['fips','year'],columns='LineCode',values='value').rename(columns=lines).reset_index(); m.to_parquet(O+f'c_bea_{z}.parquet'); return len(m)
def bea1(): return bea('CAINC1',{1:'inc',2:'beapop'})
def bea30(): return bea('CAINC30',{45:'netearn',70:'ui'})
def asfr():
    a=pd.read_parquet('../gambling_family/data/ifs_state_asfr.parquet'); a=a[a.year>=1988]
    a=a[a.final_age>=10]; g=a.groupby(['year','final_age'])[['births','pop']].sum().reset_index(); g['asfr']=g.births/g['pop']; g.to_parquet(O+'c_asfr_us.parquet'); return len(g)
def timed(f,*a):
    t=time.time(); r=f(*a); return f.__name__,a,(r if not isinstance(r,pd.DataFrame) else r),round(time.time()-t,1)
if __name__=='__main__':
    os.makedirs('data',exist_ok=True)
    with ProcessPoolExecutor(8) as ex:
        F=[ex.submit(timed,f) for f in (births,deaths,permits,usac,housing,hpi,bea1,bea30,women_b,asfr)]; G=[ex.submit(timed,women_a,y) for y in range(1990,2000)]
        for f in F: n,a,r,t=f.result(); print('==',n,r,t,'s',flush=True)
        wa=pd.concat([g.result()[2] for g in G]); print('women_a',[g.result()[3] for g in G])
    w=pd.concat([wa,pd.read_parquet(O+'t_women_b.parquet')]).sort_values(['fips','year']); os.remove(O+'t_women_b.parquet'); w.to_parquet(O+'c_women.parquet')
    print((w.assign(w1549=w[W].sum(axis=1)).groupby('year')[['pop','w1549']].sum()/1e6).round(2).T.to_string())
