# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from author import ROOT,ASSET,STEM,JOB,UTERINE,TUBAL,WALL,PLANES,JOINTS,RIGHTS,LICENSE,URI,base
from pathlib import Path
import json

NS="https://schema.qualiadb.org/medical-atlas#"
HERE=ROOT/"canonical"
HEADER=f"# {RIGHTS}\n# {LICENSE} {URI}\n"
STRATA={
 "L0":"Registered metric signed field and measured route clearances",
 "L1":"Uterotubal suspension SKL2 with pelvis, body, cervix and matched lateral anchors",
 "L2":"Broad ligament paired flexible supports and uterovaginal deformation witness",
 "L3":"Molecular compartment kinetics outside this geometric scope",
 "L4":"Myometrium and mucosal boundaries, closed ovarian stroma and follicular relief",
 "L5":"Ecology outside the local anatomical scope",
 "L6":"L6QuantumPhysics",
 "L6QuantumPhysics":"No quantum-scale geometry claimed",
}
PARTS={
"uterus":["fundus","body","isthmus","cervix"],
"cervix":["internal-os","endocervical-canal","external-os","ectocervical-portio"],
"vagina":["posterior-fornix","anterior-fornix","left-lateral-fornix","right-lateral-fornix","vaginal-canal","introitus"],
"left-uterine-tube":["left-interstitial-segment","left-isthmic-segment","left-ampulla","left-infundibulum","left-fimbriae","left-abdominal-ostium"],
"right-uterine-tube":["right-interstitial-segment","right-isthmic-segment","right-ampulla","right-infundibulum","right-fimbriae","right-abdominal-ostium"],
"left-ovary":["left-ovarian-stroma","left-follicular-surface-relief"],
"right-ovary":["right-ovarian-stroma","right-follicular-surface-relief"],
"left-broad-ligament":["left-mesometrium","left-mesosalpinx","left-mesovarium"],
"right-broad-ligament":["right-mesometrium","right-mesosalpinx","right-mesovarium"],
}
def build():
    d=HERE/"semantics"
    d.mkdir(parents=True,exist_ok=True)
    n3=HEADER+f'''@prefix atlas: <{NS}> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
<{ASSET}> a atlas:NativeAnatomicalReference ;
  rdfs:label "Adult female internal reproductive tract and bilateral uterotubal support" ;
  dct:creator "Timothy Charles Holborn" ;
  dct:rights "{RIGHTS}" ; dct:license <{URI}> ;
  atlas:job <urn:qualia:anatomy:medical-atlas:job:{JOB}> ;
  atlas:hasCavity <{UTERINE}>, <{TUBAL}> ;
  atlas:clinicalStatus "held-pending-qualified-review" .
<{ASSET}#uterus> atlas:ontologyCrossReference <http://purl.org/sig/ont/fma/fma17558>, <http://purl.obolibrary.org/obo/UBERON_0000995> .
<{ASSET}#uterus> atlas:orientation "anteverted cervix and anteflexed corpus in positive anterior Z" .
<{UTERINE}> a atlas:TeachingDistendedPhysiologicalLumen ;
  atlas:route "Endometrial cavity to internal os, endocervical canal, external os and vaginal canal" ;
  atlas:opensTo <{ASSET}#introitus> ;
  rdfs:comment "Teaching distension exposes natural luminal continuity. Natural variability and treatment applicability remain open." .
<{TUBAL}> a atlas:PairedFallopianLumen ;
  atlas:opensTo <{ASSET}#left-abdominal-ostium>, <{ASSET}#right-abdominal-ostium> ;
  atlas:continuousWith <{UTERINE}> ;
  rdfs:comment "Two independent physical branches. Each opens into the peritoneal cavity at the fimbrial os." .
<{ASSET}#left-ovary> atlas:compartmentOccupancy "intact-parenchyma-with-follicular-surface-relief" .
<{ASSET}#right-ovary> atlas:compartmentOccupancy "intact-parenchyma-with-follicular-surface-relief" .
<{ASSET}#uterus> dct:source <https://pubs.rsna.org/doi/10.1148/rg.250029> .
<{ASSET}#left-uterine-tube> dct:source <https://pmc.ncbi.nlm.nih.gov/articles/PMC4877350/> .
<{ASSET}#right-uterine-tube> dct:source <https://pmc.ncbi.nlm.nih.gov/articles/PMC4877350/> .
'''
    for part,children in PARTS.items():
        n3+=f'<{ASSET}> atlas:hasPart <{ASSET}#{part}> .\n'
        for ch in children:
            n3+=f'<{ASSET}#{part}> atlas:hasPart <{ASSET}#{ch}> .\n'
    for i,(iri,parent,point,limit,length) in enumerate(JOINTS):
        n3+=f'<{ASSET}> atlas:hasSkl2Joint <{iri}> .\n<{iri}> atlas:jointIndex {i} ; atlas:registeredAnchorM "{point}" ; atlas:teachingSuspensionLimitRad {limit} .\n'
    for name,(scope,plane) in PLANES.items():
        n3+=f'<{ASSET}> atlas:hasSection <{ASSET}#{name}> .\n'
        n3+=f'<{ASSET}#{name}> a atlas:NativeSection ; atlas:memberKey "outputs/sections/{name}.json" ; atlas:planeABCD "{plane}" .\n'
        if scope!="whole":
            n3+=f'<{ASSET}#{name}> atlas:sectionTarget <{UTERINE if scope in ("uterine","route-vaginal") else TUBAL}> .\n'
    (d/"element.n3").write_text(n3,encoding="utf8")
    (d/"element.shacl.ttl").write_text(HEADER+f'''@prefix atlas: <{NS}> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
atlas:UterotubalShape a sh:NodeShape ; sh:targetNode <{ASSET}> ;
  sh:property [ sh:path atlas:hasCavity ; sh:minCount 2 ; sh:maxCount 2 ] ;
  sh:property [ sh:path atlas:hasSection ; sh:minCount 3 ] .
''',encoding="utf8")
    (d/"element.shex").write_text(HEADER+f'''PREFIX atlas: <{NS}>
PREFIX dct: <http://purl.org/dc/terms/>
<Tract> {{ dct:license IRI ; atlas:hasPart IRI+ ; atlas:hasCavity IRI{{2}} ; atlas:hasSection IRI+ }}
''',encoding="utf8")
    (d/"rules.n3").write_text(HEADER+f'''@prefix atlas: <{NS}> .
{{ ?system atlas:hasPart ?part . ?part atlas:hasPart ?subpart . }} => {{ ?system atlas:includes ?subpart . }} .
''',encoding="utf8")
    yaml=HEADER+f'''schema: yaml-ld-q42/v2
assetId: "{ASSET}"
asset_id: "{ASSET}"
jobId: {JOB}
type: HumanAnatomy
qualityProfile: production16
status: engineering-candidate
asset:
  geometry: {STEM}.10d
  field: {STEM}.sdfb
  semantics: element.q42
frame:
  unit: metre
  axes: [left, cranial, anterior]
strata:
'''
    yaml+="".join(f"  {k}: {v}\n" for k,v in STRATA.items())
    yaml+=f"rights:\n  copyright: {RIGHTS}\n  license: {LICENSE}\n  licenseIri: {URI}\n"
    (d/"manifest.q42.yaml").write_text(yaml,encoding="utf8")
    for name in ("element.q42",STEM+".q42"):
        if not (d/name).exists():
            base.native(["compile","--source",d/"element.n3","--out",d/name,"--format","n3"],d/(name+".log"))
        for i,iri in enumerate((ASSET,UTERINE,TUBAL)):
            base.native(["sparql","--vault",d/name,"--query",f"SELECT ?p ?o WHERE {{ <{iri}> ?p ?o }} LIMIT 28"],d/(name+f"-{i}.log"))
    for scheme,iri in (("FMA","http://purl.org/sig/ont/fma/fma17558"),("uberon","http://purl.obolibrary.org/obo/UBERON_0000995")):
        vault=Path(f"C:/github/ontology/biomedical/{scheme}/{scheme.lower()}.q42")
        base.native(["sparql","--vault",vault,"--query",f"SELECT ?p ?o WHERE {{ <{iri}> ?p ?o }} LIMIT 12"],d/(scheme+"-uterus.log"))

if __name__=="__main__":
    build()

