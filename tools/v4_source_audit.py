"""Discover repositories and report source changes without auto-importing game rules.

Public GitHub API; optional GITHUB_TOKEN for rate limits/private access.
A source drift report is not an implementation audit or proof of playability.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

EXPECTED={
"CoolWackyCivs":18,"CoolWackyCivs2":22,"CoolWackyCivs3":26,"TheFinalWackyCivRepo":3,
"Freehold-of-Una-Court":9,"AzulBaronis":1,"GabrielBoulderingCiv":1,"GabrielTheColonyMind":1,
"Jetstar-civ":1,"Kadamba_Goa":1,"KidKiyotakaCiv":1,"TheCommonwealthofYesterdayCiv5Mod":1,
"TheFleshbornChorus":1,"PatreonBrowserTrent":1}
def api(path):
    headers={"Accept":"application/vnd.github+json","User-Agent":"Civ-Simulation-v4"}
    token=os.getenv("GITHUB_TOKEN")
    if token:headers["Authorization"]="Bearer "+token
    with urlopen(Request("https://api.github.com/"+path,headers=headers),timeout=25) as f:return json.load(f)
def audit(owner,previous):
    repositories=[]
    for page in range(1,101):
        batch=api(f"users/{owner}/repos?per_page=100&page={page}")
        repositories.extend(batch)
        if len(batch)<100:break
    found={r["name"]:r for r in repositories}
    rows=[]
    for name,count in EXPECTED.items():
        try:
            r=found.get(name) or api(f"repos/{owner}/{name}")
            branch=r["default_branch"]
            sha=api(f"repos/{owner}/{name}/commits/{branch}")["sha"]
            old=previous.get(name,{}).get("commit")
            rows.append({"repo":name,"commit":sha,"expected_civilizations":count,"status":"new baseline" if not old else "changed" if old!=sha else "unchanged","url":r["html_url"]})
        except (HTTPError,URLError,KeyError) as e:
            rows.append({"repo":name,"expected_civilizations":count,"status":"unavailable","error":str(e)})
    # Candidates require human review. Do not silently add template/idea repositories.
    candidates=[{"name":r["name"],"description":r.get("description"),"url":r["html_url"]} for r in repositories
        if r["name"] not in EXPECTED and any(term in (r["name"]+" "+(r.get("description") or "")).lower() for term in ("civ","civilization","trent","colony"))]
    return {"repositories":rows,"discovery_candidates":candidates,"expected_count":sum(EXPECTED.values()),"complete":all(r["status"]!="unavailable" for r in rows)}
def main():
    p=argparse.ArgumentParser();p.add_argument("--owner",default="SolusGo");p.add_argument("--previous",type=Path);p.add_argument("--out",type=Path,default=Path("output/v4/source_audit.json"));a=p.parse_args()
    previous={r["repo"]:r for r in json.loads(a.previous.read_text())["repositories"]} if a.previous else {}
    report=audit(a.owner,previous);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2));print(json.dumps({"complete":report["complete"],"changed":sum(r["status"]=="changed" for r in report["repositories"])}))
if __name__=="__main__":main()
