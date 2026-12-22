"""Relocation tests: (a) commuting-zone and state aggregates, (b) own vs rest-of-CZ permits, (c) decade long differences by detailed structure type."""
import sys; sys.path.insert(0,'scripts')
from lib import *
from concurrent.futures import ProcessPoolExecutor
VS=['u1','u2','u34','u5']; DIV={**dict.fromkeys([9,23,25,33,44,50],1),**dict.fromkeys([34,36,42],2),**dict.fromkeys([17,18,26,39,55],3),**dict.fromkeys([19,20,27,29,31,38,46],4),**dict.fromkeys([10,11,12,13,24,37,45,51,54],5),**dict.fromkeys([1,21,28,47],6),**dict.fromkeys([5,22,40,48],7),**dict.fromkeys([4,8,16,30,32,35,49,56],8),**dict.fromkeys([2,6,15,41,53],9)}
def aggp(lev):
    d=panel(); d=d[d.permyrs.notna()&d.cz.notna()&(d.nyr==35)&(d.permyrs>=.5)]; 
    ms=d[d.year==2000].sort_values('x_w1549').groupby('cz').st.last(); d['cst']=d.cz.map(ms)
    k='cz' if lev=='cz' else 'st'; a=d.groupby([k,'year'])[VS+['utot','hu','hu_l1','births','x_w1549','exp_births','x_pop']].sum(min_count=1).reset_index().rename(columns={k:'fips'})
    a['fips']=a.fips.astype(int); a['st']=a.fips.map(ms) if lev=='cz' else a.fips; a['div']=a.st.map(DIV); a=a[a.st.notna()].sort_values(['fips','year']).reset_index(drop=True)
    for c in ('births','x_w1549','exp_births'): a.loc[a.year<1991,c]=np.nan
    for v in VS+['utot']: a['s_'+v]=100*a[v]/a.hu_l1
    a['lgfr']=np.log(a.births/a.x_w1549); a['lsfr']=np.log(a.births/a.exp_births); a['lwom']=np.log(a.x_w1549); a['wt']=a.fips.map(a.groupby('fips').x_w1549.mean()); a['main']=True
    if lev=='cz': a['main']=a.fips.map(a[a.year==1991].set_index('fips').x_w1549)>=10000
    return a
def lpiv(d,y,vs,fe,h,extra=()):
    d=d.copy(); d['dy']=100*(shift(d,'births',-h)-d.births)/d.hu_l1 if y=='bpu' else 100*(shift(d,y,-h)-d[y]); en,ins,ct=[],[],list(extra)
    for v in vs:
        d['c_'+v]=100*sum(shift(d,v,-j) for j in range(0,max(h-1,1)))/d.hu_l1; en.append('c_'+v); ins.append('s_'+v)
        for j in range(1,5): d[f'{v}_l{j}']=shift(d,'s_'+v,j); ct.append(f'{v}_l{j}')
    return fitiv(d[d.main&d.year.between(1991,2025)],'dy',en,ins,fe=fe,ctrl=ct)
def pre(d,y,vs,fe,h):
    d=d.copy(); d['dy']=100*(shift(d,y,h)-d[y]); ct=[]
    for v in vs:
        for j in range(1,5): d[f'{v}_l{j}']=shift(d,'s_'+v,j); ct.append(f'{v}_l{j}')
    return fit(d[d.main&d.year.between(1991,2025)],'dy',['s_'+v for v in vs],fe=fe,ctrl=ct)
def J1(a):
    lev,y,ty,fe,h=a; vs=['utot'] if ty=='total' else VS; d=aggp(lev)
    if h<0: r=pre(d,y,vs,fe,-h); return [(lev,y,fe[0]+('+u' if len(fe)>1 else ''),v,h,r['b']['s_'+v],r['se']['s_'+v],r['G'],r['n']) for v in vs]
    r=lpiv(d,y,vs,fe,h); return [(lev,y,fe[0]+('+u' if len(fe)>1 else ''),v,h,r['b']['c_'+v],r['se']['c_'+v],r['G'],r['n']) for v in vs]
def J2(a):
    y,ty,h=a; d=panel(); d=d[d.cz.notna()].reset_index(drop=True); vs=['utot'] if ty=='total' else VS
    g=d.groupby(['cz','year'])[vs+['hu_l1']].transform('sum'); ro=[]
    for v in vs: d['o_'+v]=(g[v]-d[v].fillna(0)).where(g.hu_l1>d.hu_l1*1.02); d['so_'+v]=100*d['o_'+v]/(g.hu_l1-d.hu_l1); d['ho']=g.hu_l1-d.hu_l1
    d['dy']=100*(shift(d,y,-h)-d[y]); en,ins,ct=[],[],[]
    for v in vs:
        for pf,den,s in ((v,'hu_l1','s_'+v),('o_'+v,'ho','so_'+v)):
            d['c_'+pf]=100*sum(shift(d,pf,-j) for j in range(0,max(h-1,1)))/d[den]; en.append('c_'+pf); ins.append(s)
            for j in range(1,5): d[f'{pf}_l{j}']=shift(d,s,j); ct.append(f'{pf}_l{j}')
    r=fitiv(d[d.main&d.year.between(1991,2025)],'dy',en,ins,fe=('st#year',),ctrl=ct); return [('spill',y,'st#year',e[2:],h,r['b'][e],r['se'][e],r['G'],r['n']) for e in en]
