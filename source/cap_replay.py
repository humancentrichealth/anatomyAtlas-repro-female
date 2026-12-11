# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Independent cardinal cap and exact native-mesh tissue boundary comparison."""
from math import floor,atan2
from collections import defaultdict
from itertools import combinations
from route_verify import signed_grid,mesh
from author import PROD

CORNERS=((0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1))
TETS=((0,1,2,6),(0,2,3,6),(0,3,7,6),(0,7,4,6),(0,4,5,6),(0,5,1,6))

p=PROD/"anatomy-wave73/limb-forearm-radius-ulna-r2/primary_medulla.py"
s=p.read_text(encoding="utf-8-sig")
source=s[s.index("def loops"):s.index("def main()")]
exec(compile(source,str(p),"exec"))

def clip(poly):
    points=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if a[1]>=0:
           points.append(a[2])
        if (a[1]>0)!=(b[1]>0) and a[1]!=b[1]:
            t=a[1]/(a[1]-b[1])
            q=tuple(x+t*(y-x) for x,y in zip(a[2],b[2]))
            if not points or q!=points[-1]:
                points.append(q)
    return points

def replay(path,leaf,plane):
    origin,spacing,shape,top,val=signed_grid(path)
    pivot=max(range(3),key=lambda i:abs(plane[i]))
    u,v=(pivot+1)%3,(pivot+2)%3
    assert all(abs(plane[i])<1e-12 for i in (u,v))
    at=-plane[3]/plane[pivot]
    lattice=(at-origin[pivot])/spacing[pivot]
    layer=floor(lattice)
    assert 0<=layer<shape[pivot]-1
    sections=mesh(leaf)
    outline=loops(([(p[u],p[pivot],p[v]) for p in sections[0]],sections[1]),at)
    true=[p for p in outline if sum(inside(p[0],q) for q in outline if q is not p)%2]
    positive=[]
    exterior=[]
    parent=[]
    edges={}
    def root(s):
        while parent[s]!=s:
            parent[s]=parent[parent[s]]
            s=parent[s]
        return s
    def add(poly):
        i=len(positive)
        positive.append(poly)
        parent.append(i)
        exterior.append(False)
        for a,b in zip(poly,poly[1:]+poly[:1]):
            if a[1]<=0 and b[1]<=0: continue
            keys=a[0]+b[0]
            it=root(i)
            edge=tuple(sorted((a[0],b[0])))
            if any(all(k[j]==bound for k in keys) for j in (u,v) for bound in (0,shape[j]-1)):
                exterior[it]=True
            if a[1]>0 and any(all(k[j]==bound for k in a[0]) for j in (u,v) for bound in (0,shape[j]-1)):
                exterior[it]=True
            if edge in edges:
                jt=root(edges[edge])
                if it!=jt:
                    parent[jt]=it
                    exterior[it]|=exterior[jt]
            else:
                edges[edge]=i
    for i in range(shape[u]-1):
        for j in range(shape[v]-1):
            base=[0,0,0]
            base[pivot]=layer
            base[u]=i
            base[v]=j
            coords=[tuple(a+b for a,b in zip(base,c)) for c in CORNERS]
            for tet in TETS:
                poly=[]
                for a,b in combinations(tet,2):
                    c,d=coords[a],coords[b]
                    if c[pivot]==d[pivot]: continue
                    f=(lattice-c[pivot])/(d[pivot]-c[pivot])
                    point=tuple(origin[q]+spacing[q]*(c[q]+f*(d[q]-c[q])) for q in (u,v))
                    s0,s1=val(c),val(d)
                    poly.append((tuple(sorted((c,d))),s0+f*(s1-s0),point))
                if len(poly)<3 or not any(s[1]>0 for s in poly): continue
                center=[sum(a[2][q] for a in poly)/len(poly) for q in range(2)]
                poly.sort(key=lambda a:atan2(a[2][1]-center[1],a[2][0]-center[0]))
                add(poly)
    tally=defaultdict(lambda:[0,0,0.0])
    for i,p in enumerate(positive):
        group=root(i)
        if exterior[group]: continue
        polygon=clip(p)
        for j in range(1,len(polygon)-1):
            a,b,c=(polygon[k] for k in (0,j,j+1))
            double_area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
            if double_area<1e-20:continue
            point=tuple((a[d]+b[d]+c[d])/3 for d in (0,1))
            tally[group][0]+=1
            tally[group][1]+=any(inside(point,w) for w in true)
            tally[group][2]+=double_area*.5e6
    return [dict(triangles=count,exactContourCentroids=inside_count,areaMm2=area_mm2)
            for count,inside_count,area_mm2 in sorted(tally.values(),reverse=True)]
