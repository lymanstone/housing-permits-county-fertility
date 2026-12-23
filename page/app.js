const OY=['lgfr','lcbr','lbirths','lsfr'];
const NAME={lgfr:'GFR',lcbr:'Crude birth rate',lbirths:'Births',lsfr:'Age-standardized fertility',lwom:'Women ages 15–49',bpu:'Extra births a year per added unit',r:'Permits',lhu:'Stock',s_utot:'All permits',s_u5:'Apartment permits',s_u1:'House permits'};
const FAM="'HP Sans', Lato, 'Helvetica Neue', Arial, sans-serif";
const IFS={panel:'#FFF8F3',ink:'#121212',ink2:'#4D5461',src:'#2A2A2A',axis:'#A6A6A6',rule:'#E2DED9',mut:'#898583',c0:'#1C1678',c1:'#FF831D',c2:'#7773AE',c3:'#BE5500',logo:'#1C1678'};
const CSSV={panel:'var(--color-panel)',ink:'var(--color-fg)',ink2:'var(--color-fg-muted)',axis:'var(--hp-axis)',rule:'var(--hp-rule)',mut:'var(--hp-mut)',c0:'var(--hp-c0)',c1:'var(--hp-c1)',c2:'var(--hp-c2)',c3:'var(--hp-c3)'};
let pickO='lgfr',pickCase=null;
const val=(id)=>document.querySelector('#'+id)?.value;
const S={get o(){return pickO},get fe(){return val('irf-fe')||'state'},get sfe(){return val('sc-fe')||'state'},get shock(){return val('ev-s')||'SF'},get sub(){return val('ev-g')||'all'},get case(){return pickCase??'Nashville downtown code (Davidson Co.)'},
  get rfe(){return val('r-fe')||'state'},get rsh(){return val('r-sh')||'up'},get rsub(){return val('r-sub')||'all'},get cty(){return val('c-type')||'u1'},get csz(){return val('c-size')||'one'},get cfe(){return val('c-fe')||'state'},get chold(){return val('c-hold')||'own'},get zhold(){return val('z-hold')||'own'}};
const sg=(v,d=2)=>{const t=Math.abs(v).toFixed(d);return (+t===0?'':v>0?'+':'−')+t};
const plain=(v,d=2)=>(v<0?'−':'')+Math.abs(v).toFixed(d);
const rowsOf=(id)=>{const g=dash.data(id);return g.status==='ok'?g.data:null};

/* text measured on a canvas, so the page and the downloaded figure lay out the same way */
const pen=document.createElement('canvas').getContext('2d');
const wid=(t,s=12.5,w=400)=>{pen.font=`${w} ${s}px ${FAM}`;return pen.measureText(t).width};
function wrap(t,max,s,w){const out=[];let line='';for(const q of String(t).split(/\s+/).filter(Boolean)){const n=line?line+' '+q:q;if(!line||wid(n,s,w)<=max)line=n;else{out.push(line);line=q}}if(line)out.push(line);return out}

/* a scene is a list of marks; one painter draws it as SVG on the page, another on a canvas for the PNG */
function scene(W,H){const it=[];return {W,H,it,hits:[],hover:null,
  line(x1,y1,x2,y2,c,w=1,o={}){it.push({k:'path',d:`M${x1},${y1}L${x2},${y2}`,stroke:c,w,...o})},
  path(d,o){it.push({k:'path',d,...o})},
  dot(x,y,r,c,ring){it.push({k:'path',d:`M${x-r},${y}a${r},${r} 0 1,0 ${2*r},0a${r},${r} 0 1,0 ${-2*r},0Z`,fill:c,stroke:ring?'panel':null,w:1.5})},
  text(x,y,t,o={}){it.push({k:'text',x,y,t:String(t),a:'start',s:12.5,b:400,c:'ink',...o})},
  hit(x,y,w,h,tx,ty,lines){this.hits.push({x,y,w,h,tx,ty,lines})}}}
function toSVG(el,sc,aria){el.replaceChildren();const s=d3.select(el).append('svg').attr('height',sc.H).attr('role','img').attr('aria-label',aria);
  for(const m of sc.it){if(m.k==='text'){const t=s.append('text').attr('x',m.x).attr('y',m.y).attr('text-anchor',m.a).style('font-size',m.s+'px').style('font-weight',m.b).style('fill',CSSV[m.c]).text(m.t);if(m.halo)t.style('paint-order','stroke').style('stroke',CSSV.panel).style('stroke-width',4).style('stroke-linejoin','round')}
    else s.append('path').attr('d',m.d).style('fill',m.fill?CSSV[m.fill]:'none').style('stroke',m.stroke?CSSV[m.stroke]:'none').style('stroke-width',m.w||1).style('stroke-linejoin','round').style('stroke-linecap',m.cap||'butt').style('stroke-dasharray',m.dash?m.dash.join(' '):null).style('opacity',m.op??null)}
  const t=document.createElement('div');t.className='hp-tip';t.hidden=true;el.append(t);
  const show=(lines,x,y)=>{t.replaceChildren(...lines.map((q,i)=>{const d=document.createElement('div');d.textContent=q;if(!i)d.style.fontWeight=700;return d}));t.hidden=false;const w=t.offsetWidth;t.style.left=Math.max(0,Math.min(el.clientWidth-w,x-w/2))+'px';t.style.top=(y-t.offsetHeight-12)+'px'};
  if(sc.hover){const h=sc.hover,c=s.append('circle').attr('r',5).style('fill',CSSV[h.color]).style('stroke',CSSV.panel).style('stroke-width',2).attr('display','none');
    s.append('rect').attr('width',sc.W).attr('height',sc.H-30).style('fill','transparent').on('pointermove pointerdown',(e)=>{const m=d3.pointer(e,s.node())[0],r=d3.least(h.rows,(q)=>Math.abs(h.x(q.x)-m));c.attr('display',null).attr('cx',h.x(r.x)).attr('cy',h.y(r.b));show(h.lines(r),h.x(r.x),h.y(r.b))}).on('pointerleave',()=>{c.attr('display','none');t.hidden=true})}
  for(const h of sc.hits)s.append('rect').attr('x',h.x).attr('y',h.y).attr('width',h.w).attr('height',h.h).style('fill','transparent').on('pointermove pointerdown',()=>show(h.lines,h.tx,h.ty)).on('pointerleave',()=>{t.hidden=true})}
