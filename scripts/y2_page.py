"""Builds the results page from page/ (body, style, code): publish/index.html for the claude.ai artifact and site/index.html, a self-contained copy for GitHub Pages."""
import json,os,re; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
rd=lambda p: open(p,encoding='utf8').read()
OY=['lgfr','lcbr','lbirths','lsfr']; h=rd('page/body.html').replace('%%BIRTHS%%',rd('page/body_births.html').strip()).replace('%%COMPARE%%',rd('page/body_compare.html').strip())
def alt(m):
    v=m[1].split('|'); assert len(v)==4,m[0]; return ''.join(f'<span data-when="o:{o}"{"" if i==0 else " hidden"}>{t}</span>' for i,(o,t) in enumerate(zip(OY,v)))
h=re.sub(r'\{\{([^{}]*)\}\}',alt,h)
ICO='<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.5v7.5M4.75 6.75 8 10l3.25-3.25M3 13.25h10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"></path></svg>'
def foot(m):
    s,n=m[1].split('|',1); return f'<div class="hp-foot"><div><p class="hp-src">Source: IFS analysis of {s}.</p><p class="hp-nt">{n}</p></div><div class="hp-logo" role="img" aria-label="Institute for Family Studies"></div></div>\n<div class="hp-dl" hidden><button type="button" class="hp-dlb" data-dl="png">{ICO}Download this figure</button><button type="button" class="hp-dlb" data-dl="csv">{ICO}Download this data</button><span class="hp-dlm" role="status" hidden>That download didn’t go through. Try again.</span></div>'
h=re.sub(r'\[\[foot:(.*?)\]\](?=\n)',foot,h)
K={r['key']:n for n in ('facts','rfacts') for r in json.load(open(f'publish/{n}.json',encoding='utf8'))['rows']}
def fact(m):
    assert m[2] in K,m[2]; return f'<span data-draw="fact"{"" if m[1]=="s" else f" data-f={chr(34)}{m[1]}{chr(34)}"} data-source="{K[m[2]]}" data-field="value" data-where="key={m[2]}">—</span>'
h=re.sub(r'\[\[(\w+):(\w+)\]\]',fact,h); assert '[[' not in h and '{{' not in h
css,js=rd('page/style.css'),rd('page/app.js')
open('publish/index.html','w',encoding='utf8',newline='\n').write(f'<meta name="dash-one-writer">\n<meta name="dash-form" content="freeform">\n<script src="hp-ifs.js"></script>\n<style>\n{css}</style>\n{h}<script>\n{js}</script>\n')
# standalone copy: the same page with a small stand-in for the artifact runtime
D={n:json.load(open(f'publish/{n}.json',encoding='utf8'))['rows'] for n in ('irf','scaled','robust','shocks','reforms','paths','homes','typegap','stock','summary','facts','rirf','rlong','rshocks','rluck','routside','rforward','rrobust','compare','comparescale','comparesize','comparetable','rfacts')}
esc=lambda s: s.replace('</script','<\\/script')
os.makedirs('site',exist_ok=True)
T=rd('page/shell.html').replace('%%CSS%%',css).replace('%%BODY%%',h)
for k,v in (('%%D3%%',rd('page/d3.v7.min.js')),('%%IFS%%',rd('publish/hp-ifs.js')),('%%DATA%%',json.dumps(D,ensure_ascii=False,separators=(',',':'))),('%%APP%%',js)): T=T.replace(k,esc(v))
open('site/index.html','w',encoding='utf8',newline='\n').write(T); print('publish/index.html',os.path.getsize('publish/index.html')//1024,'KB; site/index.html',os.path.getsize('site/index.html')//1024,'KB')
