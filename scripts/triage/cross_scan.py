"""usage: cross_scan.py argus_reversal_extended.csv   (needs rigid.json from scan_registration.py)
Render HerculeX pieces of the 9.4 um volume from the 2.4 um scan (level 2, 9.6 um) on the same pixel grid.
Alignment: global rigid transform, then a per-piece rigid refinement on CT texture only (no ink model)."""
import sys,json,csv,struct,time,urllib.request,urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,torch,zstandard,tifffile
from scipy import ndimage as ndi,optimize as opt
from scipy.spatial.transform import Rotation as Ro
H=Path.home()/"vesuvius-project/external/HerculeX"; sys.path.insert(0,str(H))
from sampling.column_sampling import load_surface,readable_mesh,grid_normals,columns
from sampling.sheet_images import extended
D=H/"data/outputs"; U="band-0018-0024"; PC=D/f"unwrapping/level/PHerc0846A/20250728152254/pieces/{U}"; ST=D/f"stacks/level/PHerc0846A/20250728152254/mesh-bridged-8-smoothed-1.5/{U}"
LK=Path.home()/"vesuvius-project/hx0846a_look"; OUT=LK/"xscan"; OUT.mkdir(exist_ok=True)
T=json.loads((LK/"reg/rigid.json").read_text()); x=np.array(T["x"]); c0=np.array(T["c0"]); RG=Ro.from_euler('zyx',x[:3],degrees=True); VC=.009362; VF=.002403*4
URL="https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0846A/volumes/20260319102732-2.403um-0.2m-77keV-masked.zarr/2"
SH=(3785,7397,7397); dev="cuda"; tot=0; CA=Path('/dev/shm/xscan'); CA.mkdir(exist_ok=True)
def tofine(pz): return RG.apply((pz-c0)[...,::-1].reshape(-1,3))[:,::-1]+x[3:6]     # mm zyx -> mm zyx
# selection rule, fixed in advance: KEEP, >95 % inside the fine scan, 5 best Reader scores
K=[(r['piece'],float(r['reader_score'])) for r in csv.DictReader(open(sys.argv[1])) if r['band']==U and r['verdict']=='KEEP']
for p in (2000026,130,1000075,1000083):
    j=json.loads((D/f"unwrapping/level/PHerc0846A/20250728152254/faces/level-0/{U}/piece-{p:04d}-taught-side.json").read_text()); K.append((p,max(j['near'],j['far'])))
C=[]
for p,s in K:
    p=int(p); X,_=load_surface(PC/f"piece-{p:04d}"); z=X[2][X[0]>=0]*VC
    if ((z>18.2)&(z<53.9)).mean()>.95: C.append((s,p))
C.sort(reverse=True); print(len(C),"eligible; selected",C[:5],flush=True)
def get(k):
    f=CA/('_'.join(map(str,k)))
    if f.exists(): return k,f.read_bytes()
    for i in range(5):
        try: b=urllib.request.urlopen(f"{URL}/{k[0]}/{k[1]}/{k[2]}",timeout=60).read(); f.write_bytes(b); return k,b
        except urllib.error.HTTPError as e:
            if e.code in(403,404): return k,None
        except Exception: time.sleep(1)
    raise IOError(k)
