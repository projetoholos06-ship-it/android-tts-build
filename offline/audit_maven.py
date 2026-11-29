import json,re,urllib.request
from pathlib import Path
coords=set()
for line in Path("dependencies-release.txt").read_text().splitlines():
    m=re.search(r"(?:\+---|\\---) ([\w.\-]+):([\w.\-]+):([^\s]+)(?: -> ([^\s]+))?",line)
    if not m: continue
    g,a,v,resolved=m.groups()
    v=resolved or v
    if re.fullmatch(r"[0-9][\w.\-+]*",v): coords.add((g+":"+a,v))
assert coords, "No resolved Maven coordinates"
report=[]
for name,version in sorted(coords):
    body=json.dumps({"package":{"ecosystem":"Maven","name":name},"version":version}).encode()
    req=urllib.request.Request("https://api.osv.dev/v1/query",data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as response:
        result=json.load(response)
    report.append({"name":name,"version":version,"vulnerabilities":[v["id"] for v in result.get("vulns",[])]})
Path("osv-report.json").write_text(json.dumps(report,indent=2))
