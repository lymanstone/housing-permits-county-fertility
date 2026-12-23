"""Shared pieces for the reverse question: do births lead homebuilding? Births are fiscal years (July t-1 to June t); permits are calendar years, so permits in year t start half a year after births in year t."""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
from concurrent.futures import ProcessPoolExecutor
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
WORK=4                                                    # worker processes
OY=['lgfr','lcbr','lbirths','lsfr']; PT=['u1','u24','uS','uL']; CUT=15
def rpanel():
    d=panel(); b=d.bsize5; d['u24']=d.u2+d.u34
    d['uS']=np.where(b<CUT,d.u5,0.0); d['uL']=np.where(b>=CUT,d.u5,0.0)
    for v in ('u24','uS','uL'): d['s_'+v]=100*d[v]/d.hu_l1
    for v in ('uS','uL'): d.loc[d.year<1990,'s_'+v]=np.nan   # building counts start in 1990
    d['uM']=d.u24+d.u5; d['s_uM']=100*d.uM/d.hu_l1
    return d
def lags(d,cols,n,start=1):
    ct=[]
    for c in cols:
        for j in range(start,start+n): d[f'{c}_L{j}']=shift(d,c,j); ct.append(f'{c}_L{j}')
    return ct
Sm=lambda d:d.main&d.year.between(1991,2025)
