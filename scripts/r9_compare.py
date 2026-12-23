"""The two directions side by side, in the form of page one's first figure. Houses -> births: percent change in births from the permit year, per permits worth 1% of the stock. Births -> houses: change in yearly permits (% of stock) from the year before, per 1% more births."""
import sys; sys.path.insert(0,'scripts')
from rlib import *
HZ=[h for h in range(-6,11) if h!=0]
def types(v): return {'u1':['u1','u24','uS','uL'],'u5':['u1','u2','u34','u5'],'utot':['utot']}[v]       # the single-family line is the one in page one's first figure
def h2b(d,y,v,fe,hist,h,cum=False):
    V=types(v); ct=sum([lags(d,['s_'+q],4) for q in V],[])+(lags(d,[y],5,0) if hist else []); d['dy']=100*(shift(d,y,-h)-d[y]); r=fit(d[Sm(d)],'dy',['s_'+q for q in V],fe=fe,ctrl=ct); return r['b']['s_'+v],r['se']['s_'+v],r['n'],r['G']
def b2h(d,y,v,fe,hist,h,cum=False):
    ct=lags(d,[y],4)+(lags(d,['s_u1','s_u24','s_u5'],4) if hist else []); d['dy']=100*sum(shift(d,v,-j) for j in range(0,h+1))/d.hu_l1 if cum else shift(d,'s_'+v,-h)-shift(d,'s_'+v,1)
    r=fit(d[Sm(d)],'dy',[y],fe=fe,ctrl=ct); return r['b'][y]*.01,r['se'][y]*.01,r['n'],r['G']
def job(a):
    y,h=a; d=rpanel(); out=[]
    for fn,fe in (('state',('st#year',)),('cz',('cz#year',))):
        for v in ('u1','u5','utot'):
            for hist in (0,1):
                if h!=0 and not(hist and h<0): out.append(('h2b',y,v,fn,hist,h)+h2b(d,y,v,fe,hist,h))
                if h!=-1 and not(hist and h<0): out.append(('b2h',y,v,fn,hist,h)+b2h(d,y,v,fe,hist,h))
                if hist and h in (4,9): out.append(('b2h_cum',y,v,fn,hist,h)+b2h(d,y,v,fe,hist,h,True))
    return out
def resid(d,x,ct,dep,fe):
    q=d[Sm(d)].dropna(subset=[x,dep,'wt']+ct); F=[codes(*[q[k].values for k in f.split('#')]) for f in fe]; k=np.bincount(F[0])[F[0]]>1; q=q[k]; F=[codes(*[q[k].values for k in f.split('#')]) for f in fe]; w=q.wt.values/q.wt.mean(); M=absorb(q[[x]+ct].values.astype(float),F,w)*np.sqrt(w)[:,None]; return (M[:,0]-M[:,1:]@np.linalg.lstsq(M[:,1:],M[:,0],rcond=None)[0]).std()
def avg(a):
    """one number per direction: average over years 1-4 after the shock, both sides' past held constant; and the size of a typical one-year surprise in each"""
    y,v,fn=a; fe=({'state':'st#year','cz':'cz#year'}[fn],); d=rpanel(); V=types(v); m=Sm(d); out=[]; mean=np.average(d[m].dropna(subset=['s_'+v]).pipe(lambda q:q['s_'+v]),weights=d[m].dropna(subset=['s_'+v]).wt)
    ct=sum([lags(d,['s_'+q],4) for q in V],[])+lags(d,[y],5,0); d['dy']=100*(sum(shift(d,y,-h) for h in range(1,5))/4-d[y]); r=fit(d[m],'dy',['s_'+q for q in V],fe=fe,ctrl=ct); out.append(('h2b',y,v,fn,r['b']['s_'+v],r['se']['s_'+v],r['n'],r['G'],resid(d,'s_'+v,ct+['s_'+q for q in V if q!=v],'dy',fe),mean))
    ct=lags(d,[y],4)+lags(d,['s_u1','s_u24','s_u5'],4); d['dy']=sum(shift(d,'s_'+v,-h) for h in range(1,5))/4-shift(d,'s_'+v,1); r=fit(d[m],'dy',[y],fe=fe,ctrl=ct); out.append(('b2h',y,v,fn,r['b'][y]*.01,r['se'][y]*.01,r['n'],r['G'],100*resid(d,y,ct,'dy',fe),mean)); return out
if __name__=='__main__' and sys.argv[1:]==['avg']:
    with ProcessPoolExecutor(WORK) as ex: R=sum(ex.map(avg,[(y,v,f) for y in OY for v in ('u1','u5','utot') for f in ('state','cz')]),[])
    o=pd.DataFrame(R,columns=['dir','y','v','fe','b','se','n','G','surprise','mean_permits']); o.to_csv('output/r9_avg.csv',index=False); o['p']=[pval(b,s,g) for b,s,g in zip(o.b,o.se,o.G)]; print(o.round(4).to_string())
elif __name__=='__main__':
    with ProcessPoolExecutor(WORK) as ex: R=sum(ex.map(job,[(y,h) for h in range(-6,11) for y in OY],chunksize=1),[])
    o=pd.DataFrame(R,columns=['dir','y','v','fe','hist','h','b','se','n','G']); z=[]
    for (dr,y,v,fe,hs),g in o[o.dir!='b2h_cum'].groupby(['dir','y','v','fe','hist']): z.append((dr,y,v,fe,hs,0 if dr=='h2b' else -1,0.,0.,g.n.max(),g.G.max()))
    o=pd.concat([o,pd.DataFrame(z,columns=o.columns)]).sort_values(['dir','y','v','fe','hist','h']); o.to_csv('output/r9_compare.csv',index=False); o['t']=[f'{b:.3f}{star(pval(b,s,g)) if s>0 else ""}' for b,s,g in zip(o.b,o.se,o.G)]; q=o[(o.fe=='state')&(o.dir!='b2h_cum')]; print(q.pivot_table(index=['y','v','dir','hist'],columns='h',values='t',aggfunc='first').to_string()); print(o[o.dir=='b2h_cum'].pivot_table(index=['fe','y','v'],columns='h',values='t',aggfunc='first').to_string())
    d=rpanel(); d=d[Sm(d)].dropna(subset=['s_u1','births']); w=d.wt; print('births per 10,000 homes',1e4*d.births.sum()/d.hu_l1.sum(),'mean permits % of stock (weighted)',{v:round(np.average(d['s_'+v].fillna(0),weights=w),3) for v in ('u1','u5','utot')},'aggregate',{v:round(100*d[v].sum()/d.hu_l1.sum(),3) for v in ('u1','u5','utot')})
    a=pd.read_csv('output/x8_irf.csv').query("grp=='size' and fe=='st#year' and v=='u1' and y=='lgfr'").set_index('h').b; b=o[(o.dir=='h2b')&(o.y=='lgfr')&(o.v=='u1')&(o.fe=='state')&(o['hist']==0)].set_index('h').b; print('largest gap from page one figure',float((a-b).abs().max()))
