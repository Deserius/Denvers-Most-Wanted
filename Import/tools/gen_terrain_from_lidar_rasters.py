import numpy as np, json, gzip
from scipy.ndimage import distance_transform_edt
# ras/*.npy are 1 m cells (lidar.py aggregated 0.5 m -> 1 m), row0=south, col0=west
G=np.load('ras/gs.npy').astype(np.float64); C=np.load('ras/gc.npy').astype(np.float64); W=np.load('ras/wat.npy').astype(np.uint8)
X0,Y0=-2260.0,-1690.0; DF=2; CM=1.0*DF  # true 2 m cells
nr,nc=G.shape; nr-=nr%DF; nc-=nc%DF; G=G[:nr,:nc]; C=C[:nr,:nc]
Gs=G.reshape(nr//DF,DF,nc//DF,DF).sum((1,3)); Cs=C.reshape(nr//DF,DF,nc//DF,DF).sum((1,3))
Ws=W[:nr,:nc].reshape(nr//DF,DF,nc//DF,DF).max((1,3))
ground=np.full(Gs.shape,np.nan); m=Cs>0; ground[m]=Gs[m]/Cs[m]+1500.0
inv=np.isnan(ground)
_,ij=distance_transform_edt(inv,return_distances=True,return_indices=True); i,j=ij
ground[inv]=ground[i[inv],j[inv]]
gm=np.nanmean(ground[~inv]); ground[Ws>0]=np.minimum(ground[Ws>0],gm-1.5)
NY,NX=ground.shape
print('2m ground',ground.shape,'cover E',X0,'..',X0+NX*CM,'N',Y0,'..',Y0+NY*CM,'z',round(float(np.nanmin(ground)),2),round(float(np.nanmax(ground)),2))
OUT='/home/user/RealDenver/Import/Geo'
def save(name,emin,emax,nmin,nmax):
    c0,c1=int(round((emin-X0)/CM)),int(round((emax-X0)/CM)); r0,r1=int(round((nmin-Y0)/CM)),int(round((nmax-Y0)/CM))
    sub=ground[r0:r1,c0:c1]; zmin=float(np.nanmin(sub))
    v=((sub-zmin)*100).clip(0,65535).astype('<u2')
    assert v.shape[1]==int(round((emax-emin)/CM)) and v.shape[0]==int(round((nmax-nmin)/CM)), v.shape
    open(f'{OUT}/{name}.raw','wb').write(v.tobytes())
    json.dump({'nx':int(v.shape[1]),'ny':int(v.shape[0]),'cell_m':CM,'zmin_m':zmin,
               'e_min':emin,'e_max':emax,'n_min':nmin,'n_max':nmax,
               'note':'world Z(m)=zmin_m+raw/100; real lidar DEM CO_DRCOG_2_2020; row0=south(n_min), col0=west(e_min)'},
              open(f'{OUT}/{name}.json','w'),indent=1)
    print(name,v.shape,'zmin',round(zmin,2))
save('terrain_2m',-2200,2200,-1650,1650)
save('terrain_downtown_2m',-1300,1300,-1100,1100)
# rebuild building bases: ArcGIS GROUND_ELE by id, then snap to correct DEM at centroid
arc={}
try:
    for f in json.load(gzip.open('raw/bldg22.json.gz','rt')):
        ge=(f.get('properties') or {}).get('GROUND_ELE')
        if ge: arc[f['id']]=float(ge)*0.3048
    print('arcgis bases',len(arc))
except Exception as ex:
    print('no arcgis raw:',ex)
B=json.load(gzip.open(f'{OUT}/buildings.json.gz','rt'))
def gat(e,n):
    c=int((e-X0)/CM); r=int((n-Y0)/CM)
    return float(ground[r,c]) if 0<=r<NY and 0<=c<NX else None
narc=nsnap=0
for b in B:
    if b['id'] in arc: b['base_m']=round(arc[b['id']],2); narc+=1
    cx=sum(p[0] for p in b['ring'])/len(b['ring']); cy=sum(p[1] for p in b['ring'])/len(b['ring'])
    g=gat(cx,cy)
    if g is not None: b['base_m']=round(g,2); nsnap+=1
    b['base_source']='lidar2m' if g is not None else 'arcgis'
json.dump(B,gzip.open(f'{OUT}/buildings.json.gz','wt',compresslevel=4))
open(f'{OUT}/buildings.json','w').write(json.dumps(B))
print('buildings',len(B),'arcgis restored',narc,'lidar snapped',nsnap)
np.save('ras/ground2m.npy',ground)
