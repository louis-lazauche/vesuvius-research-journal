"""Compare ink maps of the same pieces read from the two scans (after cross_scan.py and inference). Output images are confidential."""
import numpy as np,tifffile,sys
from pathlib import Path
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
O=Path.home()/"vesuvius-project/hx0846a_look/xscan"; rd=lambda f:np.squeeze(tifffile.imread(f)).astype(np.float32)/255
for p in ("1000061","0000061"):
    A,B=[np.load(O/f"{p}_{s}.npy") for s in("coarse","fine")]; m=(A>0).all(0)&(B>0).all(0); e=ndi.binary_erosion(m,iterations=48); g=lambda x:ndi.gaussian_filter(x,12)
    M={(k,s,d):g(rd(O/f"{p}_{s}_{k}{d}.tif")) for k in("argus","ink9") for s in("coarse","fine") for d in("","_reverse")}; raw={q:rd(O/f"{p}_{q[1]}_{q[0]}{q[2]}.tif") for q in M}
    cc=lambda a,b,w:np.corrcoef(a[w],b[w])[0,1]; print("==",p,"px",e.sum())
    for k in("argus","ink9"):
        fr={s+d:round(float((raw[k,s,d][e]>.5).mean()),3) for s in("coarse","fine") for d in("","_reverse")}
        out=[]
        for d in("","_reverse"):
            a,b=M[k,"coarse",d],M[k,"fine",d]; base=[]
            for dy,dx in ((300,0),(-300,0),(0,300),(0,-300),(400,400),(-400,400)):
                w=e&np.roll(e,(dy,dx),(0,1)); base.append(cc(a,np.roll(b,(dy,dx),(0,1)),w))
            ta,tb=[x[e]>np.quantile(x[e],.95) for x in(a,b)]; out.append((d or"forward",'cross-scan r %.2f'%cc(a,b,e),'shifted max %.2f'%max(base),'top5%% overlap %.2f'%(2*(ta&tb).sum()/(ta.sum()+tb.sum()))))
        print(k,"share>.5",fr,"\n   ",out,"\n    fwd-vs-rev r within scan: coarse %.2f fine %.2f"%tuple(cc(M[k,s,""],M[k,s,"_reverse"],e) for s in("coarse","fine")),flush=True)
    T=600; S=Image.new("RGB",(3*T,2*T),(60,60,90)); D=ImageDraw.Draw(S)
    for i,s in enumerate(("coarse","fine")):
        V=(A,B)[i][6:11].mean(0); lo,hi=np.percentile(V[m],[1,99])
        for j,x in enumerate((np.clip((V-lo)/(hi-lo),0,1),raw["argus",s,""],raw["argus",s,"_reverse"])):
            im=Image.fromarray((np.where(m,x,.06)*255).astype(np.uint8)).convert("RGB"); im.thumbnail((T-6,T-30),Image.LANCZOS); S.paste(im,(j*T,i*T+24)); D.text((j*T+4,i*T+3),f"{p} scan {('9.4um 113keV','2.4um 77keV')[i]} "+("CT","Argus forward","Argus reversed")[j],fill=(255,255,0),font_size=16)
    S.save(sys.argv[1]+f"/xscan_{p}.png")
