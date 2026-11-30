# Azura WordPress staging QA v1.0 (30.11.2026): pixel diff static vs WordPress
import sys,json,os
from PIL import Image, ImageChops
import numpy as np
out=sys.argv[1]; slugs=sys.argv[2:]
for s in slugs:
  for w in [int(x) for x in os.environ.get('WIDTHS','1440,375').split(',')]:
    a=Image.open(f'{out}/{s}-v-{w}.png').convert('RGB'); b=Image.open(f'{out}/{s}-w-{w}.png').convert('RGB')
    ma=json.load(open(f'{out}/{s}-v-{w}.json')); mb=json.load(open(f'{out}/{s}-w-{w}.json'))
    h=min(a.height,b.height); A=np.asarray(a.crop((0,0,w,h)),dtype=np.int16); B=np.asarray(b.crop((0,0,w,h)),dtype=np.int16)
    d=np.abs(A-B).max(axis=2); bad=d>24
    pct=bad.mean()*100
    rows=np.where(bad.any(axis=1))[0]
    bands=[]
    if len(rows):
      st=rows[0]; pr=rows[0]
      for r in rows[1:]:
        if r-pr>20: bands.append((st,pr)); st=r
        pr=r
      bands.append((st,pr))
    print(f"{s:18} {w:5} diff {pct:.3f}%  H v/w {a.height}/{b.height}  sw v/w {ma['sw']}/{mb['sw']} cw {mb['cw']}  fonts {ma['fonts']}/{mb['fonts']}  errs v{len(ma['errs'])} w{len(mb['errs'])} {mb['errs'][:2]}")
    print('    bands',[(int(x),int(y),int(bad[x:y+1].sum())) for x,y in bands][:12])
    if pct>0:
      m=Image.fromarray((bad*255).astype('uint8')); m.save(f'{out}/{s}-mask-{w}.png')