rep=[]
for score,p in C[:5]:
    t=time.time(); X,m=load_surface(PC/f"piece-{p:04d}"); M=readable_mesh(X,m["stride"]); M=extended(np.where(M[0]>0,M,-1.).astype(np.float32)); cen=np.array([c0[2],c0[1],0],np.float32)/VC
    N=grid_normals(M,cen,m["stride"]*m["voxel_um"]); P=np.stack([columns(a,m["stride"]) for a in M]); Q=np.stack([columns(a,m["stride"]) for a in N])
    raw=(ST/f"piece-{p:04d}.zst").read_bytes(); s=struct.unpack_from('III',raw); A=np.frombuffer(zstandard.ZstdDecompressor().decompress(raw[12:],max_output_size=int(np.prod(s))),np.uint8).reshape(s)
    assert P.shape[1:]==s[1:],(P.shape,s); h,w=s[1:]; good=columns((M[0]>0).astype(np.float32),m['stride'])>.9999; ok=(A>0).all(0)&good
    pts=P[:,ok].T; nrm=Q[:,ok].T
    # chunks needed, with a 0.15 mm margin
    need=set()
    for d in (-9,0,9):
        q=tofine(((pts+d*nrm)[::7,::-1])*VC)/VF
        for o in np.array(np.meshgrid([-3,3],[-3,3],[-3,3])).reshape(3,-1).T: need|=set(map(tuple,np.unique(((q+o)//128).astype(int),axis=0)))
    need=[k for k in need if all(0<=a<=(n-1)//128 for a,n in zip(k,SH))]
    if tot+len(need)*2.0972e6>3.0e9: print("budget reached, stop before",p); break
    with ThreadPoolExecutor(24) as ex: got=[g for g in ex.map(get,need)]
    tot+=sum(len(b) for _,b in got if b); tab=np.zeros([-(-n//128) for n in SH],np.int32); bl=[np.zeros((128,)*3,np.uint8)]
    for k,b in got:
        if b: tab[k]=len(bl); bl.append(np.frombuffer(b,np.uint8).reshape(128,128,128))
    V=torch.from_numpy(np.stack(bl)); del bl,got; tab=torch.from_numpy(tab)
    try: V=V.to(dev); tab=tab.to(dev); dv=dev
    except RuntimeError: V=V.cpu(); tab=tab.cpu(); dv="cpu"
    def sample(q): # q fine voxel zyx, float torch
        q=q-.5; f=q.floor(); r=(q-f); f=f.long(); out=torch.zeros(len(q),device=q.device)
        for c in range(8):
            o=torch.tensor([(c>>2)&1,(c>>1)&1,c&1],device=q.device); i=f+o
            for a,n in enumerate(SH): i[:,a].clamp_(0,n-1)
            b=tab[i[:,0]>>7,i[:,1]>>7,i[:,2]>>7].long(); j=i&127
            out+=V[b,j[:,0],j[:,1],j[:,2]].float()*torch.where(o.bool(),r,1-r).prod(1)
        return out
    mid=tofine(pts[:,::-1]*VC).mean(0)
    def place(pt,d): # d: 3 shift um, 3 rot deg*10 ; pt coarse voxel xyz
        q=tofine((pt[:,::-1]+.5)*VC); q=Ro.from_rotvec(np.array(d[3:])/10,degrees=True).apply(q-mid)+mid+np.array(d[:3])/1000
        return torch.from_numpy((q/VF).astype(np.float32)).to(dv)
    rng=np.random.default_rng(0); I=rng.integers(0,len(pts),120000); L=rng.integers(3,14,120000); ii=np.flatnonzero(ok)[I]
    val=torch.from_numpy(A.reshape(s[0],-1)[L,ii].astype(np.float32)).to(dv)
    cc=lambda a,b: float(torch.corrcoef(torch.stack([a,b]))[0,1])
    f=lambda d,g=1,sel=slice(None): cc(val[sel],sample(place((pts[I]+g*(L-8)[:,None]*nrm[I])[sel],d)))
    f0=lambda e,g:cc(val,sample(place(pts[I]+(g*(L-8)+e)[:,None]*nrm[I],np.zeros(6))))
    z6=np.zeros(6); (n0,e0,g)=max((f0(e,g),e,g) for g in (1,-1) for e in range(-9,10)); print("   depth offset of the stored window (layers)",e0,"side",g,"NCC",round(n0,3),flush=True)
    pts=pts+e0*nrm; start=[0,0,0,0]
    r=opt.minimize(lambda d:-f(d,g),[0,0,0,0,0,0],method='Powell',options=dict(xtol=.05,maxiter=4)); d=r.x
    yy,xx=np.unravel_index(ii,ok.shape); quad=[round(f(d,g,np.flatnonzero((yy>h//2)==a)[:]if 0 else torch.from_numpy(np.flatnonzero(((yy>h//2)==a)&((xx>w//2)==b))).numpy()),2) for a in (0,1) for b in (0,1)]
    prof=[round(f([d[0],d[1],d[2],*d[3:]],g) if e==0 else cc(val,sample(place(pts[I]+(g*(L-8)+e)[:,None]*nrm[I],d))),2) for e in (-6,-3,-1,0,1,3,6)]
    B=np.zeros_like(A)
    for k in range(s[0]):
        o=np.concatenate([sample(place(pts[a:a+400000]+g*(k-8)*nrm[a:a+400000],d)).cpu().numpy() for a in range(0,len(pts),400000)]); B[k][ok]=np.clip(np.round(o),0,255)
    np.save(OUT/f"{p:07d}_coarse.npy",A); np.save(OUT/f"{p:07d}_fine.npy",B)
    cov=float((B[:,ok]>0).all(0).mean())
    print(f"piece {p} reader {score:.3f}: {len(need)} chunks, side {g:+d}, texture NCC global {f(z6,g):.2f} refined {-r.fun:.2f}, shift um {d[:3].round(1)} rot deg {(d[3:]/10).round(3)}, quadrants {quad}, depth profile {prof}, covered {cov:.2f}, mean/std coarse {A[:,ok].mean():.0f}/{A[:,ok].std():.0f} fine {B[:,ok].mean():.0f}/{B[:,ok].std():.0f}, total {tot/1e9:.2f} GB, {time.time()-t:.0f}s",flush=True)
    rep.append(dict(piece=p,reader=score,ncc=-r.fun,shift_um=list(d[:3]),side=g)); del V
(OUT/"alignment.json").write_text(json.dumps(rep,indent=1))