function toCanvas(g,sc,x,y,k){g.save();g.translate(x,y);g.scale(k,k);for(const m of sc.it){g.globalAlpha=m.op??1;
    if(m.k==='text'){g.font=`${m.b} ${m.s}px ${FAM}`;g.textAlign=m.a==='middle'?'center':m.a;g.textBaseline='alphabetic';if(m.halo){g.strokeStyle=IFS.panel;g.lineWidth=4;g.lineJoin='round';g.strokeText(m.t,m.x,m.y)}g.fillStyle=IFS[m.c];g.fillText(m.t,m.x,m.y)}
    else{const p=new Path2D(m.d);if(m.fill){g.fillStyle=IFS[m.fill];g.fill(p)}if(m.stroke){g.strokeStyle=IFS[m.stroke];g.lineWidth=m.w||1;g.lineJoin='round';g.lineCap=m.cap||'butt';g.setLineDash(m.dash||[]);g.stroke(p);g.setLineDash([])}}}
  g.restore()}

/* line with a 95% band: rows {x,b,lo,hi} */
function lineScene(W,H,rows,{dom,fix,color,x0=0,name,unit='%',xt=(d)=>d<0?'−'+-d:String(d),xl='Years from permits',tl,d,mark}){
  const s=scene(W,H),y=d3.scaleLinear().domain(dom).range([H-38,8]);if(!fix)y.nice(5);
  const tk=y.ticks(5),dg=d3.max(tk,(q)=>(String(+q.toFixed(3)).split('.')[1]||'').length),L=Math.ceil(d3.max(tk,(v)=>wid(plain(v,dg))))+8,end=rows[rows.length-1],el=sg(end.b,d??(unit==='%'?1:2)),d2=d??2;
  const x=d3.scaleLinear().domain(d3.extent(rows,(r)=>r.x)).range([L+4,W-wid(el,12.5,700)-9]);
  tk.forEach((v)=>s.text(L-7,y(v)+4,plain(v,dg),{a:'end'}));
  s.line(L,y(0),W,y(0),'axis',1);s.line(x(x0),8,x(x0),H-38,'axis',1,{dash:[4,3]});
  x.ticks(Math.max(2,Math.floor((W-L)/(tl||42)))).filter((d)=>d%1===0).forEach((d)=>s.text(x(d),H-21,xt(d),{a:'middle'}));
  s.text((L+W)/2,H-4,xl,{a:'middle',c:'ink2'});
  const cl=(v)=>Math.max(y.domain()[0],Math.min(y.domain()[1],v));
  if(rows[0].lo!==undefined)s.path(d3.area().x((r)=>x(r.x)).y0((r)=>y(cl(r.lo))).y1((r)=>y(cl(r.hi)))(rows),{fill:color,op:.18});
  s.path(d3.line().x((r)=>x(r.x)).y((r)=>y(cl(r.b)))(rows),{stroke:color,w:3,cap:'round'});
  s.text(x(end.x)+6,y(cl(end.b))+4,el,{b:700,halo:1});
  for(const m of rows.filter((r)=>r.x===mark)){const up=m.b>=0;s.dot(x(m.x),y(cl(m.b)),4.5,color,1);s.text(x(m.x),y(cl(m.b))+(up?-13:22),sg(m.b,d2),{a:'middle',b:700,halo:1})}
  s.hover={rows,x,y,color,lines:(r)=>[(tl?'':'Year ')+xt(r.x),name+' '+sg(r.b,d2)+unit].concat(r.lo!==undefined?['95%: '+sg(r.lo,d2)+' to '+sg(r.hi,d2)]:[])};
  s.aria=name+' by year, '+rows.map((r)=>xt(r.x)+': '+sg(r.b,d2)).join(', ');return s}

