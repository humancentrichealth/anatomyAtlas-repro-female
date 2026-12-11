# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Wave71 final closed native handoff and model validation using the pinned binary."""
from author import ROOT,RUN,PROD,STEM,ASSET,JOB,PRODUCER,SCOPES,NAMES,PLANES,UTERINE,TUBAL,base,claim,write,RIGHTS,LICENSE,URI
from semantics import STRATA
from route_verify import mesh
from pathlib import Path
import json
import os
import subprocess
import sys

HERE=ROOT/"canonical"
EX=HERE/"export"
D=Path("C:/github/anatomy/working/medical-atlas/production-wave-74-dispatch")
sys.path.insert(0,str(D))
from release_native import native_leaf,verify_bundle
from release_sections import examine
MOTION=("posterior-suspension-minus","anterior-suspension-plus")
PROOFS=("native-route-verification.json","native-section-qualification.json","anatomic-landmark-qualification.json","registered-local-route-verification.json","native-motion-geometry-replay.json","native-cap-plane-search.json","whole-right-signed-detour-control.json","tubal-local-overlap-verification.json")

def make():
    sources=[]
    def retain(name,p,kind=None):
        assert p.is_file(),p
        sources.append((name,kind or p.suffix[1:],p))
    for kind in SCOPES:
        for ext in ("10d","sdfb"):
            name=NAMES[kind]+"."+ext
            retain(name,RUN/"fields"/kind/"export"/name)
        retain(f"authoring/{kind}.vibe",RUN/"fields"/kind/"source.vibe","vibe")
    for kind in ("route-ostia-left","route-ostia-right","route-distal-left","route-distal-right","route-cervix"):
        directory=RUN/"fields"/kind/"export"
        if directory.is_dir():
            for ext in ("10d","sdfb"):
                retain(f"route/{kind}.{ext}",directory/(kind+"."+ext))
    for name in PLANES:
        s=f"sections/{name}.json"
        retain(s,RUN/"sections/export"/s)
    for name in MOTION:
        resource=next((RUN/"motion-final"/name).glob("*.10d"))
        retain("motion/"+resource.name,resource)
    retain("evidence/suspension-motion-receipt.json",RUN/"motion-final/suspension-motion-receipt.json")
    for n in PROOFS:
        retain("evidence/"+n,RUN/n)
    retain("authoring/registered-sections.vibe",RUN/"sections/source.vibe","vibe")
    retain("authoring/analytic-profile.mjs",ROOT/"geometry.mjs","text")
    for n in ("element.q42",STEM+".q42","element.n3","element.shacl.ttl","element.shex","rules.n3","manifest.q42.yaml"):
        retain(n,HERE/"semantics"/n,"q42" if n.endswith(".q42") else "text")
    bindings=[(f"retained-{i}",kind,p) for i,(_,kind,p) in enumerate(sources)]
    rows=[f'{{key:"{n}",kind:"{kind}",input:"{binding}"}}' for (n,kind,_),(binding,_,_) in zip(sources,bindings)]
    source="\n".join([f"// {RIGHTS}\n// {LICENSE} {URI}",'requires [capability("capability.invoke")];',
                     "let mut asset={files:[",",\n".join(rows),"]};",""])
    base.execute_vibe(HERE,source,STEM+".hmc",bindings)
    canonical=HERE/(STEM+".hmc")
    strict=HERE/"strict"/canonical.name
    strict.parent.mkdir(exist_ok=True)
    if not strict.exists():
        base.native(["produce","--reopen",canonical,"--out",strict,"--export-dir",strict.parent/"export"],HERE/"reopen.log")
    assert claim(strict)["sha256"]==claim(canonical)["sha256"]
    visual=HERE/"preview"
    if not (visual/"review-receipt.json").exists():
        base.native(["preview","--asset",EX/(STEM+".10d"),"--out",visual,"--hmc",canonical,
                     "--asset-key","outputs/"+STEM+".10d"],HERE/"preview.log")
    result=base.native(["verify-outputs",EX],HERE/"verify.log")
    assert json.loads(result.stdout)["overall_technical_status"]=="pass"

