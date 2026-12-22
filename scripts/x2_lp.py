import sys; sys.path.insert(0,'scripts')
from lib import *
from concurrent.futures import ProcessPoolExecutor
VS=['u1','u2','u34','u5']; HZ=[-6,-5,-4,-3,-2,-1,1,2,3,4,5,6,7,8,9,10]
def prep(y,vs,h,nl=4):
    d=panel(); d['dy']=100*(shift(d,y,-h)-d[y]); ct=[]
    for v in vs:
        for j in range(1,nl+1): d[f'{v}_l{j}']=shift(d,f's_{v}',j); ct.append(f'{v}_l{j}')
    return d[d.main&d.year.between(1991,2025)],ct
def job(a):
    y,ty,fe,h=a; vs=['utot'] if ty=='total' else VS; d,ct=prep(y,vs,h); r=fit(d,'dy',[f's_{v}' for v in vs],fe=fe,ctrl=ct); return a,[(v,r['b'][f's_{v}'],r['se'][f's_{v}'],r['n'],r['G']) for v in vs]
if __name__=='__main__':
    FE={'st-yr':('st#year',),'cz-yr':('cz#year',),'st-yr+cty':('st#year','fips')}
    J=[(y,t,f,h) for y in ('lgfr','lsfr','lwom','lbirths','lsmr') for t in ('total','type') for f in FE.values() for h in HZ]; N={v:k for k,v in FE.items()}; out=[]
    with ProcessPoolExecutor(8) as ex:
        for a,r in ex.map(job,J,chunksize=8):
            for v,b,se,n,G in r: out.append((a[0],N[a[2]],v,a[3],b,se,n,G))
    o=pd.DataFrame(out,columns=['y','fe','v','h','b','se','n','G']); o['p']=[pval(b,s,g) for b,s,g in zip(o.b,o.se,o.G)]; o.to_csv('output/x2_lp.csv',index=False)
    o['t']=[f'{b:.2f}{star(p)}' for b,p in zip(o.b,o.p)]; print(o.pivot_table(index=['y','fe','v'],columns='h',values='t',aggfunc='first').to_string()); print(o.groupby('h').n.max().to_dict())