/* rows of estimates with intervals, one column of plot per series, values written at the right */
function forestScene(W,rows,cols,{dom,label,group,aria,d=2,td=1,unit='%'}){const nar=W<620,s=scene(W,0),LW=nar?0:Math.min(330,Math.ceil(d3.max(rows,(r)=>wid(r[label])))+(group?26:16)),gap=nar?18:26,VW=42,cw=(W-LW-gap*(cols.length-1))/cols.length,rh=nar?40:23,top=cols.length>1?26:8,ax=[];let y=top,last=null;
  const xs=cols.map((c,i)=>d3.scaleLinear().domain(dom).range([LW+i*(cw+gap)+(nar?15:6),LW+i*(cw+gap)+cw-VW]).clamp(true));s.line(0,0,0,0,'axis');
  xs.forEach((x)=>{ax.push(s.it.length);s.line(0,0,0,0,'axis')});
  if(cols.length>1)cols.forEach((c,i)=>s.text(xs[i].range()[0],12,c.name,{b:700}));
  for(const r of rows){if(group&&r[group]!==last){last=r[group];y+=y>top?10:0;s.text(0,y+15,last,{b:700,halo:nar});y+=23}
    s.text(!nar&&group?10:0,y+15,r[label],{halo:nar});const cy=nar?y+28:y+11;
    cols.forEach((c,i)=>{const b=+r[c.k],lo=+r[c.lo],hi=+r[c.hi],x=xs[i],out=b>dom[1]||b<dom[0],q=typeof c.color==='function'?c.color(r):c.color;s.line(x(lo),cy,x(hi),cy,q,2.5,{op:.5});
      if(out)s.path(b>0?`M${x(b)+4},${cy}l-9,-5v10Z`:`M${x(b)-4},${cy}l9,-5v10Z`,{fill:q});else s.dot(x(b),cy,5,q,1);
      s.text(LW+i*(cw+gap)+cw,cy+4.5,sg(b,d),{a:'end'});
      s.hit(x.range()[0]-6,y,cw+6,rh,(x(lo)+x(hi))/2,cy,[r[label],(c.name?c.name+': ':'')+sg(b,d)+unit,'95%: '+sg(lo,d)+' to '+sg(hi,d)])});y+=rh}
  const tk=xs[0].ticks(Math.max(3,Math.min(6,Math.floor((cw-VW)/46))));xs.forEach((x,i)=>{s.it[ax[i]].d=`M${x(0)},${top}L${x(0)},${y+4}`;tk.forEach((q)=>s.text(x(q),y+20,plain(q,td),{a:'middle'}))});s.H=y+28;s.aria=aria;return s}

function homesScene(W,d){const rh=34,H=d.length*rh+30,s=scene(W,H),L=Math.ceil(d3.max(d,(r)=>wid(r.type)))+14,x=d3.scaleLinear().domain([0,90]).range([L,W-30]);s.line(x(0),4,x(0),H-24,'axis');
  x.ticks(W<520?4:9).forEach((v)=>s.text(x(v),H-6,v,{a:'middle'}));
  d.forEach((r,i)=>{const y=i*rh+18,n=+r.new,o=+r.old,up=n>=o;s.text(0,y+4.5,r.type);s.line(x(o),y,x(n),y,'mut',3,{op:.5});s.dot(x(o),y,6.5,'mut',1);s.dot(x(n),y,6.5,'c0',1);
    s.text(x(n)+(up?11:-11),y+4.5,n.toFixed(0),{a:up?'start':'end',b:700});s.text(x(o)+(up?-11:11),y+4.5,o.toFixed(0),{a:up?'end':'start',c:'ink2'});
    s.hit(0,y-17,W,rh,x((n+o)/2),y,[r.type,`New: ${n.toFixed(1)} (${d3.format(',')(+r.new_n)} women surveyed)`,`Older: ${o.toFixed(1)} (${d3.format(',')(+r.old_n)})`])});
  s.aria='Births per 1,000 women: '+d.map((r)=>`${r.type} new ${(+r.new).toFixed(0)}, older ${(+r.old).toFixed(0)}`).join('; ');return s}

/* each figure: rows in view, and a scene for one panel */
const num=(r,k)=>({x:+r[k],b:+r.b,lo:+r.lo,hi:+r.hi}),birth=()=>S.o==='lbirths',span=(a,lo,hi)=>[Math.min(0,d3.min(a,lo)??0),Math.max(0,d3.max(a,hi)??1)];
const SHC={SF:'c0',MF5:'c1',MM:'c2',TOT:'ink'},STC={'Duplex':'c2','3–4 units':'c2','5–9 units':'c1','10–19 units':'c1','20–49 units':'c3','50+ units':'c3','Mobile home':'mut'};
const VIEW={
  irf:()=>rowsOf('irf')?.filter((r)=>r.outcome===S.o&&r.fe===S.fe),
  shocks:()=>rowsOf('shocks')?.filter((r)=>r.shock===S.shock&&r.subset===S.sub&&['r','lhu',S.o].includes(r.outcome)),
  paths:()=>rowsOf('paths')?.filter((r)=>r.case===S.case&&['s_utot','s_u5',S.o].includes(r.outcome)&&r.gap!==null),
  robust:()=>rowsOf('robust')?.filter((r)=>r.outcome===S.o),
  stock:()=>rowsOf('stock')?.filter((r)=>r.outcome===S.o),
  homes:()=>rowsOf('homes'),
  typegap:()=>rowsOf('typegap'),
  summary:()=>rowsOf('summary')?.filter((r)=>r.outcome===S.o),
  scaled:()=>{const d=rowsOf('scaled')?.filter((r)=>r.fe===S.sfe);return d&&[S.o,'lwom','bpu'].flatMap((o)=>d.filter((r)=>r.outcome===o))},
  reforms:()=>rowsOf('reforms')?.filter((r)=>r.outcome===S.o),
  rirf:()=>rowsOf('rirf')?.filter((r)=>r.outcome===S.o&&r.fe===S.rfe),
  rshocks:()=>rowsOf('rshocks')?.filter((r)=>r.outcome===S.o&&r.shock===S.rsh&&r.subset===S.rsub),
  rluck:()=>rowsOf('rluck'),
  rlong:()=>rowsOf('rlong')?.filter((r)=>r.outcome===S.o),
  rrobust:()=>rowsOf('rrobust')?.filter((r)=>r.outcome===S.o),
  rforward:()=>rowsOf('rforward')?.filter((r)=>r.outcome===S.o),
  routside:()=>rowsOf('routside')?.filter((r)=>r.outcome===S.o),
  comparesize:()=>rowsOf('comparesize')?.filter((r)=>r.outcome===S.o),
  comparetable:()=>rowsOf('comparetable')?.filter((r)=>r.outcome===S.o),
  cmp:()=>{const k=rowsOf('comparescale')?.find((r)=>r.outcome===S.o&&r.type===S.cty&&r.fe===S.cfe&&r.size===S.csz);return k&&rowsOf('compare')?.filter((r)=>r.outcome===S.o&&r.type===S.cty&&r.fe===S.cfe&&r.held===S.chold).map((r)=>{const m=+(r.direction==='b2h'?k.births_to_building:k.building_to_births);return {...r,size:S.csz,b:m*r.b,lo:m*r.lo,hi:m*r.hi}})},
  zoom:()=>rowsOf('compare')?.filter((r)=>r.outcome===S.o&&r.direction==='b2h'&&r.fe==='state'&&r.held===S.zhold).map((r)=>({...r,b:100*r.b,lo:100*r.lo,hi:100*r.hi}))};
