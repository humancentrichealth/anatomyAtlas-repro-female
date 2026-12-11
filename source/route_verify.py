# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Compare neutral anatomy, signed source and open routes in the common frame."""
from math import floor,dist,degrees,atan2
from itertools import product
from collections import defaultdict, Counter
from struct import unpack_from
import importlib.util,json
from mesh import sub,cross,dot
from author import ROOT,PROD,RUN,GEOMETRY,STEM,NAMES,SCOPES,claim,write

p=PROD/"anatomy-wave73/limb-forearm-radius-ulna-r2/qualify.py"
a=p.read_text(encoding="utf-8-sig")
prefix=a[a.index("def signed_grid"):a.index("NEIGHBORS=")]
from functools import lru_cache
exec(compile(prefix,str(p),"exec"))

def raw_sdf(path):
    s=path.read_bytes()
    magic,n=unpack_from("<8sI",s)
    assert magic==b"Q42SDF16"
    origin=unpack_from("<3f",s,12)
    step=unpack_from("<3f",s,24)
    def value(c):
        x,y,z=c
        if min(c)<0 or max(c)>=n: return .1
        return unpack_from("<f",s,36+(x+y*n+z*n*n)*4)[0]
    return origin,step,(n,n,n),0,value

def mesh(path):
    data=path.read_bytes()
    table,count=unpack_from("<II",data,56)
    start,size=next(unpack_from("<II",data,table+24*i+4) for i in range(count) if data[table+24*i]==1)
    block=data[start:start+size]
    flags,n,f=unpack_from("<H2xII",block,0)
    lo,hi=unpack_from("<3f",block,12),unpack_from("<3f",block,24)
    pts=[tuple(a+(b-a)*t/65535 for a,b,t in zip(lo,hi,unpack_from("<3H",block,40+6*i))) for i in range(n)]
    fmt,stride=("<3H",6) if flags&1 else ("<3I",12)
    faces=[unpack_from(fmt,block,40+6*n+stride*i) for i in range(f)]
    return pts,faces

def raw_geometry(filename):
    vertices=[]
    faces=[]
    for line in filename.read_text(encoding="utf8").splitlines():
        if line.startswith("v "): vertices.append(tuple(map(float,line.split()[1:])))
        elif line.startswith("f "): faces.append(tuple(int(t)-1 for t in line.split()[1:]))
    return vertices,faces

def screen_index(surface):
    size=.003
    boxes=defaultdict(list)
    tris=[]
    for j,face in enumerate(surface[1]):
        tri=[surface[0][i] for i in face]
        lo,hi=[tuple(fn(v[i] for v in tri) for i in range(3)) for fn in (min,max)]
        for box in product(*(range(floor(a/size),floor(b/size)+1) for a,b in zip(lo,hi))):
            boxes[box].append(j)
        a,b,c=tri
        tris.append((a,sub(b,a),sub(c,a)))
    return boxes,tris,size

def crosses(index,first,last):
    boxes,tris,size=index
    lo=[min(x,y) for x,y in zip(first,last)]
    hi=[max(x,y) for x,y in zip(first,last)]
    pool={i for box in product(*(range(floor(x/size),floor(y/size)+1) for x,y in zip(lo,hi))) for i in boxes[box]}
    ray=sub(last,first)
    hits=[]
    for i in pool:
        a,u,v=tris[i]
        c=cross(ray,v)
        det=dot(u,c)
        if abs(det)<1e-15: continue
        d=sub(first,a)
        f=dot(d,c)/det
        if not 0<=f<=1: continue
        k=cross(d,u)
        g=dot(ray,k)/det
        t=dot(v,k)/det
        if 0<=g and f+g<=1 and 1e-8<t<1-1e-8: hits.append(i)
    return hits

def resample(path,spacing=.00024):
    points=[path[0]]
    for a,b in zip(path,path[1:]):
        n=1+int(dist(a,b)/spacing)
        points.extend(tuple(x+(y-x)*i/n for x,y in zip(a,b)) for i in range(1,n+1))
    return points

def scale(coords):
    return tuple(x*.001 for x in coords)

def routes():
    anchors=json.loads((GEOMETRY/"analytic-route-anchors.json").read_text(encoding="utf8"))
    core=[scale((0,y,z)) for y,z,_,_ in anchors["uterineCanal"] if y<=35]
    vagina=[scale((0,y,z)) for y,z,_,_ in anchors["vagina"] if y<=-32]
    tract=vagina+core
    result={"uterovaginal":resample(tract)}
    for side,course in anchors["courses"].items():
        points=[scale(p[:3]) for p in course]
        sx=1 if side=="left" else -1
        end=points[-1]
        extension=(end[0]+sx*.008,end[1]-.005,end[2]-.003)
        path=list(resample([(0,points[0][1],points[0][2]),*points,extension]))
        result[side]=path
    return result

def test(stage="native"):
    source=(RUN/"fields/whole/export"/(STEM+".10d")) if stage=="native" else (ROOT/"geometry-reduced"/"whole.obj" if stage=="reduced" else GEOMETRY/"whole.obj")
    geometry=mesh(source) if stage=="native" else raw_geometry(source)
    index=screen_index(geometry)
    density=(ROOT/"geometry-reduced" if stage in ("native","reduced") else GEOMETRY)/"whole.sdf"
    raw=raw_sdf(density)
    native=None
    if stage=="native":
        native_path=source.with_suffix(".sdfb")
        native=signed_grid(native_path)
    result={}
    for name,route in routes().items():
        cuts=[{"edge":[a,b],"nativeCrossingTriangles":hits} for a,b in zip(route,route[1:]) if (hits:=crosses(index,a,b))]
        samples=[trilinear(raw,r) for r in route]
        native_samples=[trilinear(native,r) for r in route] if native else []
        result[name]=dict(startM=route[0],endM=route[-1],lengthMm=1000*sum(dist(a,b) for a,b in zip(route,route[1:])),
                          exactCrossingCount=len(cuts),firstCrossings=cuts[:12],analyticMinimumM=min(samples),
                          analyticNegativeSamples=sum(v<=0 for v in samples),
                          primary56MinimumM=min(native_samples) if native_samples else None,
                          primary56NegativeSamples=sum(v<=0 for v in native_samples),samplePointsM=route)
    control_points={"left-ovarian-stroma":(.0818,0,.020),"right-ovarian-stroma":(-.0794,-.002,.0216)}
    intact={k:dict(pointM=p,analyticDistanceMm=1000*trilinear(raw,p),
                   nativeDistanceMm=1000*trilinear(native,p) if native else None)
            for k,p in control_points.items()}
    if native:
        assert all(v["nativeDistanceMm"]<0 for v in intact.values()),intact
    write(RUN/("native-route-verification.json" if native else stage+"-route-verification.json"),
          mesh=claim(source),analyticSource=claim(density),primaryField=claim(native_path) if native else None,routes=result,intactParenchymalControls=intact,
          epistemic="Observed route on geometry; native 56 sampling failures, when present, remain explicit.")
    for k,v in result.items():
        print(k,v["lengthMm"],v["exactCrossingCount"],v["analyticMinimumM"],v["primary56MinimumM"],flush=True)

if __name__=="__main__":
    import sys
    RUN.mkdir(exist_ok=True)
    test(sys.argv[1] if len(sys.argv)>1 else "native")


