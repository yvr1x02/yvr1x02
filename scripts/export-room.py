"""Copies the room from the portfolio (src/room) into assets/studio.svg, its colours worked out.
Run the portfolio locally (npm run dev), then: python3 scripts/export-room.py [http://localhost:3000]"""
import re,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
JS=r'''()=>{
const src=document.querySelector('.room-stage svg');const out=src.cloneNode(true);
const cv=document.createElement('canvas');cv.width=cv.height=1;const cx=cv.getContext('2d',{willReadFrequently:true});
const rgb=c=>{if(!c||c==='none')return c;if(c.startsWith('url'))return c.replace(/"/g,'');cx.clearRect(0,0,1,1);cx.fillStyle=c;cx.fillRect(0,0,1,1);const d=cx.getImageData(0,0,1,1).data;return d[3]===0?'none':`rgb(${d[0]},${d[1]},${d[2]})`};
const A=[src,...src.querySelectorAll('*')],B=[out,...out.querySelectorAll('*')];
A.forEach((a,i)=>{const b=B[i],s=getComputedStyle(a),t=a.tagName;
 if(t==='stop'){b.setAttribute('stop-color',rgb(s.stopColor));b.setAttribute('stop-opacity',s.stopOpacity)}
 else if(/^(path|rect|circle|ellipse|text|line|polygon)$/.test(t)&&!a.closest('clipPath')){
  b.setAttribute('fill',rgb(s.fill));if(s.stroke!=='none'){b.setAttribute('stroke',rgb(s.stroke));b.setAttribute('stroke-width',parseFloat(s.strokeWidth))}
  if(t==='text'){b.setAttribute('font-size',s.fontSize);b.setAttribute('font-family','ui-monospace, SFMono-Regular, Menlo, Consolas, monospace')}}
 if(+s.opacity<1)b.setAttribute('opacity',s.opacity);
 if(s.display==='none'||s.visibility==='hidden')b.setAttribute('data-gone','');
 if(s.filter!=='none'&&s.filter.startsWith('url'))b.setAttribute('filter',s.filter.replace(/"/g,''));
 if(s.clipPath!=='none'&&s.clipPath.startsWith('url'))b.setAttribute('clip-path',s.clipPath.replace(/"/g,''));
 if(s.transform!=='none'&&!a.hasAttribute('transform')&&!a.closest('.room-vinyl'))b.setAttribute('transform',s.transform);
 b.removeAttribute('style')});
out.querySelectorAll('[data-gone],.room-link-hit,.room-link-lit,.room-link-ring').forEach(e=>e.remove());
return out.outerHTML}'''
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome');c=b.new_context(viewport={'width':1440,'height':860},reduced_motion='reduce');pg=c.new_page()
    pg.goto((sys.argv[1] if len(sys.argv)>1 else 'http://localhost:3000')+'/explore',wait_until='domcontentloaded');pg.wait_for_selector('.room-stage');pg.wait_for_timeout(2500)
    room=pg.evaluate(JS);b.close()

# Tidy it into the studio's markup and swap it into assets/studio.svg.
body=re.sub(r'^<svg[^>]*>|</svg>$','',room)
body=re.sub(r' (?:aria-[a-z]+|role|tabindex|data-[a-z-]+|href(?=="/))="[^"]*"','',body)
body=re.sub(r'<a [^>]*>|</a>','',body)
body=body.replace('class="room-rain"','class="rain"').replace('class="room-vinyl"','class="vinyl"')
body=re.sub(r' class="(?:room|pointer)[^"]*"','',body)
for _ in range(4): body=re.sub(r'<g[^>]*></g>','',body)
body=body.replace('width="6" height="11"','width="6" height="11" class="blink"')
for y in (34,43,52): body=re.sub(rf'(<rect x="\d+" y="{y}" )',rf'\1class="bar b{y}" ',body)
body=re.sub(r'(\d+\.\d{2})\d+',r'\1',body)
path=Path(__file__).parent.parent/'assets/studio.svg'
s=path.read_text()
start=s.index('<g><defs><radialGradient'); end=s.index('<g font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-weight="600">')
path.write_text(s[:start]+'<g>'+body+'</g>\n'+s[end:])
print('assets/studio.svg:',len(body))
