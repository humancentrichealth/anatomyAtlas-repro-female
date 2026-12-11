# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from route_verify import mesh
from motion import offset
from author import RUN,claim,write

source=next((RUN/"source/whole").glob("*.10d"))
position,faces=mesh(source)
poses={}
for name,amplitude in (("posterior-suspension-minus",-.003),("anterior-suspension-plus",.003)):
    target=next((RUN/"motion-final"/name).glob("*.10d"))
    points,topology=mesh(target)
    assert len(points)==len(position) and topology==faces
    model=[offset(*a[:2],amplitude) for a in position]
    miss=max(abs((b[2]-a[2])-d) for a,b,d in zip(position,points,model))
    xy=max(max(abs(x-y) for x,y in zip(a[:2],b[:2])) for a,b in zip(position,points))
    assert miss<.000005 and xy<.000003
    poses[name]={"source":claim(target),"triangleOrderUnchanged":True,"vertexCount":len(points),
    "maximumAPModelErrorMm":1000*miss,"maximumXYDisplacementMm":1000*xy,
    "observedMaximumAPDisplacementMm":1000*max(abs(b[2]-a[2]) for a,b in zip(position,points)),
    "observedMaximumFixedAnchorDisplacementMm":1000*max(abs(b[2]-a[2]) for a,b,d in zip(position,points,model) if d==0)}
write(RUN/"native-motion-geometry-replay.json",baseline=claim(source),poses=poses,
    scope="Actual sealed native geometry in two passive uterotubal suspension poses. Inverse displacement is analytic, and measured native quantization error is retained.")
