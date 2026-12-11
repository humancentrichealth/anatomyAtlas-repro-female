# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Native producer derived from Wave59 Template B and Wave70 split-source assembly."""
from pathlib import Path
from mesh import ROOT,PROD,GEOMETRY,NOTICE,RIGHTS,LICENSE,URI,write
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import importlib.util
import json
import sys

GOLDEN=PROD/"anatomy-wave59/dig-enteric-wall-r2/author.py"
W68=PROD/"anatomy-wave68/rt-actions-vibescript-r2/author.py"
spec=importlib.util.spec_from_file_location("wave68_reproductive_native",W68)
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.HERE=ROOT
invoke=base.invoke
RUN=ROOT/"native-a"

JOB="REPRO-FEMALE"
PRODUCER="w74-p6-repro-female-uterus-tubes-ovaries"
ASSET="urn:qualia:anatomy:medical-atlas:reproductive:adult-reference:female-uterus-cervix-vaginal-fornices-bilateral-fallopian-tubes-fimbriae-and-ovaries-broad-ligament-skl2:r2"
STEM=ASSET.split(":")[-2]
UTERINE=ASSET+"#uterine-endometrial-endocervical-vaginal-lumen"
TUBAL=ASSET+"#bilateral-fallopian-ampullary-tubal-lumen"
WALL=ASSET+"#uterotubal-tissue"
NEUTRAL=ASSET+"#technical-exterior"
SCOPES=("whole","uterine","tube-left","tube-right","route-vaginal")
NAMES={"whole":STEM,"uterine":"registered-uterocervicovaginal-tract",
       "tube-left":"registered-left-ampullary-wall","tube-right":"registered-right-ampullary-wall","route-vaginal":"registered-vaginal-canal-wall"}
PLANES={
"coronal-uterus-fallopian-tubes-ovaries":("whole",[0,0,1,-.026]),
"midsagittal-uterocervical-vaginal-fornix":("whole",[1,0,0,0]),
"axial-uterine-fundus-tubal-ostia":("whole",[0,1,0,-.027]),
"offset-axial-endometrial-lumen-body":("uterine",[0,1,0,-.0205]),
"offset-axial-endocervical-lumen":("uterine",[0,1,0,.009]),
"offset-axial-vaginal-lumen":("route-vaginal",[0,1,0,.061]),
"offset-sagittal-left-ampullary-cross-section":("tube-left",[1,0,0,-.065]),
"offset-sagittal-right-ampullary-cross-section":("tube-right",[1,0,0,.06355]),
}
JOINTS=[
    (ASSET,None,(0,-.019,-.008),0,.086),
    (ASSET+"#uterine-body-anteflexion",0,(0,.003,.002),.16,.049),
    (ASSET+"#cervix-anteversion",0,(0,-.023,-.009),.12,.025),
    (ASSET+"#left-mesometrium-suspension",1,(.032,.009,.028),.09,.044),
    (ASSET+"#right-mesometrium-suspension",1,(-.032,.009,.028),.09,.044),
    (ASSET+"#left-mesosalpinx-suspension",3,(.048,.024,.037),.14,.053),
    (ASSET+"#right-mesosalpinx-suspension",4,(-.047,.022,.039),.14,.052),
    (ASSET+"#left-ovary-mesovarium",3,(.082,.001,.020),.07,.030),
    (ASSET+"#right-ovary-mesovarium",4,(-.079,-.002,.022),.07,.030),
    (UTERINE,1,(0,.02,.027),0,.119),
    (TUBAL,1,(.064,.027,.039),0,.077),
    (ASSET+"#upper-vaginal-fornix",2,(0,-.025,-.012),.09,.068),
]

def claim(path):
    p=Path(path)
    value=str(p) if len(str(p))<260 else "\\\\?\\"+str(p)
    return {"path":value,"sha256":sha256(Path(value).read_bytes()).hexdigest()}

def joints(rows):
    result=[]
    for iri,parent,point,limit,length in rows:
        link=f"parent:{parent}," if parent is not None else ""
        result.append(f'{{iri:"{iri}",{link}swing_twist_rad:[{limit},{limit},{-limit},{limit}],'
                      f'bone_length_m:{length},epistemic_tier:6,observation_method:0,confidence_q8:170}}')
    return "["+",".join(result)+"]"

