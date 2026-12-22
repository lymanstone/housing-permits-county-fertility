"""Map tracked municipal/county/state reforms to counties. A county's 'exposure' = share of its 2020 population in reforming jurisdictions."""
import pandas as pd, numpy as np, json, re, io, zipfile
import shapefile; from shapely.geometry import shape, Point; from shapely.strtree import STRtree
ST={'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE','District of Columbia':'DC','Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID','Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY'}
AL={'and  of san francisco':'san francisco','nashville':'nashvilledavidson','louisville':'louisvillejefferson','lexington':'lexingtonfayette','lafayette consolidated government  lafayette  lafayette':'lafayette','memphis  shelby':'memphis'}
nz0=lambda s: re.sub(r'[^a-z ]','',re.sub(r'\b(city of|town of|city|town|village|township|borough|metro government.*|metropolitan government.*|county|parish|municipality|urban.*|balance.*|\(.*\))\b','',str(s).lower().replace('saint','st').replace('.',''))).strip()
def nz(s):
    t=re.sub(r'\(.*?\)','',str(s)); t=re.sub(r'\s+',' ',nz0(t)).strip()
    t={'nashvilledavidson':'nashville','louisvillejefferson':'louisville','lexingtonfayette':'lexington','and san francisco':'san francisco','memphis shelby':'memphis','lafayette consolidated government lafayette lafayette':'lafayette'}.get(t,t); return t
s=pd.read_csv('raw/geo/sub-est2020.csv',encoding='latin1'); s['ab']=s.STNAME.map(ST); s['key']=s.NAME.map(nz)+'|'+s.ab.astype(str); s['pop']=pd.to_numeric(s.POPESTIMATE2019,errors='coerce')
part=s[s.SUMLEV.isin([157])].copy(); part['fips']=part.STATE*1000+part.COUNTY                          # place parts by county
cou=s[s.SUMLEV==61].copy(); cou['fips']=cou.STATE*1000+cou.COUNTY                                       # MCDs (New England etc.)
ctot=s[s.SUMLEV==50].copy(); ctot['fips']=ctot.STATE*1000+ctot.COUNTY; cp=ctot.set_index('fips')['pop']
R=[]
o=pd.read_csv('raw/reforms/obi_zoning_reform_tracker_2026-10-01.csv',encoding='latin1'); o['y']=o['Time Status'].str.extract(r'(\d{4})\s*$').astype(float); o=o[(o['Reform Phase']=='Approved')&o.y.notna()]
for _,r in o.iterrows(): R.append((nz(r['Municipality Name'].encode('latin1','ignore').decode('utf8','ignore').replace('é','e')),r['State Short'].strip(),int(r.y),'OBI',r['Reform Type']))
x=pd.read_excel('raw/reforms/nahb_zoning_reform_policy_tracker.xlsx',sheet_name=0).iloc[:,:9]; x.columns=['jur','state','st','jt','title','desc','rtype','enact','eff']; x['y']=pd.to_numeric(x.enact.astype(str).str.extract(r'(\d{4})')[0])
x=x[~x.jt.astype(str).str.lower().str.contains('state')&x.y.notna()]
for _,r in x.iterrows(): R.append((nz(str(r.jur).split(',')[0].split('/')[0]),str(r.st).strip()[:2],int(r.y),'NAHB'+('-county' if 'county' in str(r.jt).lower() else ''),str(r.rtype)[:120]))
p=pd.read_csv('data/prn_parking.csv'); p=p[(p.rt=='rm_min')&(p.status=='adopted')&p.scope.fillna('').str.contains('citywide')&p.land.fillna('').str.contains('all uses|residential|multi')&p.y.notna()]
for _,r in p.iterrows(): R.append((nz(r['name']),ST.get(r.state,'?'),int(r.y),'PRN','parking minimums removed'))
R=pd.DataFrame(R,columns=['nm','ab','y','src','rtype']); R['key']=R.nm+'|'+R.ab
P=pd.concat([part[['key','fips','pop']],cou[['key','fips','pop']]]); P=P[P['pop']>0]; P=P.sort_values('pop').drop_duplicates(['key','fips'],keep='last')
P.loc[P.key=='new york|NY','key']='new york city|NY'
m=R.merge(P,on='key',how='left'); cc=ctot.assign(k2=ctot.NAME.map(nz)+'|'+ctot.ab.astype(str)).set_index('k2').fips
um=m.fips.isna(); m.loc[um,'fips']=m[um].key.map(cc[~cc.index.duplicated()]); m.loc[um,'pop']=m[um].fips.map(cp)
print('reforms',len(R),'unmatched',sorted(set(m[m.fips.isna()].key))[:25]); m=m[m.fips.notna()]; m['fips']=m.fips.astype(int); m['share']=(m['pop']/m.fips.map(cp)).clip(upper=1); m.to_csv('data/reform_events.csv',index=False)
big=m[m.share>=.25]; f=big.groupby('fips').agg(y=('y','min'),share=('share','max'),n=('key','nunique'),what=('key',lambda q:'; '.join(sorted(set(q)))[:80])).reset_index(); print('counties with >=25% pop exposed',len(f)); print(f.y.value_counts().sort_index().to_dict()); f.to_csv('data/reform_counties.csv',index=False)