const byx=(p,q)=>p.x-q.x,both=(d)=>span(d,(r)=>+r.lo,(r)=>+r.hi),PERM={u1:'House permits',u24:'2–4 unit permits',uS:'Apartment permits',uL:'Apartment permits',u5:'Apartment permits',utot:'All permits'};
const DRAW={
  irf:(ds,W)=>{const a=VIEW.irf().filter((r)=>r.type===ds.type).map((r)=>num(r,'years')).sort((p,q)=>p.x-q.x);return lineScene(W,230,a,{dom:birth()?[-4.5,10]:[-4.4,4.4],fix:1,color:ds.c,name:NAME[S.o]})},
  shock:(ds,W)=>{const o=ds.y==='o'?S.o:ds.y,a=VIEW.shocks().filter((r)=>r.outcome===o).map((r)=>num(r,'years')).sort((p,q)=>p.x-q.x);return a.length?lineScene(W,200,a,{dom:span(a,(r)=>r.lo,(r)=>r.hi),color:ds.y==='o'?SHC[S.shock]:'mut',name:NAME[o],unit:o==='r'?' points':'%',x0:-.5,xl:'Years from shock'}):null},
  gap:(ds,W)=>{const o=ds.y==='o'?S.o:ds.y,v=VIEW.paths().filter((r)=>r.outcome===o),a=v.map((r)=>({x:+r.year,b:+r.gap})).sort((p,q)=>p.x-q.x);return a.length?lineScene(W,200,a,{dom:span(a,(r)=>r.b,(r)=>r.b),color:ds.y==='o'?'c0':'mut',name:NAME[o]+' gap',unit:ds.y==='o'?'%':' points',x0:+v[0].policy_year,xl:'Year',tl:56}):null},
  forest:(ds,W)=>{const d=VIEW.robust();return forestScene(W,d,[{name:'Single-family',k:'sf',lo:'sf_lo',hi:'sf_hi',color:'c0'},{name:'Apartments (5+)',k:'mf',lo:'mf_lo',hi:'mf_hi',color:'c1'}],{dom:birth()?[-.75,2.75]:[-1.25,1.25],label:'spec',group:'group',aria:'Estimates by specification: '+d.map((r)=>`${r.spec} ${sg(+r.sf)} and ${sg(+r.mf)}`).join('; ')})},
  stock:(ds,W)=>{const d=VIEW.stock();return forestScene(W,d,[{name:'',k:'b',lo:'lo',hi:'hi',color:(r)=>STC[r.type]||'c0'}],{dom:birth()?[-1,2.5]:[-2,1.5],label:'type',aria:'Decade change per 1% of stock: '+d.map((r)=>`${r.type} ${sg(+r.b)}`).join('; ')})},
  homes:(ds,W)=>homesScene(W,VIEW.homes()),
  rirf:(ds,W)=>lineScene(W,230,VIEW.rirf().filter((r)=>r.type===ds.type).map((r)=>num(r,'years')).sort(byx),{dom:[-10,10],fix:1,color:ds.c,d:1,name:PERM[ds.type],unit:' homes',xl:'Years from the births'}),
  rshock:(ds,W)=>{const v=VIEW.rshocks(),y=ds.y,a=v.filter((r)=>r.series===y).map((r)=>num(r,'years')).sort(byx);return a.length?lineScene(W,210,a,{dom:both(v.filter((r)=>(r.series==='births')===(y==='births'))),color:y==='births'?'mut':y==='s_u1'?'c0':'c1',d:y==='births'?1:0,name:y==='births'?NAME[S.o]:NAME[y],unit:y==='births'?'%':' homes',x0:-.5,xl:'Years from the change'}):null},
  rluck:(ds,W)=>{const v=VIEW.rluck();return lineScene(W,220,v.filter((r)=>r.type===ds.type).map((r)=>num(r,'years')).sort(byx),{dom:both(v),color:ds.c,d:0,name:PERM[ds.type],unit:' homes',x0:-.5,mark:4,xl:'Years from the births'})},
  rlong:(ds,W)=>{const v=VIEW.rlong();return lineScene(W,220,v.filter((r)=>r.type===ds.type).map((r)=>num(r,'years')).sort(byx),{dom:both(v),color:ds.c,d:1,name:PERM[ds.type],unit:' homes',xl:'Years from the births'})},
  rforest:(ds,W)=>{const d=VIEW.rrobust();return forestScene(W,d,[{name:'Houses',k:'sf',lo:'sf_lo',hi:'sf_hi',color:'c0'},{name:'Apartments (5+)',k:'mf',lo:'mf_lo',hi:'mf_hi',color:'c1'}],{dom:[-90,120],label:'spec',group:'group',d:0,td:0,unit:' homes',aria:'Homes per 10,000 by method: '+d.map((r)=>`${r.spec} ${sg(+r.sf,0)} and ${sg(+r.mf,0)}`).join('; ')})},
  cmp:(ds,W)=>{const v=VIEW.cmp(),b=ds.dir==='b2h',z=S.csz;return lineScene(W,300,v.filter((r)=>r.direction===ds.dir).map((r)=>num(r,'years')).sort(byx),{dom:both(v),color:ds.c,d:z==='one'?(b?3:2):z==='usual'?(b?2:3):1,name:b?PERM[S.cty]:NAME[S.o],mark:4,x0:b?-.5:0,xl:b?'Years from the fertility shock':'Years from the permit shock'})},
  zoom:(ds,W)=>{const v=VIEW.zoom();return lineScene(W,220,v.filter((r)=>r.type===ds.type).map((r)=>num(r,'years')).sort(byx),{dom:both(v),color:'c1',d:1,name:PERM[ds.type],unit:' homes',x0:-.5,xl:'Years from the births'})}};
