"""Page one's estimate (permits -> births) again, holding the county's birth history constant, so that past births cannot be what drives both."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
from r1_irf import flex
W=['x_w%d'%a for a in range(15,50,5)]; r05=None
def proj(d):
    """growth in births over the next five years that follows from the ages of women already there (2005 national rates by age, no moves)"""
    a=pd.read_parquet('data/c_asfr_us.parquet'); a=a[a.year==2005].set_index('final_age').births/a[a.year==2005].set_index('final_age')['pop']; r=[a[q] for q in range(15,50,5)]; now=sum(d[w]*k for w,k in zip(W,r)); nxt=d.x_p0014/6*r[0]+sum(d[W[i-1]]*r[i] for i in range(1,7)); return np.log(nxt/now)
def job(a):
    y,h,kind=a; d=panel(); d['dy']=100*(shift(d,y,-h)-d[y]); en,ins,ct=[],[],[]
    for v in ('u1','u2','u34','u5'): d['c_'+v]=100*sum(shift(d,v,-j) for j in range(0,max(h-1,1)))/d.hu_l1; en.append('c_'+v); ins.append('s_'+v); ct+=lags(d,['s_'+v],4)
    bc=lags(d,list(dict.fromkeys([y,'lgfr','lbirths'])),5,0); d['proj']=proj(d)
    s=d[Sm(d)].dropna(subset=['dy','proj']+en+ins+ct+bc).reset_index(drop=True)          # same county-years for every version
    bc=[] if kind=='none' else bc+['proj'] if kind=='fore' else bc
    if kind in('flex','fore'): s,bc=flex(s,bc)
    r=fitiv(s,'dy',en,ins,fe=('st#year',),ctrl=ct+bc); return [(y,h,kind,v,r['b']['c_'+v],r['se']['c_'+v],r['n'],r['G']) for v in ('u1','u5')]
if __name__=='__main__':
    with ProcessPoolExecutor(WORK) as ex: R=sum(ex.map(job,[(y,h,k) for k in ('fore','flex','pool','none') for y in OY for h in (4,7,10)],chunksize=1),[])
    o=pd.DataFrame(R,columns=['y','h','kind','v','b','se','n','G']); o.to_csv('output/r7_forward.csv',index=False); o['t']=[f'{b:.2f}{star(pval(b,s,g))}({s:.2f})' for b,s,g in zip(o.b,o.se,o.G)]; print(o.pivot_table(index=['v','kind'],columns=['y','h'],values='t',aggfunc='first',sort=False).to_string())
