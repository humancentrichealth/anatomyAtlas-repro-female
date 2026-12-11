# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Wave59 Template B signed-tract and Wave70 native tetrahedral extraction adaptation."""
from pathlib import Path
from collections import Counter, defaultdict
from array import array
from types import SimpleNamespace
import json
import struct
import ast
import sys

ROOT=Path(__file__).resolve().parent
PROD=ROOT.parent.parent
GEOMETRY=ROOT/"geometry-b"
RIGHTS="Copyright (c) 2026 Timothy Charles Holborn"
LICENSE="CC BY-NC-ND 4.0"
URI="https://creativecommons.org/licenses/by-nc-nd/4.0/"
NOTICE=f"# {RIGHTS}\n# {LICENSE} {URI}\n"
W70=PROD/"anatomy-wave70/resp-conducting-airway-r2/author.py"

def write(path,**row):
    path.write_text(json.dumps(dict(copyright=RIGHTS,license=LICENSE,licenseUrl=URI,**row),indent=2)+"\n",encoding="utf8")

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def extract(scope):
    folder=ROOT/"geometry-cervix" if scope=="route-cervix" else ROOT/"geometry-routes-good" if scope.startswith("route-") else GEOMETRY
    path=folder/(scope+".sdf")
    output=folder/(scope+".obj")
    if output.exists(): return
    full=W70.read_text(encoding="utf-8-sig")
    code=ast.parse(full)
    tetra=next(n for n in code.body if isinstance(n,ast.FunctionDef) and n.name=="extract_tetra")
    text=ast.get_source_segment(full,tetra)
    start=text.index("    assert sizes[0]")
    end=text.index("    remap",start)
    text=text[:start]+"""    assert sizes[0]>400 and len(vertex)<195000,sizes
    keep=set().union(*(component for component in components if len(component)>=48))
"""+text[end:]
    text=text.replace("Retained connected conducting airway tissue. Any tiny disconnected field artefact is omitted.",
                      "Retained registered reproductive anatomy components; sub-48 sample islands excluded.")
    # Freudenthal division preserves crossing indices across every neighboring cube.
    corners=((0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1))
    tet=((0,5,1,6),(0,1,2,6),(0,2,3,6),(0,3,7,6),(0,7,4,6),(0,4,5,6))
    toolbox=SimpleNamespace(dot=dot,cross=cross,sub=sub,save=lambda p,v:write(p,**v))
    namespace=dict(struct=struct,array=array,CORNERS=corners,field=SimpleNamespace(TETS=tet),
                   base=toolbox,NOTICE=NOTICE)
    exec(compile(text,str(W70),"exec"),namespace)
    namespace["extract_tetra"](path,output)

if __name__=="__main__":
    for scope in sys.argv[1:]:
        extract(scope)

