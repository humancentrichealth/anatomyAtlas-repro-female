# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Registered local high-sampling airway-style route tests adapted to physiologic outlets."""
from route_verify import routes, mesh, screen_index, crosses, signed_grid, trilinear
from author import RUN,claim,write
from math import dist
from positive_path import search

def test():
    named=routes()
    entries={}
    for region,(side, predicate) in {
       "route-ostia-left":("left",lambda p:.012<=p[0]<=.051),
       "route-ostia-right":("right",lambda p:.012<=abs(p[0])<=.050),
       "route-distal-left":("left",lambda p:p[0]>=.050),
       "route-distal-right":("right",lambda p:abs(p[0])>=.049),
       "route-vaginal":("uterovaginal",lambda p:-.101<=p[1]<=-.043),
       "route-cervix":("uterovaginal",lambda p:-.037<=p[1]<=-.0025),
    }.items():
        chart=RUN/"fields"/region/"export"
        stem="registered-vaginal-canal-wall" if region=="route-vaginal" else region
        leaf=chart/(stem+".10d")
        field=chart/(stem+".sdfb")
        grid=signed_grid(field)
        raw=screen_index(mesh(leaf))
        points=[r for r in named[side] if predicate(r)]
        values=[trilinear(grid,p) for p in points]
        cuts=[i for i,(a,b) in enumerate(zip(points,points[1:])) if crosses(raw,a,b)]
        robust=search(grid,raw,points) if cuts or min(values)<=0 else {"pathPositive":True,"verifiedLinearCentreline":True}
        entries[region]=dict(physicalSignedRoute=robust,registeredLeaf=claim(leaf),registeredField=claim(field),entryPointM=points[0],
                             exitPointM=points[-1],lengthMm=1000*sum(dist(a,b) for a,b in zip(points,points[1:])),
                             nativeSignedClearanceMinimumMm=1000*min(values),signedNegativeSampleCount=sum(v<=0 for v in values),
                             meshWallCrossingCount=len(cuts),negativeSampleIndices=[i for i,v in enumerate(values) if v<=0],walls=cuts)
        print(region,entries[region]["nativeSignedClearanceMinimumMm"],len(cuts),flush=True)
    write(RUN/"registered-local-route-verification.json",routes=entries,
          note="Technical clipping surfaces lie beyond tested interior route waypoints. Distal coordinates advance through the natural abdominal ostia into exterior.")

if __name__=="__main__":
    test()