const SRC={irf:'irf',shock:'shocks',gap:'paths',forest:'robust',stock:'stock',homes:'homes',rirf:'rirf',rshock:'rshocks',rluck:'rluck',rlong:'rlong',rforest:'rrobust',cmp:'compare',zoom:'compare'};
for(const n of Object.keys(DRAW))dash.draw(n,(el)=>{if(el.closest('.hp-view[hidden]'))return;const g=dash.data(SRC[n]);if(g.status!=='loading')el.classList.remove('dash-skeleton');if(g.status!=='ok'){el.replaceChildren(g.status==='error'?'These figures could not be loaded.':'');return}
  if(n==='cmp'&&!VIEW.cmp())return;const s=DRAW[n](el.dataset,el.clientWidth);if(s)toSVG(el,s,s.aria);else el.replaceChildren('No estimate for this combination.')});

/* numbers in the text, lists, and tables */
dash.draw('fact',(el)=>{const r=rowsOf(el.dataset.source)?.find((x)=>x.key===el.dataset.where.slice(4));if(!r){el.textContent='—';return}
  const v=+r.value,f=el.dataset.f;el.textContent=f==='a'?Math.abs(v).toFixed(2):f==='a4'?Math.abs(v).toFixed(4):f==='an'?Math.abs(v).toFixed(0):f==='n'?plain(v,0).replace(/^−0$/,'0'):f==='1'?v.toFixed(1):f==='a1'?Math.abs(v).toFixed(1):f==='s1'?sg(v,1):sg(v)});
dash.draw('dot',(el)=>{el.style.background=CSSV[el.dataset.c]});
dash.draw('evn',(el)=>{const r=VIEW.shocks()?.[0];el.textContent=r?String(r.events):'—'});
dash.draw('casename',(el)=>{const r=rowsOf('reforms')?.find((x)=>x.case===S.case);el.textContent=r?`${r.case}, ${r.year}`:'—'});
dash.draw('caselist',(el)=>{const d=rowsOf('reforms');if(!d)return;el.replaceChildren(...d.filter((r)=>r.outcome==='lgfr').map((r)=>new Option(r.case+', '+r.year,r.case)));el.value=S.case;el.onchange=()=>{pickCase=el.value;dash.draw('gap');dash.draw('casename')}});
dash.draw('rn',(el)=>{const r=VIEW.rshocks()?.[0];el.textContent=r?d3.format(',')(+r.events):'—'});
function rowsTo(el,rows,F,cls){el.replaceChildren(...(rows||[]).map((r,i)=>{const tr=document.createElement('tr');tr.dataset.key=encodeURIComponent(r.id);tr.append(...Object.keys(F).map((k)=>{const td=document.createElement('td');td.textContent=F[k](r[k],r,i);cls(td,k,r,i,tr);return td}));return tr}))}
const same=(v)=>v,neg=(v)=>String(v).replace(/-/g,'−');
dash.draw('summary',(el)=>rowsTo(el,VIEW.summary(),{test:same,sf:same,mf:same,says:same},(td,k)=>{if(k==='sf'||k==='mf')td.className='r'}));
dash.draw('typegap',(el)=>rowsTo(el,VIEW.typegap(),{held:same,house_apt:neg,house_new_old:neg,apt_new_old:neg},(td,k)=>{if(k!=='held')td.className='r'}));
dash.draw('rforward',(el)=>rowsTo(el,VIEW.rforward(),{held:same,sf4:neg,sf7:neg,sf10:neg,mf4:neg,mf7:neg,mf10:neg},(td,k)=>{if(k!=='held')td.className='r'}));
dash.draw('routside',(el)=>rowsTo(el,VIEW.routside(),{source:same,places:same,strength:same,sf:neg,mf:neg},(td,k)=>{if(k==='sf'||k==='mf')td.className='r'}));
dash.draw('comparesize',(el)=>{const d=VIEW.comparesize(),first=(i)=>!i||d[i-1].type!==d[i].type;rowsTo(el,d,{type:(v,r,i)=>first(i)?v:'',size:same,units:same,b2h:neg,h2b:neg},(td,k,r,i,tr)=>{if(k==='b2h'||k==='h2b')td.className='r';if(k==='type')td.style.fontWeight=700;if(i&&first(i))tr.className='g'})});
dash.draw('comparetable',(el)=>rowsTo(el,VIEW.comparetable(),{type:same,b2h:neg,b2h_flex:neg,h2b:neg},(td,k)=>{if(k!=='type')td.className='r'}));
dash.draw('scaled',(el)=>{const d=VIEW.scaled(),first=(i)=>!i||d[i-1].outcome!==d[i].outcome;rowsTo(el,d,{outcome:(v,r,i)=>first(i)?NAME[v]+(v==='bpu'?'':', %'):'',type:same,y3:neg,y4:neg,y5:neg,y7:neg,y10:neg},(td,k,r,i,tr)=>{if(k[0]==='y')td.className='r';if(k==='outcome')td.style.fontWeight=700;if(i&&first(i))tr.className='g'})});
dash.draw('reforms',(el)=>rowsTo(el,VIEW.reforms(),{case:same,year:String,margin:same,permits:(v)=>sg(+v),permits_p:(v)=>(+v).toFixed(2),est:(v)=>sg(+v,1),est_p:(v)=>(+v).toFixed(2),band:(v)=>(+v).toFixed(1)},(td,k,r)=>{if(k!=='case')td.className=k==='margin'?'nw':'r';if((k==='permits'&&+r.permits_p<.1)||(k==='est'&&+r.est_p<.1))td.style.fontWeight=700}));

