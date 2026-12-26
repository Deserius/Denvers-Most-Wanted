import pickle,numpy as np,io,urllib.request,concurrent.futures as cf,laspy,time,collections,sys
from pyproj import Transformer
U,m,H=pickle.load(open('ept.pkl','rb'))
LOC='+proj=tmerc +lat_0=39.74725 +lon_0=-105.00175 +k=1 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs'
T=Transformer.from_crs('EPSG:3857',LOC,always_xy=True); I=Transformer.from_crs('EPSG:4326','EPSG:3857',always_xy=True)
cx,cy=I.transform(-105.00175,39.74725)
g=np.linspace(-3200,3200,41); GX,GY=np.meshgrid(g,g); lx,ly=T.transform(GX.ravel()+cx,GY.ravel()+cy)
def bas(x,y): return np.stack([np.ones_like(x),x,y,x*x,x*y,y*y,x**3,x*x*y,x*y*y,y**3],-1)
s=3200.; A=bas(GX.ravel()/s,GY.ravel()/s); C,_,_,_=np.linalg.lstsq(A,np.stack([lx,ly],-1),rcond=None); print('fit err m',np.abs(A@C-np.stack([lx,ly],-1)).max())
X0,Y0=-2260.,-1690.; NX,NY=9040,6760   # 0.5 m cells, row 0 = south
Z0=1500.
mk=lambda n,sh,dt,f: np.lib.format.open_memmap(f'ras/{n}.npy','w+',dt,sh)
import os; os.makedirs('ras',exist_ok=True)
b6=np.full((NY,NX),-1,np.int16); veg=np.full((NY,NX),-1,np.int16); oth=np.full((NY,NX),-1,np.int16); gs=np.zeros((NY//2,NX//2),np.float32); gc=np.zeros((NY//2,NX//2),np.uint16); wat=np.zeros((NY//2,NX//2),np.uint8)
cls=collections.Counter()
def dl(k):
    for t in range(5):
        try: return urllib.request.urlopen(U+'ept-data/%d-%d-%d-%d.laz'%k,timeout=120).read()
        except Exception as e: err=e; time.sleep(1+t)
    raise err
ks=[k for k in H if H[k]>0]; t0=time.time(); n=0
with cf.ThreadPoolExecutor(6) as ex:
    it=iter(ks); pend=collections.deque(ex.submit(dl,k) for _,k in zip(range(8),it)); i=0
    while pend:
        d=pend.popleft().result()
        k=next(it,None)
        if k: pend.append(ex.submit(dl,k))
        L=laspy.read(io.BytesIO(d)); x=(np.asarray(L.x)-cx)/s; y=(np.asarray(L.y)-cy)/s; z=np.asarray(L.z); c=np.asarray(L.classification)
        P=bas(x,y)@C; px,py=P[:,0],P[:,1]
        ok=(px>X0)&(px<X0+NX*.5)&(py>Y0)&(py<Y0+NY*.5)&(c!=7)&(c!=18)&(z>1500)&(z<1820); px,py,z,c=px[ok],py[ok],z[ok],c[ok]
        n+=len(z); u,v=np.unique(c,return_counts=True); cls.update(dict(zip(u.tolist(),v.tolist())))
        ix=((px-X0)*2).astype(np.int32); iy=((py-Y0)*2).astype(np.int32); q=((z-Z0)*100).astype(np.int16)
        for M,sel in ((b6,c==6),(veg,(c==5)|(c==4)|(c==3)),(oth,(c==1)|(c==17))):
            if sel.any(): np.maximum.at(M,(iy[sel],ix[sel]),q[sel])
        G=(c==2)|(c==8); np.add.at(gs,(iy[G]//2,ix[G]//2),(z[G]-Z0).astype(np.float32)); np.add.at(gc,(iy[G]//2,ix[G]//2),1)
        Wt=c==9
        if Wt.any(): wat[iy[Wt]//2,ix[Wt]//2]=1; np.add.at(gs,(iy[Wt]//2,ix[Wt]//2),(z[Wt]-Z0).astype(np.float32)); np.add.at(gc,(iy[Wt]//2,ix[Wt]//2),1)
        i+=1
        if i%200==0: print(i,len(ks),n,round(time.time()-t0),'s',flush=True)
for a,M in (('b6',b6),('veg',veg),('oth',oth),('gs',gs),('gc',gc),('wat',wat)): np.save(f'ras/{a}.npy',M)
print('DONE',n,dict(cls),round(time.time()-t0),'s')
