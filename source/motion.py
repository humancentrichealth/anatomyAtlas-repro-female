# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Registered AP suspension perturbation for the uterine body and medial tubes."""
from math import sqrt
from author import RUN,ASSET,GEOMETRY,RIGHTS,LICENSE,URI,claim,base,write

def smooth(x):
    t=max(0,min(1,x))
    return t*t*(3-2*t)

def offset(x,y,amplitude):
    cranial=smooth((y+.015)/.054)
    lateral=1-smooth((abs(x)-.027)/.05)
    return amplitude*cranial*lateral

def run():
    directory=RUN/"motion-final"
    directory.mkdir(parents=True,exist_ok=True)
    source=GEOMETRY.parent/"geometry-reduced"/"whole.obj"
    s=source.read_text(encoding="utf8").splitlines()
    poses={}
    for name, amplitude in (("posterior-suspension-minus",-.003),("anterior-suspension-plus",.003)):
        obj=directory/(name+".obj")
        target=directory/name
        changes=[]
        if not obj.exists():
            with obj.open("x",encoding="utf8",newline="\n") as f:
                for line in s:
                    if line.startswith("v "):
                        x,y,z=map(float,line.split()[1:])
                        delta=offset(x,y,amplitude)
                        f.write(f"v {x:.11g} {y:.11g} {z+delta:.11g}\n")
                        changes.append(delta)
                    else:
                        f.write(line+"\n")
        else:
            changes=[offset(*list(map(float,line.split()[1:]))[:2],amplitude) for line in s if line.startswith("v ")]
        if not target.exists():
            base.native(["convert-3d","--source",obj,"--out",target,"--license","CC-BY-NC-ND-4.0",
                "--uri",ASSET+"#"+name,"--creator","Timothy Charles Holborn",
                "--attribution",f"{RIGHTS}; {LICENSE} {URI}"],directory/(name+".log"))
        leaf=next(target.glob("*.10d"))
        poses[name]=dict(leaf=claim(leaf),authoringMesh=claim(obj),maximumAbsoluteApDisplacementMm=1000*max(map(abs,changes)),
                         fixedVertexCount=sum(x==0 for x in changes),amplitudeM=amplitude)
    assert poses["posterior-suspension-minus"]["fixedVertexCount"]>0
    write(directory/"suspension-motion-receipt.json",source=claim(source),poses=poses,
          law="(x,y,z)→(x,y,z+amplitude×smooth(cranial)×smooth(lateral)); invert by subtracting the identical displacement.",
          deformationJacobianDeterminant=1.0,measuredDegreesOfFreedom="Passive sagittal displacement of uterus and medial tubal constraints; caudal vagina and lateral ovary anchors fixed.",
          scope="Native discrete elastic-preview witnesses. No clinical tissue force, menstrual-phase dynamics, oocyte transfer or contractile calibration.")

if __name__=="__main__":
    run()

