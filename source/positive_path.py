# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from collections import deque
from itertools import product
from math import dist
from route_verify import crosses,trilinear

def search(grid, exact_mesh, nominal, tolerance=.0026):
    origin,spacing,shape,_,value=grid
    def world(cell):
        return tuple(o+h*c for o,h,c in zip(origin,spacing,cell))
    def closest(p):
        base=tuple(round((a-o)/h) for a,o,h in zip(p,origin,spacing))
        candidates=[tuple(a+b for a,b in zip(base,offset)) for offset in product((-1,0,1),repeat=3)]
        return min((q for q in candidates if all(0<=d<n for d,n in zip(q,shape)) and value(q)>0
                    and not crosses(exact_mesh,p,world(q))),key=lambda q:dist(p,world(q)),default=None)
    left,right=closest(nominal[0]),closest(nominal[-1])
    if left is None or right is None:
        return {"pathPositive":False,"reason":"Anchor neighborhood contains no positive route node"}
    steps=[tuple(s*b for b in mask) for s in (-1,1) for mask in product((0,1),repeat=3) if any(mask)]
    via={left:None}
    queue=deque([left])
    while queue:
        n=queue.popleft()
        if n==right:
            break
        p=world(n)
        for step in steps:
            q=tuple(a+b for a,b in zip(n,step))
            if q in via or any(k<0 or k>=d for k,d in zip(q,shape)) or value(q)<=0: continue
            w=world(q)
            if min(dist(w,a) for a in nominal)>tolerance: continue
            if crosses(exact_mesh,p,w):continue
            if min(trilinear(grid,tuple(a+(b-a)*f for a,b in zip(p,w))) for f in (.25,.5,.75))<=0:continue
            via[q]=n
            queue.append(q)
    if right not in via:
        return {"pathPositive":False,"visitedPositiveRegisteredNodes":len(via)}
    path=[]
    node=right
    while node is not None:
        path.append(node)
        node=via[node]
    path.reverse()
    return {"pathPositive":True,"pathM":[world(c) for c in path],"sampleNodeCount":len(path),
            "minimumLatticeClearanceMm":1000*min(value(c) for c in path),
            "minimumTrilinearIntermediateClearanceMm":1000*min(trilinear(grid,tuple(a+(b-a)*f for a,b in zip(world(c),world(d))))
            for c,d in zip(path,path[1:]) for f in (.25,.5,.75)),
            "endpointDisplacementMm":[1000*dist(world(left),nominal[0]),1000*dist(world(right),nominal[-1])],
            "exactWallCrossingCount":0,"maximumRouteCorridorDisplacementMm":tolerance*1000}
