"""Check the FE engine against pyfixest."""
import sys; sys.path.insert(0,'scripts')
from lib import *; import time
d=panel(); 
for k in range(1,5): d[f'L{k}']=shift(d,'s_utot',k)
d=d[d.main&d.year.between(1991,2025)]; xs=[f'L{k}' for k in range(1,5)]
import pyfixest as pf
for fe,fs in ((('fips','st#year'),'fips+st^year'),(('fips','cz#year'),'fips+cz^year')):
    t=time.time(); r=fit(d,'lgfr',xs,fe=fe); t1=time.time()-t; t=time.time(); m=pf.feols(f"lgfr~{'+'.join(xs)}|{fs}",d,vcov={'CRV1':'st'},weights='wt'); 
    print(fs,'mine',[round(r['b'][x],6) for x in xs],[round(r['se'][x],6) for x in xs],r['n'],round(t1,1),'s | pf',m.coef().round(6).tolist(),m.se().round(6).tolist(),m._N,round(time.time()-t,1),'s')
