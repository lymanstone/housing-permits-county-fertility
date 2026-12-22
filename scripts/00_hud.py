"""HUD Residential Construction Permits by County (ArcGIS layer 24) -> raw/hud/hud_permits.parquet"""
import json,urllib.request,urllib.parse,sys
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
B="https://services.arcgis.com/VTyQ9soqVukalItT/arcgis/rest/services/Residential_Construction_Permits_by_County/FeatureServer/24"
def get(u):
    r=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"})
    return json.load(urllib.request.urlopen(r,timeout=90))
m=get(B+"?f=json"); print(len(m['fields']),[f['name'] for f in m['fields']][:22],[f['name'] for f in m['fields']][-6:])
def page(o): return [f['attributes'] for f in get(B+"/query?"+urllib.parse.urlencode(dict(where="1=1",outFields="*",returnGeometry="false",resultOffset=o,resultRecordCount=1000,orderByFields=m['objectIdField'],f="json")))['features']]
with ThreadPoolExecutor(4) as ex: rows=sum(ex.map(page,range(0,4000,1000)),[])
d=pd.DataFrame(rows); print(d.shape); d.to_parquet(sys.argv[1])
