"""Match the heights of the 9.4 um and 2.4 um volumes of PHerc. 0846A by cross-section area (inputs: reduced volumes, see docs/06)."""
import numpy as np
from pathlib import Path
O=Path.home()/"vesuvius-project/hx0846a_look/reg"
c=np.load(O/"coarse_L4.npz")["a"][:877]; f=np.load(O/"fine_L5x2.npz")["a"][:237]
vc,vf=9.362*16/1000,2.403*64/1000 # mm
ac=(c>0).sum((1,2))*vc**2; af=(f>0).sum((1,2))*vf**2
print('coarse area mm2',ac[::60].round(0)); print('fine',af[::20].round(0))
zc=np.arange(len(ac))*vc; zf=np.arange(len(af))*vf; ok=af>af.max()*.3; print('fine valid z mm',zf[ok][[0,-1]])
for flip in (0,1):
    R=[]
    for z0 in np.arange(-5,zc[-1]-25,vc):
        p=z0+(zf[-1]-zf if flip else zf); u=ok&(p>=0)&(p<=zc[-1])
        if u.sum()<150: continue
        q=np.interp(p[u],zc,ac); R.append((np.sqrt(np.mean((q-af[u])**2)),np.corrcoef(q,af[u])[0,1],z0))
    R.sort(); print('flip',flip,[(round(a,1),round(b,3),round(z,1)) for a,b,z in R[:4]])
