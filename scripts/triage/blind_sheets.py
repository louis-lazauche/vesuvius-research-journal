"""Blind contact sheets: Argus forward maps of the rejected pieces, with 10 text tiles of the PHerc. 0139 control hidden among them.
Write your calls down BEFORE opening KEY_do_not_open.json. Output is confidential (eligible scroll): keep it local.
usage: blind_sheets.py OUTDIR argus_reversal_extended.csv     Needs `uv run --with zstandard`.
"""
import csv, json, os, sys, struct, secrets, numpy as np, tifffile, zstandard
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
P = Path.home()/"vesuvius-project"; D = P/"hx0846a_triage"; OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True)
H = P/"external/HerculeX/data/outputs/stacks/level/PHerc0846A/20250728152254/mesh-bridged-8-smoothed-1.5"
F8={'band-0024-0030':[102,253,178,43,220,230,201],'band-0030-0036':[115,228,169,164,78,67,24,111],'band-0018-0024':[188,5,235,67]}
L=[(k,q) for k,v in F8.items() for q in v]
L+=[(r['band'],int(r['piece'])) for r in csv.DictReader(open(sys.argv[2])) if r['verdict']!='KEEP']
assert len(L)==len(set(L))==137, len(L)
def mask(U,p):
    raw=(H/U/f"piece-{p:04d}.zst").read_bytes(); s=struct.unpack_from('III',raw)
    return (np.frombuffer(zstandard.ZstdDecompressor().decompress(raw[12:],max_output_size=int(np.prod(s))),np.uint8).reshape(s)>0).all(0)
seed=secrets.randbits(32); rng=np.random.default_rng(seed)
C=np.squeeze(tifffile.imread(P/"control/pherc0139-w035/argus/w035_argus3_L5.tif"))
items=[]
for U,p in L:
    f=np.squeeze(tifffile.imread(D/U/f"{p:04d}_argus3_L2.tif")); m=mask(U,p); h,w=min(f.shape[0],m.shape[0]),min(f.shape[1],m.shape[1])
    items.append(((U,p),f[:h,:w],m[:h,:w]))
big=[it for it in items if it[2].sum()>1.2e6]
ctl=[]
while len(ctl)<10:
    _,_,m=big[rng.integers(len(big))]; h,w=m.shape
    i,j=rng.integers(0,C.shape[0]-h),rng.integers(0,C.shape[1]-w); c=C[i:i+h,j:j+w]
    if (c>0).mean()<.8: continue
    ctl.append((("CONTROL",[int(i),int(j)]),c,m))
items+=ctl; o=rng.permutation(len(items)); key=[]
T=500; N=9
for s in range(0,len(o),N):
    S=Image.new("RGB",(3*T,3*(T-40)),(60,60,90)); d=ImageDraw.Draw(S)
    for c,k in enumerate(o[s:s+N]):
        n,f,m=items[k]; key.append(dict(id=s+c+1,name=n)); a=np.where(m,f,40).astype(np.uint8)
        im=Image.fromarray(a).convert("RGB"); sc=min((T-10)/im.width,(T-70)/im.height,.25); im=im.resize((int(im.width*sc),int(im.height*sc)),Image.LANCZOS)
        x,y=c%3*T+4,c//3*(T-40); S.paste(im,(x,y+22)); d.text((x+3,y+3),f"#{s+c+1}",fill=(255,255,0),font_size=16)
    S.save(OUT/f"sheet_{s//N+1:02d}.png")
(OUT/"KEY_do_not_open.json").write_text(json.dumps(key)); print(len(items),"items",len(list(OUT.glob('sheet_*.png'))),"sheets")
