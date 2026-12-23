"""JSON files behind the second page (effect of fertility on homebuilding) and the third (both directions side by side). Permit outcomes are in homes per 10,000 existing homes (1% of the stock = 100)."""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np, json
from scipy.stats import t as T
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); O='output/'; P='publish/'
star=lambda p: '***' if p<.01 else '**' if p<.05 else '*' if p<.1 else ''
pv=lambda b,s,G: 2*T.sf(abs(b/s),G-1)
def save(n,df,code,inp):
    rows=json.loads(df.to_json(orient='records',double_precision=5)); meta=[{'label':c,'value':open('scripts/'+c,encoding='utf8').read(),'type':'code','lang':'python'} for c in code]+[{'label':'Input','value':i} for i in inp]
    json.dump({'rows':rows,'meta':meta},open(P+n+'.json','w',encoding='utf8')); print(n,len(rows),os.path.getsize(P+n+'.json')//1024,'KB')
def ci(d,k=1): q=T.ppf(.975,d.G-1); d=d.copy(); d['lo']=k*(d.b-q*d.se); d['hi']=k*(d.b+q*d.se); d['b']=k*d.b; return d
OY=['lgfr','lcbr','lbirths','lsfr']; F=[]; fact=lambda k,v,w: F.append(dict(key=k,value=round(float(v),4),what=w)); PAN=['data/panel.parquet']; txt=lambda b,s,G,d=2: f'{b:.{d}f}{star(pv(b,s,G))} ({s:.{d}f})'
# 1 permits by lag after a 10% rise in births
a=pd.read_csv(O+'r1_irf.csv'); z=a[(a.v=='o_y')|(a.v=='y')].set_index(['fe','y','h']).b; a=ci(a[a.v.isin(['u1','u24','uS','uL'])&(a.h>=0)],100).sort_values(['y','fe','v','h']); save('rirf',a.rename(columns={'y':'outcome','v':'type','h':'years'})[['outcome','fe','type','years','b','lo','hi']],['r1_irf.py','rlib.py','lib.py'],PAN)
for h in (4,10): fact(f'r_last{h}',z['state','lgfr',h],f'percent of a one-year rise in the GFR still there {h} years later')
# 2 long lags
l=pd.read_csv(O+'r2_long.csv').rename(columns={'years':'cohort_years'}); q=l[l.kind=='annual']; save('rlong',ci(q,100).rename(columns={'y':'outcome','v':'type','h':'years'})[['outcome','type','years','b','lo','hi']],['r2_long.py','rlib.py','lib.py'],PAN+['data/c_birthhist.parquet'])
g=q.set_index(['y','v','h']); w=l[l.kind.str.contains('women')].set_index(['y','v','h']); fact('r_long_births',100*g.b['lbirths','utot'].loc[20:28].mean(),'all permits a year, homes per 10,000, 20-28 years after 10% more births (average)'); fact('r_long_births_w',100*w.b['lbirths','utot'].loc[20:28].mean(),'same, with the number of women held constant'); fact('r_long_gfr',100*g.b['lgfr','utot'].loc[20:28].mean(),'same, after a 10% higher GFR')
c=l[(l.kind=='cohort')].set_index(['v','h']); fact('r_coh30',100*c.b['utot',30],'all permits a year, homes per 10,000, 30-34 years after 10% more births per person, births since 1975'); fact('r_coh35',100*c.b['utot',35],'same, 35-39 years after'); fact('r_coh35_se',100*c.se['utot',35],'standard error')
# 3 birth surges and collapses
e=pd.read_csv(O+'r3_es.csv'); s3=pd.read_csv(O+'r3_summary.csv'); e=ci(e[e.y!='s_utot']); m_=e.y!='births'; e.loc[m_,['b','lo','hi']]*=100; e['shock']=e.sign.map({1:'up',-1:'down'}); e=e.rename(columns={'measure':'outcome','y':'series','k':'years'})[['shock','subset','outcome','series','years','b','lo','hi','events']]; z=e[e.years==0].assign(years=-1,b=0.,lo=0.,hi=0.); e=pd.concat([e,z]).sort_values(['shock','outcome','subset','series','years']); save('rshocks',e,['r3_shocks.py','rlib.py','lib.py'],PAN)
q=e[(e.outcome=='lgfr')&(e.subset=='all')].set_index(['shock','series','years']).b; fact('r_up_pre',q['up','s_u1',-5],'house permits five years before a GFR surge, relative to the year before'); fact('r_up_post',q['up','s_u1',8],'house permits eight years after a GFR surge'); fact('r_dn_pre',q['down','s_u1',-5],'house permits five years before a GFR drop'); fact('r_dn_low',q['down','s_u1',2],'house permits two years after a GFR drop')
n=s3[(s3.measure=='lgfr')&(s3.subset=='all')&(s3.y=='births')].set_index('sign'); fact('r_n_up',n.events[1],'GFR surges'); fact('r_n_dn',n.events[-1],'GFR drops'); fact('r_up_size',n.p48[1],'GFR 4-8 years after a surge, relative to the year before')
# 4 chance baby booms
k=pd.read_csv(O+'r5_luck.csv'); sh=pd.read_csv(O+'r5_share.csv').set_index(['lo','hi']); x=k[(k.lo==300)&(k.past==0)]; zz=x[x.h==0].assign(h=-.5,b=0.,se=0.); x=ci(x); neg=x.h<0; x.loc[neg,['b','lo','hi']]=x.loc[neg,['b','lo','hi']]; save('rluck',x.rename(columns={'v':'type','h':'years'})[['type','years','b','lo','hi','n','counties']],['r5_luck.py','rlib.py','lib.py'],PAN)
i=x.set_index(['v','h']); r5=pd.read_csv(O+'r5_scaled.csv'); fact('r_chance',100*sh.chance[300,3000],'percent of the year-to-year surprise in births that is chance, counties with 300-3,000 women 15-49'); fact('r_chance_n',sh.counties[300,3000],'counties'); fact('r_chance_med',sh.med_births[300,3000],'births in the median county-year')
for v,m in (('u1','house'),('u5','apartment'),('utot','all')): fact('r_luck_'+v,i.b[v,4],f'{m} permits per 100 extra babies, year 0-4'); fact('r_luckhi_'+v,i.hi[v,4],'upper end of the 95% interval'); fact('r_lucklo_'+v,i.lo[v,4],'lower end of the 95% interval')
# 5 births that local building did not cause
r=pd.read_csv(O+'r8_robust.csv'); ab=pd.read_csv(O+'r4_abortion.csv'); ab=ab[(ab.fe=='fips+st#year')&(ab.h==4)]; R=[]
for y in OY:
    def row(k,src,where,st,f):
        f=f and {v:(100*q[0],100*q[1],q[2]) for v,q in f.items()}
        R.append(dict(id=y+'|'+k,outcome=y,source=src,places=where,strength=st,**{c:(txt(*f[v],d=1) if f else 'Too weak to use') for c,v in (('sf','u1'),('mf','u5'))},**{c+z:(f[v][j] if f else None) for c,v in (('sf','u1'),('mf','u5')) for j,z in ((0,'_b'),(1,'_se'))}))
    a5=r5[r5.y==y].set_index('v'); row('luck','Chance, from year to year',f'{int(sh.counties[300,3000])} counties with 300–3,000 women',f'{100*sh.chance[300,3000]:.0f}% chance',{v:(a5.b[v],a5.se[v],a5.G[v]) for v in ('u1','u5')})
    b=r[(r.spec=='National birth trends by ethnic group')&(r.y==y)].set_index('v'); row('eth','National birth trends by ethnic group','Main sample',f'F = {b.F["u1"]:.0f}',{v:(b.b[v],b.se[v],b.G[v]) for v in ('u1','u5')} if b.F['u1']>=10 else None)
    b=ab[ab.y==y].set_index('v'); row('abortion','Longer trips to an abortion provider','Main sample, births 2010–2021',f'F = {b.F["u1"]:.0f}',{v:(b.iv[v],b.iv_se[v],b.G[v]) for v in ('u1','u5')} if b.F['u1']>=10 else None)
    if y=='lgfr': fact('r_ab_first',b['first']['u1'],'percent rise in the GFR per 100 miles further to an abortion provider')
save('routside',pd.DataFrame(R),['r5_luck.py','r8_robust.py','r4_abortion.py','rlib.py','lib.py'],PAN+['data/natl_gfr_group.csv','Myers Abortion Facility Database']); print(pd.DataFrame(R).iloc[:,:7].to_string())
# 6 the first page's estimate with birth history held constant
f=pd.read_csv(O+'r7_forward.csv'); K={'none':'Nothing about past births','pool':'Births and birth rates in the past five years','flex':'The same, weighted separately for each year','fore':'All of that, plus births forecastable from the ages of women already there'}; R=[]
for y in OY:
    for kd,nm in K.items():
        q=f[(f.y==y)&(f.kind==kd)].set_index(['v','h']); o=dict(id=y+'|'+kd,outcome=y,held=nm); 
        for v,c_ in (('u1','sf'),('u5','mf')):
            for h in (4,7,10): o[f'{c_}{h}']=txt(q.b[v,h],q.se[v,h],q.G[v,h]); o[f'{c_}{h}_b']=q.b[v,h]; o[f'{c_}{h}_se']=q.se[v,h]
        R.append(o)
        if y=='lgfr': fact('r_fw_'+kd,q.b['u1',4],f'GFR per 1% of stock in houses, year 4, holding constant: {nm}'); fact('r_fwm_'+kd,q.b['u5',4],f'same, 5+ units')
save('rforward',pd.DataFrame(R),['r7_forward.py','rlib.py','lib.py'],PAN)
# 7 specifications
G={'Baseline: state x year FE':'Comparison group','CZ x year FE':'Comparison group','Year FE only':'Comparison group','State x year + county FE':'Comparison group','CZ x year + county FE':'Comparison group','Cluster by CZ':'Comparison group','Whole commuting zones':'Comparison group','Unweighted':'Sample','Counties with 20,000+ women':'Sample','All counties with 1,000+ women':'Sample','Drop Katrina and Camp Fire areas':'Sample','Drop CA, FL, AZ, NV':'Sample','Drop Texas':'Sample','Births 1995-2004':'Period','Births 2005-2012':'Period','Births 2013-2021':'Period','Drop 2004-2011 births':'Period','Births forecastable from the ages of women already there':'Other tests','Placebo: deaths in place of births':'Other tests'}
NM={'State x year + county FE':'State × year FE, plus county FE','CZ x year + county FE':'CZ × year FE, plus county FE','Control: number of women 15-49':'Control for the number of women 15–49','Control: past income, earnings, UI, house prices':'Control for past income, jobless benefits, and prices','Winsorize permits at 99th pct':'Winsorize permits at 99th percentile','Births forecastable from the ages of women already there':'Births forecastable from women’s ages','Past permits weighted separately for each year':'Past permits weighted separately by year','Past permits weighted by year, CZ x year FE':'Past permits weighted by year, CZ × year FE'}
import re; nice=lambda s_: NM.get(s_) or re.sub(r'(\d)-(\d)',r'\1–\2',s_.replace(' x ',' × ')); L=[]
q=ci(r[r.set.isin(['spec','cz','fore','het'])],100); gl=['Comparison group','Sample','Period','Controls','Other tests','Type of county']
for (y,st,sp),d in q.groupby(['y','set','spec'],sort=False):
    d=d.set_index('v'); g_='Type of county' if st=='het' else G.get(sp,'Controls'); o=dict(id=y+'|'+nice(sp),outcome=y,group=g_,spec=nice(sp)); 
    for v,c_ in (('u1','sf'),('u5','mf')): o.update({c_:d.b[v],c_+'_lo':d.lo[v],c_+'_hi':d.hi[v]})
    L.append(o)
b=pd.DataFrame(L); b['g']=b.group.map(gl.index); b['o']=b.outcome.map(OY.index); b=b.sort_values(['o','g'],kind='stable').drop(columns=['o','g']); assert b.id.is_unique and b.groupby('outcome').size().nunique()==1; save('rrobust',b,['r8_robust.py','rlib.py','lib.py'],PAN); print(b[b.outcome=='lgfr'].round(2).to_string())
tt=pd.read_csv(O+'r8_total.csv').set_index(['kind','y','v'])
for v,vv in (('u1','sf'),('u5','mf'),('utot','all')): q_=tt.loc[('flex, women held constant','lbirths',v)]; fact(f'r_{vv}_flexw_n',100*q_.b,f'permits over five years per 10% more births, past permits weighted by year and number of women held constant ({v})'); fact(f'r_{vv}_flexw_n_se',100*q_.se,'standard error')
S=r.set_index(['spec','y','v']); B='Baseline: state x year FE'; FL='Past permits weighted separately for each year'
for kk,sp in (('base',B),('flex',FL),('no','No control for past permits'),('d0411','Drop 2004-2011 births'),('p1','Births 1995-2004'),('p2','Births 2005-2012'),('p3','Births 2013-2021'),('cz','Whole commuting zones'),('w','Control: number of women 15-49'),('cfe','State x year + county FE'),('czfe','CZ x year + county FE'),('dead','Placebo: deaths in place of births'),('fore','Births forecastable from the ages of women already there')):
    for y,yy in (('lgfr',''),('lbirths','_n')):
        for v,vv in (('u1','sf'),('u5','mf')): fact(f'r_{vv}_{kk}{yy}',100*S.b[sp,y,v],f'permits over five years, homes per 10,000, per 10% more ({y}, {v}): {sp}'); fact(f'r_{vv}_{kk}{yy}_se',100*S.se[sp,y,v],'standard error')
fact('r_mean_all',100*pd.read_csv(O+'r9_avg.csv').query("v=='utot'").mean_permits.iloc[0],'average permits for all homes a year, homes per 10,000')
sd=pd.read_csv(O+'r6_sd.csv'); sd=sd[(sd.L==4)&(sd.fe=='st#year')]; mean=sd.groupby('H').mean_permits.first(); fact('r_mean_sf',100*mean['s_u1'],'average house permits a year, homes per 10,000'); fact('r_mean_mf',100*mean['s_u5'],'average 5+ unit permits a year, homes per 10,000')
fact('r_sf_more',100*S.b[B,'lgfr','u1']/(5*mean['s_u1']),'percent more house permits than usual over five years, per 10% higher GFR'); fact('r_mf_more',100*S.b[B,'lgfr','u5']/(5*mean['s_u5']),'percent more 5+ unit permits than usual over five years, per 10% higher GFR')
# ---- third page ----
o=pd.read_csv(O+'r9_compare.csv'); q=ci(o[(o.dir!='b2h_cum')]); q['held']=q['hist'].map({0:'own',1:'both'}); q=q.rename(columns={'dir':'direction','y':'outcome','v':'type','h':'years'}).sort_values(['direction','outcome','type','fe','held','years']); save('compare',q[['direction','outcome','type','fe','held','years','b','lo','hi']],['r9_compare.py','rlib.py','lib.py'],PAN)
v=pd.read_csv(O+'r9_avg.csv'); vs=v[v.fe=='state'].set_index(['dir','y','v']); gr=pd.read_csv(O+'r6_granger.csv'); gr=gr[(gr.L==4)&(gr.fe=='st#year')].set_index(['dir','B','H']); R=[]; K=[]
for (y,t_,fe_),q in v.groupby(['y','v','fe'],sort=False):
    q=q.set_index('dir'); sB,sH,mu=q.surprise['b2h'],q.surprise['h2b'],q.mean_permits['b2h']; K+=[dict(outcome=y,type=t_,fe=fe_,size=z,births_to_building=a,building_to_births=b) for z,(a,b) in {'one':(1,1),'usual':(100/mu,mu/100),'typical':(100*sB/sH,100*sH/sB)}.items()]
TN={'u1':'Houses','u5':'Apartments (5+)','utot':'All homes'}
for y in OY:
    for t_ in ('u1','u5','utot'):
        f_,g_=vs.loc[('b2h',y,t_)],vs.loc[('h2b',y,t_)]; sB,sH,mu=f_.surprise,g_.surprise,f_.mean_permits       # typical surprise in births (%), in permits (% of stock), and mean permits (% of stock)
        W_={'one':(1,1),'usual':(100/mu,mu/100),'typical':(100*sB/sH,100*sH/sB)}
        for z,(a,b) in W_.items():
            nm,un,d1,d2={'one':('1%: fertility up 1%, or permits worth 1% of the housing stock','% of the housing stock; % of the fertility measure',4,2),'usual':('1% above usual: fertility up 1%, or permits 1% above an average year','% of an average year’s permits; % of the fertility measure',2,3),'typical':('A typical one-year surprise in each','% of a typical surprise on the other side',1,1)}[z]
            cell=lambda q,k,dd: f'{"-" if q.b<0 else "+"}{abs(k*q.b):.{dd}f}%{star(pv(q.b,q.se,q.G))} ({k*q.se:.{dd}f})'
            R.append(dict(id=f'{y}|{t_}|{z}',outcome=y,type=TN[t_],size=nm,units=un,b2h=cell(f_,a,d1),h2b=cell(g_,b,d2),b2h_b=a*f_.b,b2h_se=a*f_.se,h2b_b=b*g_.b,h2b_se=b*g_.se))
        if t_=='u1' and y in ('lgfr','lbirths'):
            q_='' if y=='lgfr' else '_n'; fact('c_a_b'+q_,f_.b,'average yearly change in house permits over the next four years per 1% more births, % of the housing stock'); fact('c_a_h'+q_,g_.b,'average change in births over the next four years per permits for houses worth 1% of the stock, %'); fact('c_u_b'+q_,100*f_.b/mu,'same as c_a_b, in % of average permits'); fact('c_u_h'+q_,g_.b*mu/100,'% change per 1% more house permits than average'); fact('c_t_b'+q_,100*f_.b*sB/sH,'effect of a typical surprise in births, % of a typical surprise in house permits'); fact('c_t_h'+q_,100*g_.b*sH/sB,'effect of a typical surprise in house permits, % of a typical surprise in births')
            fact('c_sB'+q_,sB,'typical one-year surprise, %'); fact('c_sH'+q_,sH,'typical one-year surprise in house permits, % of the stock'); fact('c_nB'+q_,1/sB,'1% in typical surprises'); fact('c_nH'+q_,1/sH,'permits worth 1% of the stock, in typical surprises'); fact('c_sHu'+q_,100*sH/mu,'typical surprise in house permits, % of an average year')
for y,q_ in (('lgfr',''),('lbirths','_n')): fact('c_ex_h'+q_,gr.partR2['h2b',y,'s_u1'],'share of remaining variation in births explained by four years of past house permits, %'); fact('c_ex_b'+q_,gr.partR2['b2h',y,'s_u1'],'share of remaining variation in house permits explained by four years of past births, %')
Z=pd.DataFrame(R)
save('comparesize',Z,['r9_compare.py','rlib.py','lib.py'],PAN); save('comparescale',pd.DataFrame(K),['r9_compare.py','rlib.py','lib.py'],PAN); print(Z[Z.outcome=='lgfr'][['type','size','b2h','h2b']].to_string())
x3=pd.read_csv(O+'x3_scaled.csv'); x3=x3[x3.x.isna()&(x3.fe=='st-yr')&(x3.h==4)].set_index(['y','v']); R=[]
for y in OY:
    for v,nm in (('u1','Houses'),('u5','Apartments (5+)'),('utot','All homes')):
        u,uf,w=tt.loc[('base',y,v)],tt.loc[('flex',y,v)],x3.loc[(y,v)]; R.append(dict(id=y+'|'+v,outcome=y,type=nm,b2h=txt(10*u.b,10*u.se,u.G,1),b2h_flex=txt(10*uf.b,10*uf.se,uf.G,1),h2b=txt(w.b,w.se,w.G),b2h_b=10*u.b,b2h_se=10*u.se,b2h_flex_b=10*uf.b,b2h_flex_se=10*uf.se,h2b_b=w.b,h2b_se=w.se))
save('comparetable',pd.DataFrame(R),['r8_robust.py','x3_scaled.py','rlib.py','lib.py'],PAN); print(pd.DataFrame(R).iloc[:,:6].to_string())
d=pd.read_parquet('data/panel.parquet',columns=['main','year','births','hu_l1']); d=d[d.main&d.year.between(1991,2025)].dropna(); per=1e4*d.births.sum()/d.hu_l1.sum(); fact('c_births',per,'births a year per 10,000 homes, main sample, 1991-2025'); fact('c_ex100',per*x3.b['lbirths','u1']/100,'extra births a year four years on, per 100 houses added to 10,000 homes'); fact('c_exb1',per*.01,'extra births a year when births run 1% higher, county of 10,000 homes'); fact('c_gfr100',x3.b['lgfr','u1'],'GFR four years after 1% of the stock is added in houses, %'); fact('c_exw',1e4*tt.b['flex, women held constant','lbirths','u1']/10/100,'extra houses over five years per 1% more births, past permits weighted by year and women held constant'); fact('c_exb',per*.05,'extra babies over five years when births run 1% higher, county of 10,000 homes'); fact('c_exh',1e4*tt.b['base','lbirths','u1']/10/100,'extra houses permitted over those five years'); fact('c_exh_flex',1e4*tt.b['flex','lbirths','u1']/10/100,'same, past permits weighted by year')
F=pd.DataFrame(F); assert F.key.is_unique; print(F.to_string()); save('rfacts',F,['y3_reverse.py'],['output/r*.csv'])
