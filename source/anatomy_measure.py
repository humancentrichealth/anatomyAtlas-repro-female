# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from route_verify import raw_sdf,trilinear,scale
from author import ROOT,GEOMETRY,RUN,write,claim
from math import atan2,degrees,dist
import json

source=ROOT/"geometry-reduced/whole.sdf"
grid=raw_sdf(source)
anchors=json.loads((GEOMETRY/"analytic-route-anchors.json").read_text(encoding="utf8"))
interior=lambda p:1000*trilinear(grid,scale(p))
reference={
 "vaginal-distal":[0,-90,-14],
 "vaginal-proximal":[0,-40,-12.3],
 "external-os":[0,-25,-10.2],
 "internal-os":[0,-7,-5.5],
 "endometrial-fundal":[0,35,46.1],
 "left-lateral-fornix":[13,-25,-9],"right-lateral-fornix":[-13,-25,-9],
 "left-ovarian-stroma":[81.8,0,20],"right-ovarian-stroma":[-79.4,-2,21.6],
}
def angle(a,b):
    return degrees(atan2(b[2]-a[2],b[1]-a[1]))
va=angle(reference["vaginal-distal"],reference["vaginal-proximal"])
ce=angle(reference["external-os"],reference["internal-os"])
ut=angle(reference["internal-os"],reference["endometrial-fundal"])
signs={k:dict(pointMm=v,signedDistanceMm=interior(v)) for k,v in reference.items()}
assert all(signs[k]["signedDistanceMm"]<0 for k in ("left-ovarian-stroma","right-ovarian-stroma"))
fornices={}
for key,z in (("posterior", -17),("anterior", 1)):
    full=[y/10 for y in range(-325,-128) if interior([0,y/10,z])>0.2]
    fornices[key]=dict(probeZMm=z,cranialPatencyLimitMm=max(full) if full else None)
tubes={}
for name,steps in anchors["courses"].items():
    groups={key:[steps[i][0:3] for i in indexes] for key,indexes in
       (("interstitial",(0,1,2)),("isthmus",(2,3,4)),("ampulla",(4,5,6,7,8)),("infundibulum",(8,9,10,11)))}
    tubes[name]={k:sum(dist(a,b) for a,b in zip(v,v[1:])) for k,v in groups.items()}
write(RUN/"anatomic-landmark-qualification.json",source=claim(source),registeredLandmarks=signs,
      authoredCentreLineAnglesDegrees=dict(vaginalAxis=va,cervixAxis=ce,corpusAxis=ut,
                                            anteversionRelativeToVagina=ce-va,anteflexionRelativeToCervix=ut-ce),
      fornixProbeLimits=fornices,tubalCentreLineSegmentLengthsMm=tubes,
      ovarianScope="Intact modeled ovarian stroma with capsular/subcapsular surface relief. No invented follicle lumina.")
