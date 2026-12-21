"""Rigid transform coarse(mm, zyx)->fine(mm): fine = R(coarse - c0) + t. Maximise NCC of the reduced volumes."""
import numpy as np,json,time
from pathlib import Path
from scipy import ndimage as ndi,optimize as opt
from scipy.spatial.transform import Rotation as Ro
O=Path.home()/"vesuvius-project/hx0846a_look/reg"
c=np.load(O/"coarse_L4.npz")["a"].astype(np.float32); f=np.load(O/"fine_L5x2.npz")["a"].astype(np.float32)
vc,vf=.009362*16,.002403*64
# block averages: voxel i centre at (i+.5)*v
rng=np.random.default_rng(0)
def pts(n,lo,hi):
    m=np.argwhere(c[int(lo/vc):int(hi/vc)]>0); p=m[rng.choice(len(m),n,replace=False)].astype(float); p[:,0]+=int(lo/vc); return (p+.5)*vc
def prep(s): return ndi.gaussian_filter(c,s),ndi.gaussian_filter(f,s)
def score(x,P,cs,fv,c0):
    q=Ro.from_euler('zyx',x[:3],degrees=True).apply((P-c0)[:,::-1])[:,::-1]+x[3:6]
    v=ndi.map_coordinates(fv,(q/vf-.5).T,order=1,cval=0); return np.corrcoef(cs,v)[0,1]
P=pts(40000,19,52); c0=P.mean(0); t0=np.argwhere(f[8:225]>0).mean(0); t0=(t0+[8,0,0]+.5)*vf; print('c0',c0,'t0',t0,flush=True)
t=time.time(); C,F=prep(4); cs=ndi.map_coordinates(C,(P/vc-.5).T,order=1); best=[]
for a in range(0,360,10):
    for dz in (-.5,.5): best.append((score([a,0,0,c0[0]-17.6+dz,t0[1],t0[2]],P[:15000],cs[:15000],F,c0),a,dz))
best.sort(reverse=True); print('coarse angle scan',[(round(b[0],3),b[1],b[2]) for b in best[:5]],round(time.time()-t),flush=True)
sols=[]
for b in best[:3]:
    x=np.array([b[1],0,0,c0[0]-17.6+b[2],t0[1],t0[2]],float)
    r=opt.minimize(lambda x:-score(x,P[:15000],cs[:15000],F,c0),x,method='Powell',options=dict(maxiter=6,xtol=.02,ftol=1e-5)); sols.append((-r.fun,r.x))
sols.sort(key=lambda s:-s[0]); x=sols[0][1]; print('stage1',[(round(s,3),X.round(2)) for s,X in sols],round(time.time()-t),flush=True)
for s in (1.5,0.5):
    C,F=prep(s); cs=ndi.map_coordinates(C,(P/vc-.5).T,order=1)
    r=opt.minimize(lambda x:-score(x,P,cs,F,c0),x,method='Powell',options=dict(maxiter=6,xtol=.003,ftol=1e-6)); x=r.x; print('sigma',s,'NCC',round(-r.fun,4),x.round(3),round(time.time()-t),flush=True)
# independent check: refit translation on disjoint height slabs
for lo,hi in ((20,30),(30,42),(43,53)):
    Q=pts(20000,lo,hi); q=ndi.map_coordinates(C,(Q/vc-.5).T,order=1)
    r=opt.minimize(lambda d:-score(np.r_[x[:3],x[3:6]+d],Q,q,F,c0),[0,0,0],method='Powell',options=dict(xtol=.003)); print(f'slab {lo}-{hi} mm: NCC {score(x,Q,q,F,c0):.3f} -> {-r.fun:.3f}, residual shift um',(r.x*1000).round(0),flush=True)
json.dump(dict(x=list(x),c0=list(c0)),open(O/"rigid.json","w"))