def validate():
    source=EX/(STEM+".10d")
    data=source.read_bytes()
    native=native_leaf(source)
    joints=native["joints"]
    points,faces=mesh(source)
    strata={k:v for k,v in STRATA.items() if k!="L6QuantumPhysics"}
    reference=[dict(source_id=ASSET,kind="q42_assertion")]
    def evidence(name,value,basis="Derived",unit=""):
        return dict(name=name,value=value,claim_basis=basis,
            **({"references":reference} if basis!="Unknown" else {}),
            **({"qudt_unit":"http://qudt.org/vocab/unit/"+unit} if unit else {}))
    fields=[
       evidence("height_or_length_m",max(p[1] for p in points)-min(p[1] for p in points),unit="M"),
       evidence("body_mass_kg",dict(status="unknown",reason="No measured donor mass."),"Unknown","KiloGM"),
       evidence("cortical_bmd_g_cm3",dict(status="inapplicable",reason="Soft tissue fixture without bone."),"Described","GM-PER-CentiM3"),
       evidence("kinematic_solver_regime",dict(encoded=0,joints=joints)),
       evidence("joint_swing_twist_limits",dict(bodySuspensionLimit=.16,cervixLimit=.12),"ModelAssumption","RAD"),
       evidence("musculotendon_actuation_pathways",dict(status="inapplicable",reason="Passive uterotubal suspension only."),"Described"),
       evidence("multiscale_strata_l0_l6",strata),
    ]
    sem=HERE/"semantics"
    paths=(sem/"element.n3",sem/"element.shacl.ttl",sem/"manifest.q42.yaml")
    write(HERE/"model-parameter-ledger.json",subjectClass="HumanAnatomy",fields=fields,bindings=[claim(x) for x in (source,*paths)])
    args=dict(subject_class="HumanAnatomy",asset_10d_path=str(source),fields=fields,
              data_ttl=paths[0].read_text(encoding="utf8"),shapes_ttl=paths[1].read_text(encoding="utf8"))
    messages=[
      dict(jsonrpc="2.0",id=1,method="initialize",params=dict(protocolVersion="2025-03-26",capabilities={},clientInfo=dict(name="w74-p6",version="1"))),
      dict(jsonrpc="2.0",method="notifications/initialized"),
      dict(jsonrpc="2.0",id=2,method="tools/call",params=dict(name="synth_validate_model",arguments=args)),
    ]
    assert base.sha(base.SYNTH)==base.SYNTH_SHA
    output=subprocess.run([str(base.SYNTH),"mcp"],cwd=ROOT,
      env=dict(os.environ,SYNTH_INPUT_ROOT=r"C:\github",SYNTH_OUTPUT_ROOT=str(ROOT)),
      input="\n".join(map(json.dumps,messages))+"\n",capture_output=True,encoding="utf8",timeout=180,check=True)
    response=next(x["result"] for line in output.stdout.splitlines() if line.startswith("{") if (x:=json.loads(line)).get("id")==2)
    result=response.get("structuredContent") or json.loads(response["content"][0]["text"])
    write(HERE/"native-model-validation.json",parameterLedger=claim(HERE/"model-parameter-ledger.json"),nativeValidation=result)
    assert result["status"]=="pass" and result["populated_required"]==7,result

def deliver():
    hmc=HERE/(STEM+".hmc")
    strict=HERE/"strict"/hmc.name
    files={k:claim(v) for k,v in dict(leaf=EX/(STEM+".10d"),field=EX/(STEM+".sdfb"),bundle=hmc,
                 elementVault=EX/"element.q42",structureVault=EX/(STEM+".q42")).items()}
    leaf=EX/(STEM+".10d")
    assert all(x.encode() in leaf.read_bytes() for x in (UTERINE,TUBAL))
    native=native_leaf(leaf)
    assert native["triangles"]>=5500 and native["innerSdfbSha256"]==files["field"]["sha256"]
    mb=verify_bundle(hmc,STEM,files)
    sections=examine(hmc)
    active={x["member"]:x for x in sections if x["member"].startswith("outputs/sections/")}
    assert all(x["wallTriangles"]>=200 and x["sourceMember"] for x in active.values())
    views={key:claim(HERE/"preview"/(name+"-view-assumed.png")) for key,name in
            (("front","front"),("side","side"),("threeQuarter","three-quarter"))}
    visual=claim(HERE/"preview/review-receipt.json")
    assert files["leaf"]["sha256"] in Path(visual["path"]).read_text(encoding="utf8")
    assert files["bundle"]["sha256"]==claim(strict)["sha256"]
    evidence=[claim(HERE/x) for x in ("native-model-validation.json","model-parameter-ledger.json")]
    evidence.extend(claim(RUN/x) for x in PROOFS)
    evidence.extend([visual,claim(RUN/"motion-final/suspension-motion-receipt.json")])
    scope="Adult female internal reproductive tract in illustrative anteversion and anteflexion, including cervix, vagina and fornices, bilateral four-segment uterine tubes and fimbrial ports, intact ovaries with follicular relief, and paired mesometrium, mesosalpinx and mesovarium support."
    limits="Illustrative geometry, mild teaching luminal distension and passive support poses. Donor registration, cyclic adult changes, individual ovarian follicle volume, fertility, ciliary transport, vessel/nerve branches, material-specific microstructure, clinical clearance and visitor deployment remain open. The whole 56 field does not resolve a continuous positive right isthmic path. The right route is verified on the physical whole mesh and two overlapping same-frame native 48 fields."
    selection=ROOT/"selection.json"
    write(selection,job=JOB,assetId=ASSET,producer=PRODUCER,scope=scope,openScope=limits,mode="repaired",packageRoot=str(ROOT),
          files=files,threeViews=views,strictHmc=claim(strict),reviewEvidence=evidence)
    flat={i["path"]:i for i in [*files.values(),*views.values(),*evidence,claim(selection),claim(strict)]}
    extras=[RUN/"quantized-route-rehearsal.json",ROOT/"geometry-b/analytic-route-anchors.json",*ROOT.glob("*.py"),*ROOT.glob("*.mjs"),*EX.rglob("*"),*(HERE/"semantics").glob("*"),HERE/"source.vibe",HERE/"produce.log",HERE/"reopen.log",HERE/"verify.log"]
    for path in extras:
        if path.is_file():
            row=claim(path)
            flat[row["path"]]=row
    q=json.loads((RUN/"native-section-qualification.json").read_text())
    write(ROOT/"producer-handoff.json",job=JOB,assetId=ASSET,producer=PRODUCER,candidateRun="canonical",
          memberKey=f"outputs/{STEM}.10d",scope=scope,openScope=limits,canonicalFiles=files,
          threeViews=views,strictHmc=claim(strict),reopenMatch=True,selection=claim(selection),
          nativeLeaf=native,nativeBundle=mb,sections=active,targetQualifications=q,artifacts=list(flat.values()))

if __name__=="__main__":
    {"make":make,"validate":validate,"deliver":deliver}[sys.argv[1]]()





