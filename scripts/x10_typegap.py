"""ACS PUMS 2015-2019: what the birth gap between new houses, old houses, and big apartment buildings is made of.
Women 15-49 in households. Each row holds more things constant (one fixed effect per combination, plus one per PUMA).
Standard errors are clustered by state. New = built in the past 5 years, old = more than 10 years ago."""
import sys, os, zipfile; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
from concurrent.futures import ProcessPoolExecutor
RP='../remote_work_fertility/raw/pums/'; W='data/pums_women_micro.parquet'   # microdata cache, not in the public repo
TY=['Mobile','SFD','SFA','Duplex','3-4','5-19','20-49','50+','Other']
def one(y):
    pc=['SERIALNO','SEX','AGEP','FER','PWGTP','MIG','MAR','SCHL','HISP','RAC1P','NATIVITY','ST','PUMA']; L=[]
    z=zipfile.ZipFile(f'{RP}{y}/csv_pus.zip')
    for n in [n for n in z.namelist() if n.lower().endswith('.csv')]:
        for c in pd.read_csv(z.open(n),usecols=pc,dtype={'SERIALNO':str},chunksize=400000): L.append(c[(c.SEX==2)&c.AGEP.between(15,49)])
    p=pd.concat(L); z=zipfile.ZipFile(f'{RP}{y}/csv_hus.zip')
    h=pd.concat([pd.read_csv(z.open(n),usecols=['SERIALNO','BLD','YBL','BDSP'],dtype={'SERIALNO':str}) for n in z.namelist() if n.lower().endswith('.csv')]); h=h[h.BLD.notna()]
    if p.SERIALNO.isin(h.SERIALNO).mean()<.5: p['SERIALNO']=p.SERIALNO.str.lstrip('0'); h['SERIALNO']=h.SERIALNO.str.lstrip('0')
    m=p.merge(h,on='SERIALNO',how='inner'); c=m.YBL.astype(float); a=y-np.where(c>=9,c+1996,np.where(c==8,2002,1980))
    return pd.DataFrame(dict(t=pd.cut(m.BLD.astype(float),[0,1,2,3,4,5,7,8,9,10],labels=TY).astype(str),ba=np.where(a<=5,'new',np.where(a<=10,'mid','old')),b=1000.0*(m.FER==1),wt=m.PWGTP.astype(float),fips=m.ST,
        age=m.AGEP,mar=(m.MAR==1)*1,mov=(m.MIG!=1)*1,ed=pd.cut(m.SCHL.fillna(0),[-1,15,17,20,21,24]).cat.codes,race=np.where(m.HISP>1,9,m.RAC1P),nat=m.NATIVITY,bd=m.BDSP.clip(0,4).astype(int),puma=m.ST*100000+m.PUMA))
DEM=['age','mar','race','ed','nat']
SP=[('all','none',[],0),('all','age',['age'],0),('all','age+marriage',['age','mar'],0),('all','demographics',DEM,0),('all','demographics+area',DEM,1),('all','demographics+area+bedrooms',DEM+['bd'],1),
    ('movers','none',[],0),('movers','age',['age'],0),('movers','age+marriage',['age','mar'],0),('movers','demographics',DEM,0)]
CT=[('new SFD - new 50+','SFD|new','50+|new'),('old SFD - old 50+','SFD|old','50+|old'),('new SFD - old SFD','SFD|new','SFD|old'),('new 50+ - old 50+','50+|new','50+|old'),('old SFD - old 5-19','SFD|old','5-19|old'),('new SFA - new 50+','SFA|new','50+|new')]
def reg(a):
    who,lab,cols,pf=a; m=pd.read_parquet(W,columns=list(dict.fromkeys(['t','ba','b','wt','fips','mov','puma']+cols)))
    if who=='movers': m=m[m.mov==1]
    m['cell']=codes(*[m[c].values for c in cols]) if cols else 0; m['wb']=m.wt*m.b
    g=m.groupby(['cell','t','ba','fips']+(['puma'] if pf else []),observed=True).agg(wb=('wb','sum'),wt=('wt','sum'),k=('wt','size')).reset_index(); N=int(g.k.sum()); g=g[g.wt>0].copy(); g['b']=g.wb/g.wt; X=[]   # collapsing leaves the estimates unchanged
    for t in TY:
        for q in ('new','mid','old'):
            if (t,q)!=('SFD','old'): n=f'{t}|{q}'; g[n]=((g.t==t)&(g.ba==q))*1.0; X.append(n)
    r=fit(g,'b',X,fe=('cell','puma') if pf else ('cell',),cl='fips'); V=r['V']; out=[]
    for c,p,q in CT:
        w={k:s for k,s in ((p,1),(q,-1)) if k in V.index}; b=sum(s*r['b'][k] for k,s in w.items()); se=np.sqrt(sum(s*u*V.loc[k,j] for k,s in w.items() for j,u in w.items())); out.append((who,lab,c,b,se,N,r['G']))
    return out
if __name__=='__main__':
    if not os.path.exists(W):
        with ProcessPoolExecutor(5) as ex: pd.concat(list(ex.map(one,range(2015,2020))),ignore_index=True).to_parquet(W)
    with ProcessPoolExecutor(4) as ex: R=sum(ex.map(reg,sorted(SP,key=lambda s:-s[3])),[])
    o=pd.DataFrame(R,columns=['women','held_constant','contrast','b','se','n','G']); o['k']=[[(s[0],s[1]) for s in SP].index((a,b)) for a,b in zip(o.women,o.held_constant)]; o=o.sort_values('k',kind='stable').drop(columns='k'); o.to_csv('output/x10_typegap.csv',index=False)
    print(o.assign(t=o.b.round(1).astype(str)+' ('+o.se.round(1).astype(str)+')').pivot_table(index=['women','held_constant'],columns='contrast',values='t',aggfunc='first',sort=False).to_string())
    m=pd.read_parquet(W); m=m[m.t.isin(['SFD','SFA','5-19','50+'])]; m['small']=100.0*(m.bd<=1); m['married']=100.0*m.mar; m['moved']=100.0*m.mov; m['a2534']=100.0*m.age.between(25,34); L=[]
    for who,d in (('all',m),('movers',m[m.mov==1])):
        s=d[['b','small','married','moved','a2534','age']].mul(d.wt,axis=0).assign(wt=d.wt,t=d.t,ba=d.ba,n=1).groupby(['t','ba']).sum(); L.append(s.div(s.wt,axis=0).drop(columns='wt').assign(n=s.n,women=who).reset_index())
    L=pd.concat(L).rename(columns={'b':'births_per_1000','small':'pct_studio_or_1br','married':'pct_married','moved':'pct_moved_last_year','a2534':'pct_age_25_34','age':'mean_age'}); L.to_csv('output/x10_levels.csv',index=False); print(L.round(1).to_string(index=False))
