# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Replay true contour parity and native cap-region count for each nominated source."""
from author import ASSET,STEM,RUN,PLANES,NAMES,UTERINE,TUBAL,PROD,claim,write
from route_verify import mesh, signed_grid,trilinear
from collections import defaultdict,deque
from pathlib import Path
from cap_replay import replay
import ast,json,math,sys

reference=PROD/"anatomy-wave65/var-adipose-patella-r2/author.py"
code=ast.parse(reference.read_text(encoding="utf-8-sig"))
cut=next(x for x in code.body if isinstance(x,ast.FunctionDef) and x.name=="cut_contours")
namespace={"defaultdict":defaultdict}
exec(compile(ast.Module(body=[cut],type_ignores=[]),str(reference),"exec"),namespace)
contours=namespace["cut_contours"]

def inspect():
    result={}
    cache={}
    for name,(kind,plane) in PLANES.items():
        source=RUN/"fields"/kind/"export"/(NAMES[kind]+".10d")
        field=source.with_suffix(".sdfb")
        cutfile=RUN/"sections/export/sections"/(name+".json")
        sc=json.loads(cutfile.read_text(encoding="utf8"))
        assert sc["source_sha256"]==claim(source)["sha256"]
        assert all(abs(x-y)<1e-8 for x,y in zip(sc["plane_abcd"],plane)),(name,sc["plane_abcd"],plane)
        assert sc["cut_wall_triangles"]>=200
        if kind not in cache:
            p,f=mesh(source)
            cache[kind]=[tuple(p[i] for i in t) for t in f]
        exact=contours(cache[kind],plane)
        roi=UTERINE if kind in ("uterine","route-vaginal") else TUBAL if kind.startswith("tube-") else None
        candidate_picks=sum(g["index_count"]//3 for g in sc["pick_groups"] if g["surface_region"]==2 and g["iri"]==roi)
        lattice=signed_grid(field)
        positive=[]
        if roi:
            search=lattice
            for loop in exact["cavities"]:
                p=loop["centroidM"]
                value=trilinear(search,p)
                if value>0:
                    positive.append(dict(positiveCentroidClearanceMm=value*1000,**loop))
            assert len(positive)==1,(name,positive)
            if kind.startswith("tube-") or name=="offset-axial-endometrial-lumen-body":
                assert candidate_picks>=350,(name,candidate_picks)
        cap_groups=replay(field,source,plane) if roi else []
        genuine=sum(g["exactContourCentroids"] for g in cap_groups)
        if kind.startswith("tube-") or name=="offset-axial-endometrial-lumen-body":
            assert sum(g["triangles"] for g in cap_groups)==candidate_picks,(name,cap_groups,candidate_picks)
            assert genuine>=350 and all(g["exactContourCentroids"] for g in cap_groups),(name,cap_groups)
        matched=None
        if roi:
            p=positive[0]
            if "whole" not in cache:
                coordinates,faces=mesh(RUN/"fields/whole/export"/(STEM+".10d"))
                cache["whole"]=[tuple(coordinates[i] for i in t) for t in faces]
            candidates=contours(cache["whole"],plane)["cavities"]
            if candidates:
                full=min(candidates,key=lambda q:math.dist(q["centroidM"],p["centroidM"]))
                matched=dict(wholeContour=full,absoluteAreaDifferenceMm2=abs(full["areaMm2"]-p["areaMm2"]),
                             centroidOffsetMm=1000*math.dist(full["centroidM"],p["centroidM"]))
        result[name]=dict(fullRegistrationComparison=matched,member="outputs/sections/"+name+".json",descriptor=claim(cutfile),source=claim(source),
                          field=claim(field),fieldResolution=list(lattice[2]),gridSpacingM=list(lattice[1]),sourceScope=kind,plane=plane,wallTriangles=sc["cut_wall_triangles"],
                          rawLumenTriangles=sc["lumen_triangles"],namedTargetCandidateTriangles=candidate_picks,
                          namedTargetIri=roi,genuineLumenTriangles=genuine,nativeCapReplay=cap_groups,exactMeshContours=exact,verifiedPositivePhysicalContour=positive,
                          registration="Local field uses the same authored continuous anatomy functions and exact metric frame, with a finite regional crop clear of the section plane." if roi else "Actual whole native leaf neutral tissue control.")
        print(name,sc["cut_wall_triangles"],candidate_picks,[v["areaMm2"] for v in positive],flush=True)
    write(RUN/"native-section-qualification.json",sections=result,
          meaning="Contour areas from exact native triangle surfaces and signed centres. Distinct eligible cavity source per uterine tract and each bilateral ampullary target.")

if __name__=="__main__":
    inspect()