/* wording that depends on what is picked: every version is in the page, and this shows the right one */
function sync(){document.querySelectorAll('.hp [data-when]').forEach((e)=>{const [k,v]=e.dataset.when.split(':');const s=S[k];e.hidden=!(v===s||v.split(' ').includes(s))});
  document.querySelectorAll('.hp-seg button').forEach((b)=>b.setAttribute('aria-pressed',String(b.dataset.o===S.o)))}
const redraw=(names)=>{sync();names.forEach((n)=>dash.draw(n))};
document.querySelectorAll('.hp-seg button').forEach((b)=>b.addEventListener('click',()=>{pickO=b.dataset.o;redraw(['irf','shock','gap','forest','stock','summary','scaled','reforms','rirf','rshock','rlong','rforest','rn','rforward','routside','cmp','zoom','comparesize','comparetable'])}));
const on=(id,names,fn)=>document.querySelectorAll('#'+id).forEach((e)=>e.addEventListener('change',()=>{fn?.(e);redraw(names)}));
on('r-fe',['rirf']);on('r-sh',['rshock','rn']);on('r-sub',['rshock','rn']);on('z-hold',['zoom']);for(const c of ['c-type','c-size','c-fe','c-hold'])on(c,['cmp']);
on('irf-fe',['irf']);on('sc-fe',['scaled']);on('ev-g',['shock','evn']);
on('ev-s',['shock','evn'],(e)=>document.querySelectorAll('#ev-g').forEach((g)=>{const t=e.value==='TOT';for(const o of g.options)if(o.value.endsWith('-like'))o.disabled=t;if(t&&g.value.endsWith('-like'))g.value='all'}));
sync();

/* the three pages: one is shown at a time, and charts are drawn when their page opens */
const PAGES={build:'homebuilding-to-fertility',births:'fertility-to-homebuilding',compare:'compare'};
function openPage(v,go){document.querySelectorAll('.hp-view').forEach((e)=>{e.hidden=e.dataset.view!==v});document.querySelectorAll('.hp-nav button').forEach((b)=>b.setAttribute('aria-pressed',String(b.dataset.view===v)));Object.keys(DRAW).forEach((n)=>dash.draw(n));
  if(go){try{history.replaceState(null,'','#'+PAGES[v])}catch(e){/* address not available in this view */}document.querySelector('.hp-nav').scrollIntoView({block:'start'})}}
const fromHash=()=>{let h='';try{h=location.hash.slice(1)}catch(e){/* same */}return Object.keys(PAGES).find((k)=>PAGES[k]===h)};
document.querySelectorAll('.hp-nav button').forEach((b)=>b.addEventListener('click',()=>openPage(b.dataset.view,true)));
document.querySelectorAll('.hp [data-go]').forEach((a)=>a.addEventListener('click',(e)=>{e.preventDefault();openPage(a.dataset.go,true)}));
addEventListener('hashchange',()=>{const v=fromHash();if(v)openPage(v,true)});
{const v=fromHash();if(v&&v!=='build')openPage(v,false)}

