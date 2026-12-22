"""LP-IV: change in outcome from fy p to p+h per 1% of stock actually permitted over p..p+h-2, instrumented by the year-p permit rate (by type)."""
import sys; sys.path.insert(0,'scripts')
from lib import *
from concurrent.futures import ProcessPoolExecutor
VS=['u1','u2','u34','u5']
def job(a):
    y,ty,fe,h,extra=a; vs={'total':['utot'],'type':VS}[ty]; d=panel()
    if y=='bpu': d['dy']=100*(shift(d,'births',-h)-d.births)/d.hu_l1              # extra annual births per 100 units of stock -> per unit
    else: d['dy']=100*(shift(d,y,-h)-d[y])
    en=[];ins=[];ct=[]
    for v in vs:
        d['c_'+v]=100*sum(shift(d,v,-j) for j in range(0,max(h-1,1)))/d.hu_l1; en.append('c_'+v); ins.append('s_'+v)
        for j in range(1,5): d[f'{v}_l{j}']=shift(d,'s_'+v,j); ct.append(f'{v}_l{j}')
    if 'pre' in extra: d['g3']=shift(d,y if y!='bpu' else 'lbirths',1)-shift(d,y if y!='bpu' else 'lbirths',4); ct.append('g3')
    if 'econ' in extra:
        for q in ('linc','learn','lui','lhpi'): d['d_'+q]=shift(d,q,-min(h,3))-d[q]; d['dl_'+q]=d[q]-shift(d,q,3); ct+=['d_'+q,'dl_'+q]
    d=d[d.main&d.year.between(1991,2025)]; r=fitiv(d,'dy',en,ins,fe=fe,ctrl=ct); return a,[(v,r['b']['c_'+v],r['se']['c_'+v],r['F']['c_'+v],r['n'],r['G']) for v in vs]
if __name__=='__main__':
    FE={'st-yr':('st#year',),'cz-yr':('cz#year',),'st-yr+cty':('st#year','fips')}; N={v:k for k,v in FE.items()}
    J=[(y,t,f,h,()) for y in ('lgfr','lcbr','lbirths','lsfr','lwom','bpu') for t in ('total','type') for f in FE.values() for h in (3,4,5,7,10)]+[('lgfr','type',f,h,x) for f in FE.values() for h in (3,4,5,7) for x in (('pre',),('econ',),('pre','econ'))]
    out=[]
    with ProcessPoolExecutor(7) as ex:
        for a,r in ex.map(job,J,chunksize=4):
            for v,b,se,F,n,G in r: out.append((a[0],'+'.join(a[4]),N[a[2]],v,a[3],b,se,F,n,G))
    o=pd.DataFrame(out,columns=['y','x','fe','v','h','b','se','F','n','G']); o['p']=[pval(b,s,g) for b,s,g in zip(o.b,o.se,o.G)]; o.to_csv('output/x3_scaled.csv',index=False)
    o['t']=[f'{b:.2f}{star(p)}({s:.2f})' for b,p,s in zip(o.b,o.p,o.se)]; print(o.pivot_table(index=['y','x','fe','v'],columns='h',values='t',aggfunc='first').to_string()); print(o.groupby(['fe','v','h']).F.min().unstack().round(0).to_string())
