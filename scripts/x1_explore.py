import sys; sys.path.insert(0,'scripts')
from lib import *
from concurrent.futures import ProcessPoolExecutor
FES={'county+year':dict(fe=('fips','year')),'county+state-yr':dict(fe=('fips','st#year')),'county+CZ-yr':dict(fe=('fips','cz#year')),'+county trend':dict(fe=('fips','st#year'),trend=True)}
def get():
    d=panel()
    for v in ['utot','u1','u2','u34','u5']:
        for k in range(-4,11): d[f'{v}_{k}']=shift(d,f's_{v}',k)
    return d[d.main&d.year.between(1991,2025)]
def A(a):
    o,f=a; d=get(); r=fit(d,o,[f'utot_{k}' for k in range(-4,11)],**FES[f]); 
    return (o,f,r['n'],[f"{100*r['b'][f'utot_{k}']:.2f}{star(pval(r['b'][f'utot_{k}'],r['se'][f'utot_{k}'],r['G']))}" for k in range(-4,11)])
def B(a):
    o,f=a; d=get(); bins={'lead4-1':(-4,-1),'k0':(0,0),'k1':(1,1),'k2-4':(2,4),'k5-7':(5,7),'k8-10':(8,10)}; xs=[]
    for v in ['u1','u2','u34','u5']:
        for n,(a0,b0) in bins.items(): d[f'{v}|{n}']=d[[f'{v}_{k}' for k in range(a0,b0+1)]].mean(axis=1,skipna=False); xs.append(f'{v}|{n}')
    r=fit(d,o,xs,**FES[f]); return (o,f,r['n'],{v:[f"{100*r['b'][f'{v}|{n}']:.2f}{star(pval(r['b'][f'{v}|{n}'],r['se'][f'{v}|{n}'],r['G']))}({100*r['se'][f'{v}|{n}']:.2f})" for n in bins] for v in ['u1','u2','u34','u5']})
if __name__=='__main__':
    J=[(o,f) for o in ['lgfr','lsfr','lcbr','lbirths','lwom','lsmr'] for f in FES]; J2=[(o,f) for o in ['lgfr','lsfr','lwom'] for f in FES]
    with ProcessPoolExecutor(7) as ex:
        a=[ex.submit(A,j) for j in J]; b=[ex.submit(B,j) for j in J2]
        print('100*coef on permits (% of stock) in calendar year t-k; k=-4..10')
        for x in a: o,f,n,v=x.result(); print(f'{o:8}{f:16}{n}',' '.join(f'{q:>8}' for q in v))
        for x in b:
            o,f,n,v=x.result(); print(o,f,n); [print('   ',T[k],q) for k,q in v.items()]