def J3(a):
    y,fe,per,src=a; d=panel(); K=['sfd','sfa','duplex','mf34','mf59','mf1019','mf2049','mf50','mobile']; M=d[d.main].drop_duplicates('fips')[['fips','st','cz','wt']]
    P=d.pivot(index='fips',columns='year',values='births'); W=d.pivot(index='fips',columns='year',values='x_w1549'); E=d.pivot(index='fips',columns='year',values='exp_births'); H=d.pivot(index='fips',columns='year',values='hu')
    def lv(y0): ys=[y0-1,y0,y0+1]; ys=[q for q in ys if 1991<=q<=2025]; D={'lgfr':W,'lsfr':E,'lcbr':d.pivot(index='fips',columns='year',values='x_pop')}; return np.log(P[ys].mean(axis=1)/(D[y][ys].mean(axis=1) if y in D else 1))
    us=pd.read_parquet('data/c_usac.parquet').set_index('fips'); S=pd.read_parquet('data/c_stock_type.parquet'); S={k:g.set_index('fips') for k,g in S.groupby('year')}; S[1990]=pd.DataFrame({k:us[f'{k}_1990'] for k in K})
    Pp=[(1990,2000,1992,2002),(2000,2010,2002,2011),(2010,2020,2011,2021),(2010,2024,2011,2024)]; Pp={'dec':Pp[:3],'0020':Pp[1:3]}[per]; L=[]
    for a0,a1,f0,f1 in Pp:
        m=M.copy().set_index('fips'); m['year']=a0; m['dy']=100*(lv(f1)-lv(f0)); m['y0']=lv(f0); m['dens']=np.log(H[a0]); m['dw']=100*np.log(W[f1]/W[f0]); 
        if src=='permits':
            for v in VS: m['x_'+v]=100*d[d.year.between(a0,a1-1)].groupby('fips')[v].sum()/H[a0]
            xs=['x_'+v for v in VS]
        else:
            tot=S[a0][K].sum(axis=1)
            for v in K: m['x_'+v]=100*(S[a1][v]-S[a0][v])/tot; m['b_'+v]=S[a0][v]/tot
            xs=['x_'+v for v in K]
        L.append(m.reset_index())
    m=pd.concat(L); 
    for x in xs: lo,hi=m[x].quantile([.005,.995]); m[x]=m[x].clip(lo,hi)
    r=fit(m,'dy',xs,fe=fe,ctrl=['y0','dens']); return [(f'LD-{src}-{per}',y,'+'.join(fe),x[2:],0,r['b'][x],r['se'][x],r['G'],r['n']) for x in xs]
if __name__=='__main__':
    A=[('cz',y,t,f,h) for y in ('lgfr','lsfr','bpu') for t in ('total','type') for f in (('div#year',),('st#year',),('div#year','fips')) for h in (-5,-3,3,4,5,7,10) if not(y=='bpu' and h<0)]
    A+=[('st',y,t,f,h) for y in ('lgfr','lsfr') for t in ('total','type') for f in (('year',),('div#year',)) for h in (-5,-3,3,5,7,10)]
    B=[(y,t,h) for y in ('lgfr','lsfr','lwom') for t in ('total','type') for h in (3,5,7)]
    C=[(y,f,p,s) for y in ('lgfr','lcbr','lbirths','lsfr') for f in (('st#year',),('cz#year',),('st#year','fips')) for p in ('dec','0020') for s in ('permits','stock')]
    out=[]
    if 'decades' in sys.argv: A=B=[]  # rerun only the decade comparisons and keep the other rows
    with ProcessPoolExecutor(8) as ex:
        for R in (ex.map(J1,A,chunksize=6),ex.map(J2,B,chunksize=2),ex.map(J3,C,chunksize=2)):
            for r in R: out+=r
    o=pd.DataFrame(out,columns=['lev','y','fe','v','h','b','se','G','n']); o['p']=[pval(b,s,g) for b,s,g in zip(o.b,o.se,o.G)]
    if 'decades' in sys.argv: k=pd.read_csv('output/x4_agg.csv'); o=pd.concat([k[~k.lev.str.startswith('LD')],o],ignore_index=True)
    o.to_csv('output/x4_agg.csv',index=False)
    o['t']=[f'{b:.2f}{star(p)}({s:.2f})' for b,p,s in zip(o.b,o.p,o.se)]; pd.set_option('display.width',250)
    for l in ('cz','st','spill'): print(o[o.lev==l].pivot_table(index=['lev','y','fe','v'],columns='h',values='t',aggfunc='first').to_string())
    q=o[o.lev.str.startswith('LD')]; print(q.pivot_table(index=['lev','y','fe'],columns='v',values='t',aggfunc='first').to_string()); print(o.groupby('lev').n.max())
