"""Blurred-map correlation between ink models on the PHerc. 0139 control, in the correct and the reversed depth order."""
import numpy as np,tifffile
from pathlib import Path
from scipy import ndimage as ndi
P=Path.home()/"vesuvius-project"; rd=lambda f:np.squeeze(tifffile.imread(f)).astype(np.float32)/255
A=P/"control/pherc0139-w035/argus/w035_argus3_L5"; B=P/"predictions/readers/w035/w035_reader3"; C=P/"control/pherc0139-w035/w035_s42-75k"
for s in ('','_reverse'):
    a,b,c=[rd(str(x)+s+'.tif') for x in (A,B,C)]; h=min(x.shape[0] for x in(a,b,c));w=min(x.shape[1] for x in(a,b,c)); a,b,c=[x[:h,:w] for x in (a,b,c)]
    m=ndi.binary_erosion((a>0)&(b>0),iterations=10); g=lambda x:ndi.gaussian_filter(x,12)[m]
    print(s or 'forward','argus-reader %.2f argus-ink9um %.2f reader-ink9um %.2f'%tuple(np.corrcoef(g(x),g(y))[0,1] for x,y in((a,b),(a,c),(b,c))))