/* downloads */
const shown=(n)=>n.nodeType===3?n.data:n.nodeType!==1||n.hidden||n.classList.contains('hp-pg')?'':[...n.childNodes].map(shown).join('');
const words=(root,q)=>[...root.querySelectorAll(q)].map((n)=>shown(n).replace(/\s+/g,' ').trim()).filter(Boolean);
const slug=(t)=>t.toLowerCase().normalize('NFD').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,60);
function fileName(f){const o={lgfr:'gfr',lcbr:'cbr',lbirths:'births',lsfr:'age-standardized'}[S.o];return ['permits-fertility',{irf:'before-after',shocks:'shocks',paths:'reform',robust:'robustness',stock:'decade-stock',homes:'homes',typegap:'type-gap',summary:'five-tests',scaled:'per-1pct',reforms:'reforms',rirf:'permits-after-births',rshocks:'birth-shocks',rluck:'chance-births',rlong:'long-lags',rrobust:'reverse-robustness',rforward:'past-births-held',routside:'outside-births',cmp:'side-by-side',zoom:'zoom',comparesize:'three-sizes',comparetable:'totals'}[f],...(f==='homes'||f==='typegap'||f==='rluck'?[]:[o]),...({irf:[S.fe],shocks:[S.shock.toLowerCase(),slug(S.sub)],paths:[slug(S.case)],scaled:[S.sfe],rirf:[S.rfe],rshocks:[S.rsh,slug(S.rsub)],cmp:[S.cty,S.csz,S.cfe,S.chold],zoom:[S.zhold]}[f]||[])].join('_')}
const LABEL={outcome:NAME,type:{u1:'Single-family',u24:'2–4 units',uS:'5+ units, in county-years where new 5+ buildings average under 15 units',uL:'5+ units, in county-years where new 5+ buildings average 15 or more units',u5:'5+ units',utot:'All homes'},series:{births:'Fertility measure, %',s_u1:'Houses permitted per 10,000 homes',s_u5:'5+ units permitted per 10,000 homes'},direction:{b2h:'Fertility shock to permits',h2b:'Permit shock to fertility'},held:{own:'Own past',both:'Past births and past permits'},size:{one:'1% of births; 1% of the housing stock',usual:'1% above usual for both',typical:'Typical one-year surprise'},shock:{SF:'Single-family surge',MF5:'Apartment (5+) surge',MM:'2–4 unit surge',TOT:'Collapse in all permits',up:'Sudden rise',down:'Sudden drop'},fe:{state:'State x year',cz:'Commuting zone x year',flex:'State x year, past permits weighted by year',trend:'State x year plus county trends'}};
const HEAD={b2h_b:'fertility_to_permits',b2h_se:'fertility_to_permits_se',b2h_flex_b:'fertility_to_permits_past_weighted_by_year',b2h_flex_se:'fertility_to_permits_past_weighted_by_year_se',h2b_b:'permits_to_fertility',h2b_se:'permits_to_fertility_se'};
function csvFile(card){const f=card.dataset.fig,d=VIEW[f]();if(!d?.length)return null;const q=(v)=>v===null||v===undefined?'':/[",\r\n]/.test(String(v))?'"'+String(v).replace(/"/g,'""')+'"':String(v);
  const cols=Object.keys(d[0]).filter((c)=>c!=='id'&&!(f==='scaled'&&/^y\d/.test(c))&&!(f==='typegap'&&['house_apt','house_new_old','apt_new_old'].includes(c))&&!(d[0][c+'_b']!==undefined));return {filename:fileName(f)+'.csv',data:'\ufeff'+[cols.map((c)=>HEAD[c]||c),...d.map((r)=>cols.map((c)=>LABEL[c]?.[r[c]]??(typeof r[c]==='number'?+r[c].toPrecision(7):r[c])))].map((r)=>r.map(q).join(',')).join('\r\n')+'\r\n'}}
function tableScene(W,tb){const s=scene(W,0),cell=(c)=>({t:shown(c).trim(),r:c.classList.contains('r'),b:c.tagName==='TH'||+c.style.fontWeight===700?700:400}),head=[...tb.tHead.rows[0].cells].map(cell),body=[...tb.tBodies[0].rows].map((r)=>[...r.cells].map(cell)),n=head.length,fz=13,g=16;
  const nat=head.map((h,i)=>Math.max(...body.map((r)=>wid(r[i].t,fz,r[i].b)),h.r?Math.max(...h.t.split(' ').map((q)=>wid(q,fz,700)),Math.min(96,wid(h.t,fz,700))):wid(h.t,fz,700))),room=W-g*(n-1),tx=head.map((h,i)=>i).filter((i)=>!head[i].r),fix=d3.sum(nat.filter((v,i)=>head[i].r)),ts=d3.sum(tx,(i)=>nat[i]);
  let w=nat.slice();if(fix+ts>room){let left=room-fix,big=tx.slice();for(let k=0;k<4;k++){const share=left/big.length,small=big.filter((i)=>nat[i]<=share);if(!small.length)break;small.forEach((i)=>{left-=nat[i]});big=big.filter((i)=>!small.includes(i))}const bs=d3.sum(big,(i)=>nat[i]);big.forEach((i)=>{w[i]=left*nat[i]/bs})}else{const ex=(room-fix-ts)/n;w=w.map((v)=>v+ex)}
  const x=[];w.reduce((a,v,i)=>(x[i]=a,a+v+g),0);let y=0;const put=(cells,rule,low)=>{const L=cells.map((c,i)=>wrap(c.t,w[i]+.5,fz,c.b)),h=Math.max(1,...L.map((l)=>l.length));L.forEach((l,i)=>l.forEach((t,k)=>s.text(cells[i].r?x[i]+w[i]:x[i],y+17+(k+(low?h-l.length:0))*16.5,t,{a:cells[i].r?'end':'start',s:fz,b:cells[i].b})));y+=h*16.5+11;s.line(0,y,W,y,rule)};
  put(head,'axis',1);body.forEach((r)=>put(r,'rule'));s.H=y+4;return s}
const image=(src)=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=src});
async function pngFile(card){const f=card.dataset.fig;if(!VIEW[f]()?.length)return null;if(window.HP_IFS?.ready)await window.HP_IFS.ready;
  const W=1200,P=56,IW=W-2*P,R=2,T=36,U=21,F=16,k=+card.dataset.k||1.3;
  const tl=words(card,'.hp-ft').flatMap((t)=>wrap(t,IW,T,700)),sl=words(card,'.hp-fs').flatMap((t)=>wrap(t,IW,U,400)),lw=window.HP_IFS?150:0,lh=lw*210/480;
  const fl=[...words(card,'.hp-src'),...words(card,'.hp-nt').map((t)=>'Note: '+t)].flatMap((t)=>wrap(t,IW-lw-40,F,400));
  const jobs=[];let y=P+tl.length*44+6+sl.length*29+22;const top=y,key=[...card.querySelectorAll('.hp-key>span')].map((q)=>({c:q.dataset.c,t:shown(q).trim()}));if(key.length)y+=38;
  const tb=card.querySelector('table');
  if(tb){const s=tableScene(IW/k,tb);jobs.push([s,P,y,k]);y+=s.H*k}
  else{const els=[...card.querySelectorAll('.hp-c[data-draw]')],nc=+card.dataset.cols||1,G=nc>1?34:0,cw=(IW-G*(nc-1))/nc,pt=els.map((e)=>{const h=e.parentElement.querySelector(':scope>.hp-pt');return h?wrap(shown(h).trim(),cw,20,700):[]});
    for(let i=0;i<els.length;i+=nc){const row=els.slice(i,i+nc),th=Math.max(...pt.slice(i,i+nc).map((q)=>q.length))*26;let mh=0;row.forEach((e,j)=>{const s=DRAW[e.dataset.draw](e.dataset,cw/k);if(!s)return;jobs.push([s,P+j*(cw+G),y+th+(th?8:0),k,pt[i+j],y]);mh=Math.max(mh,s.H*k)});y+=th+(th?8:0)+mh+(i+nc<els.length?26:0)}}
  y+=30;const fh=Math.max(fl.length*22,lh),H=Math.ceil(y+fh+P-12),cv=document.createElement('canvas');cv.width=W*R;cv.height=H*R;const g=cv.getContext('2d');g.scale(R,R);g.fillStyle=IFS.panel;g.fillRect(0,0,W,H);
  const say=(l,x,yy,s,b,c,lh)=>{g.font=`${b} ${s}px ${FAM}`;g.fillStyle=c;g.textAlign='left';g.textBaseline='alphabetic';l.forEach((t,i)=>g.fillText(t,x,yy+i*lh))};
  say(tl,P,P+30,T,700,IFS.ink,44);say(sl,P,P+tl.length*44+26,U,400,IFS.ink,29);
  let kx=P;key.forEach((q)=>{g.beginPath();g.arc(kx+9,top+10,9,0,7);g.fillStyle=IFS[q.c];g.fill();say([q.t],kx+27,top+17,19,400,IFS.ink,0);kx+=27+g.measureText(q.t).width+34});
  for(const [s,x,yy,kk,pt,py] of jobs){if(pt?.length)say(pt,x,py+20,20,700,IFS.ink,26);toCanvas(g,s,x,yy,kk)}
  say(fl,P,y+fh-(fl.length-1)*22-5,F,400,IFS.src,22);
  if(lw){const im=await image(window.HP_IFS.logo),c=document.createElement('canvas');c.width=lw*R;c.height=Math.round(lh*R);const q=c.getContext('2d');q.drawImage(im,0,0,c.width,c.height);q.globalCompositeOperation='source-in';q.fillStyle=IFS.logo;q.fillRect(0,0,c.width,c.height);g.drawImage(c,W-P-lw,y+fh-lh,lw,lh)}
  const b=await new Promise((ok,no)=>cv.toBlob((v)=>v?ok(v):no(new Error('png')),'image/png'));return {filename:fileName(f)+'.png',data:b}}
let saver=null;
document.querySelectorAll('.hp-dlb').forEach((b)=>b.addEventListener('click',async()=>{const card=b.closest('.hp-card');if(!card||!saver)return;const all=[...document.querySelectorAll('.hp-dlb')],msg=(v)=>card.querySelectorAll('.hp-dlm').forEach((m)=>{m.hidden=!v});all.forEach((q)=>{q.disabled=true});msg(false);
  try{const f=await (b.dataset.dl==='csv'?csvFile(card):pngFile(card));if(!f)msg(true);else await saver.save(f)}catch(e){if(e?.code!=='declined')msg(true)}finally{all.forEach((q)=>{q.disabled=false})}}));
try{window.claude?.use?.('downloads').then((n)=>{saver=n||null;document.querySelectorAll('.hp-dl').forEach((r)=>{r.hidden=!n})},()=>{})}catch(e){/* no downloads in this view */}
if(window.HP_IFS){document.querySelectorAll('.hp').forEach((r)=>{r.style.setProperty('--hp-logo-img','url("'+window.HP_IFS.logo+'")');r.classList.add('hp-has-logo')});window.HP_IFS.ready?.then(()=>Object.keys(DRAW).forEach((n)=>dash.draw(n)))}