def convert(kind):
    d=RUN/"source"/kind
    d.parent.mkdir(parents=True,exist_ok=True)
    p=(ROOT/"geometry-cervix" if kind=="route-cervix" else ROOT/"geometry-routes-good" if kind.startswith("route-") else ROOT/"geometry-reduced" if kind in ("whole","uterine") else ROOT/"geometry-tubal" if kind.startswith("tube-") else GEOMETRY)/(kind+".obj")
    if not d.exists():
        base.native(["convert-3d","--source",p,"--out",d,"--license","CC-BY-NC-ND-4.0",
                     "--uri",ASSET+"#"+kind+"-registered-geometry","--creator","Timothy Charles Holborn",
                     "--attribution",f"{RIGHTS}; {LICENSE} {URI}"],d.parent/(kind+".log"))
    return next(d.glob("*.10d"))

def field(kind):
    surface=convert(kind)
    rows=[NOTICE.replace("# ","// "), 'requires [capability("capability.invoke")];']
    ring=[[-.001,0,-.001],[.001,0,-.001],[.001,0,.001],[-.001,0,.001]]
    rows.append(base.loft("anchor_mesh",[ring,[[x,.003,z] for x,_,z in ring]],caps=True,samples=2))
    reader=ASSET+"#"+kind+"-registered-geometry"
    rows.append(invoke("anchor","manifold.compile_10d",f'{{mesh:anchor_mesh,entity_iri:"{reader}"}}'))
    rows.append(invoke("reader","kinetics.compile_skl2_rig",f'{{source:anchor,joints:{joints([(reader,None,(0,0,0),0,.018)])}}}'))
    rows.append(invoke("native_mesh","kinetics.bind_skin_and_morphs",f'''{{
          source:"native-surface",rig:reader.rig,
          binds:[{{iri:"{reader}",world_position_m:[0,0,0],world_rotor_wxyz:[1,0,0,0]}}],
          actor_group_iri:"{reader}",context_iri:"{ASSET}",method:"envelope",falloff_m:0.1}}'''))
    entity=ASSET if kind=="whole" else ASSET+"#"+NAMES.get(kind,kind)
    resolution=56 if kind=="whole" else 48
    name=NAMES.get(kind,kind)
    lumen=UTERINE if kind in ("uterine","route-vaginal") else NEUTRAL if kind=="whole" or kind.startswith("route-") else TUBAL
    rows.append(invoke("sealed","manifold.seal_sdf_brick_10d",f'''{{
        mesh:native_mesh.mesh,entity_iri:"{entity}",wall_iri:"{WALL}",lumen_iri:"{lumen}",
        resolution:{resolution},padding:0.003,narrow_band_voxels:4.0}}'''))
    outputs={name+".10d":"sealed.asset",name+".sdfb":"sealed.field"}
    if kind=="whole":
        rows.append(invoke("rigged","kinetics.compile_skl2_rig",f'{{source:sealed.asset,joints:{joints(JOINTS)}}}'))
        outputs[name+".10d"]="rigged.container_10d"
    base.execute_vibe(RUN/"fields"/kind,base.source(rows,outputs),"fields.hmc",[("native-surface","10d",surface)])

def sections():
    d=RUN/"sections"
    rows=[NOTICE.replace("# ","// "), 'requires [capability("capability.invoke")];']
    inputs=[(kind,"10d",RUN/"fields"/kind/"export"/(NAMES[kind]+".10d")) for kind in SCOPES]
    output={}
    for i,(name,(kind,plane)) in enumerate(PLANES.items()):
        k=f"cut_{i}"
        rows.append(invoke(k,"manifold.configure_interactive_cutaway",f'{{source:"{kind}",plane_abcd:{json.dumps(plane)}}}'))
        output["sections/"+name+".json"]=k+".descriptor"
    base.execute_vibe(d,base.source(rows,output),"sections.hmc",inputs)

if __name__=="__main__":
    action,*args=sys.argv[1:]
    if action=="sections": sections()
    else:
        method={"convert":convert,"field":field}[action]
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(method,args or SCOPES))

