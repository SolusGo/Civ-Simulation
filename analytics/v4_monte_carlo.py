"""Seed sweeps, Wilson intervals and directed conquest counts."""
import argparse
import csv
import json
import math
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from engine.v4.simulation import Game,load,DEFAULT_CONFIG,DEFAULT_ROSTER

def run_one(args):
    roster,cfg,seed=args
    return Game(roster,cfg,seed,record=False).run()

def wilson(k,n):
    if not n:return [0,0]
    z=1.96;p=k/n;den=1+z*z/n
    center=(p+z*z/(2*n))/den
    delta=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,center-delta),min(1,center+delta)]

def summarize(results,roster):
    n=len(results);wins=Counter();methods=Counter();ranks=defaultdict(list);survival=Counter();matchups=Counter();turns=[];activation=defaultdict(Counter)
    for r in results:
        w=r["winner"]
        if w:wins[w["id"]]+=1;methods[w["method"]]+=1
        else:methods["No winner"]+=1
        turns.append(r["endturn"])
        for rank,c in enumerate(sorted(r["final"]["standings"],key=lambda q:(-q["score"],q["id"])),1):
            ranks[c["id"]].append(rank);survival[c["id"]]+=int(c["alive"])
        for a,b,count in r["matchups"]:matchups[(a,b)]+=count
        for i,state in enumerate(r["ability_state"]):
            for key,value in state.items():
                if isinstance(value,(int,float)):activation[i][key]+=value
    return {"runs":n,"victory_distribution":dict(methods),"mean_end_turn":sum(turns)/max(1,n),
            "civilizations":[{"name":p["name"],"wins":wins[i],"win_rate":wins[i]/n,"interval_95":wilson(wins[i],n),"mean_rank":sum(ranks[i])/n,"survival_rate":survival[i]/n,"mean_ability_counters":{k:v/n for k,v in activation[i].items()}} for i,p in enumerate(roster)],
            "directed_city_conquests":[{"attacker":roster[a]["name"],"defender":roster[b]["name"],"count":v} for (a,b),v in matchups.most_common()]}
def main():
    p=argparse.ArgumentParser();p.add_argument("--runs",type=int,default=10);p.add_argument("--seed",type=int,default=20261130087)
    p.add_argument("--workers",type=int,default=1);p.add_argument("--roster",type=Path,default=DEFAULT_ROSTER);p.add_argument("--config",type=Path,default=DEFAULT_CONFIG);p.add_argument("--out",type=Path,default=Path("output/v4/monte_carlo.json"))
    a=p.parse_args()
    if a.runs<1 or a.workers<1:p.error("positive runs and workers required")
    roster=load(a.roster);cfg=load(a.config);jobs=[(roster,cfg,a.seed+i) for i in range(a.runs)]
    if a.workers==1:results=list(map(run_one,jobs))
    else:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:results=list(ex.map(run_one,jobs))
    report=summarize(results,roster);report["seeds"]=[a.seed,a.seed+a.runs-1];report["settings"]=cfg
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report["victory_distribution"]))
if __name__=="__main__":main()
