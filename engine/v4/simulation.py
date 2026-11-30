"""Run with python -m engine.v4.simulation. Strategic approximation only."""
import argparse
import csv
import hashlib
import json
import math
import random
from pathlib import Path
from collections import Counter
from .models import City, Civ, Formation
from .worldgen import world, distance
from .abilities import (CITY_RULES,HEROES,RESTRICT_FOUND,RESTRICT_KEEP,
    tick,combat_factor,on_capture,on_battle)
from .economy import step
from .fidelity import formation_power
from . import fidelity_wave2 as wave2
from . import fidelity_wave3 as wave3
from . import fidelity_wave4 as wave4
from . import fidelity_wave5 as wave5
from .victories import capital_target, vote_target, domination_eligible, progress, cultural_eligible, projected_eta

ROOT=Path(__file__).resolve().parents[2]
DEFAULT_ROSTER=ROOT/"config/roster87.json"
DEFAULT_CONFIG=ROOT/"config/v4_balance.json"
PATHS={"Science","Culture","Domination","Diplomacy"}
def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def validate(roster,cfg):
    if not 2<=len(roster)<=200:raise ValueError("supported roster size: 2-200")
    for key in ("name",):
        if len({p[key] for p in roster})!=len(roster):raise ValueError("duplicate "+key)
    for p in roster:
        if p["ability"] not in CITY_RULES or p["preferred"] not in PATHS:raise ValueError("unknown controller or victory")
        for k in ("military","science","culture","diplomacy","economy","expansion"):
            if not isinstance(p[k],(int,float)) or not math.isfinite(p[k]) or not .1<=p[k]<=3:raise ValueError("bad trait "+k)
    for k in ("snapshot_every","max_turn","war_interval","war_duration","diplomacy_vote_interval","map_area_per_civ","capital_reference","science_target","science_parts","domination_hold","culture_hold"):
        if cfg[k]<=0:raise ValueError("invalid config "+k)
    for k in ("capital_fraction","diplomacy_share","culture_influential","culture_popular"):
        if not 0<cfg[k]<=1:raise ValueError("invalid fraction "+k)

class Game:
    def __init__(self,roster,cfg,seed,record=True):
        validate(roster,cfg)
        self.cfg=cfg;self.seed=seed;self.rng=random.Random(seed);self.turn=0
        self.n=len(roster);self.record=record;self.events=[];self.snapshots=[]
        self.side,starts,self.citystates,self.terrain=world(self.n,cfg,self.rng)
        self.civs=[Civ(i,p,self.n,aim=p["preferred"]) for i,p in enumerate(roster)]
        self.cities=[];self.next_unit=0;self.wars={};self.peace={};self.razed={};self.winner=None
        self.influence=[[0.]*len(self.citystates) for c in self.civs]
        self.cs_owners=[-1]*len(self.citystates)
        self.matchups=Counter()
        for c,(x,y,terrain,quality) in zip(self.civs,starts):
            q=City(len(self.cities),c.id,c.id,x,y,terrain,quality,True)
            self.cities.append(q);c.cities.append(q)
            self.add_unit(c,q,"infantry",18*c.trait("military"),role="hero" if c.ability in HEROES else "")
            self.add_unit(c,q,"ranged",13*c.trait("military"))
            if c.ability=="t1":
                for role in ("Zeus","Oner","Faker","Gumayusi","Keria"):
                    self.add_unit(c,q,"infantry",13,role=role)
        self.total_votes=2*(self.n+len(self.citystates))
    def log(self,kind,message,ids=()):
        if self.record:self.events.append(dict(turn=self.turn,kind=kind,text=message,ids=list(ids)))
    def add_unit(self,c,q,kind,strength,role=""):
        u=Formation(self.next_unit,c.id,q.id,kind,strength,role=role,tier=c.era if not role else 0)
        wave3.init_unit(c,u)
        wave5.init_unit(c,u)
        self.next_unit+=1;c.army.append(u);return u
    def live(self):return [c for c in self.civs if c.alive]
    def enemies(self,i):return sorted(k[1] if k[0]==i else k[0] for k in self.wars if i in k)
    def at_war(self,i):return any(i in k for k in self.wars)
    def found(self,c,origin):
        if c.ability in RESTRICT_FOUND or c.gold<45 or len(c.cities)>=7:return False
        candidates=[]
        for _ in range(30):
            x=origin.x+self.rng.randint(-8,8);y=origin.y+self.rng.randint(-8,8)
            if not 0<=x<self.side or not 0<=y<self.side or self.terrain[y][x]=="water":continue
            gap=min(math.hypot(x-q.x,y-q.y) for q in self.cities)
            if gap<3 or min(math.hypot(x-a,y-b) for a,b in self.citystates)<3:continue
            candidates.append((gap,x,y))
        if not candidates:return False
        _,x,y=max(candidates)
        q=City(len(self.cities),c.id,c.id,x,y,self.terrain[y][x],self.rng.uniform(.88,1.12))
        self.cities.append(q);c.cities.append(q);c.gold-=45
        self.log("settlement",c.name+" founds a city",[c.id]);return True
    def credits(self):
        result=Counter(q.owner for q in self.cities if q.capital and not q.destroyed and q.owner>=0)
        for founder,owner in self.razed.items():
            if self.civs[owner].alive:result[owner]+=1
        return result
    def capture(self,a,b,q):
        b.cities.remove(q)
        b.state.get("forms",{}).pop(str(q.id),None)
        q.state={k:v for k,v in q.state.items() if k in ("commissioned","high_pop","academy_pop_paid")}
        wave2.victory(self,a,q=q)
        q.buildings.discard("courthouse")
        if a.ability in RESTRICT_KEEP:
            q.destroyed=True;q.owner=-1
            if q.capital:self.razed.setdefault(q.founder,a.id)
        else:
            q.owner=a.id;q.occupation=20;q.fort=60;q.population=max(1,q.population-1);q.queue=""
            a.cities.append(q)
        on_capture(self,a,q)
        wave3.on_capture(self,a,q,b.id)
        wave4.capture(self,a,q,b.id)
        self.log("capture",a.name+(" razes " if q.destroyed else " captures ")+b.name+(" founding capital" if q.capital else " city"),[a.id,b.id])
        self.matchups[(a.id,b.id)]+=1
        if not b.cities:self.eliminate(b)
    def eliminate(self,c):
        if not c.alive:return
        c.alive=False
        for q in list(c.cities):
            q.destroyed=True;q.owner=-1
        c.cities.clear()
        for u in list(c.army):
            if u.return_turn>=0 and self.civs[u.home_owner].alive:
                old=self.civs[u.home_owner];old.army.append(u);u.owner=old.id
                u.city=(old.capital() or old.cities[0]).id;u.return_turn=-1;u.home_owner=-1
        c.army.clear();c.votes=0;c.alliances=0
        for key in list(self.wars):
            if c.id in key:del self.wars[key]
        self.log("elimination",c.name+" is eliminated",[c.id])
    def recover(self,c):
        for u in list(c.army):
            if u.return_turn>=0 and (self.turn>=u.return_turn or u.home_owner not in self.enemies(c.id)):
                old=self.civs[u.home_owner]
                if old.alive:
                    c.army.remove(u);old.army.append(u);u.owner=old.id;u.city=(old.capital() or old.cities[0]).id;u.state.pop("potion_until",None)
                u.return_turn=-1;u.home_owner=-1
        for u in c.army:
            if not any(q.id==u.city for q in c.cities):u.city=c.cities[0].id
            u.supply=min(1.,u.supply+.035);u.hp=min(100.,u.hp+(1.7 if not self.at_war(c.id) else .45)+(5 if "apex" in u.promotions else 0)+(5 if u.kind=="armoured" and "regeneration" in c.state.get("nodes",[]) else 0))
            if c.ability=="indigo" and wave3.rank(u)==2 and u.hp<100:u.hp=min(100,u.hp+5)
            if not u.role and u.kind not in wave3.HULLS and u.tier<c.era and c.gold>=12:
                c.gold-=12;u.tier+=1;u.promotions.discard("wadi_sentinel");wave4.upgrade(c,u)
        upkeep=0 if c.ability=="fleshborn" else .025*len(c.army)*(1+c.era*.12)
        if c.gold<upkeep:
            for u in c.army:u.supply=max(.55,u.supply-.04)
        c.gold=max(0,c.gold-upkeep)
        c.fatigue=max(0,c.fatigue-.003)
    def fronts(self,a,b):
        return min(((distance(x,y),x.id,y.id,x,y) for x in a.cities for y in b.cities),key=lambda p:p[:3])
    def declare(self):
        if self.turn<self.cfg["war_start"] or self.turn%self.cfg["war_interval"]:return
        live=self.live()
        for a in live:
            if len(self.enemies(a.id))>=(3 if a.aim=="Domination" else 2) or a.fatigue>.7 or len(a.army)<2:continue
            candidates=[]
            for b in live:
                if a.id==b.id:continue
                key=tuple(sorted((a.id,b.id)))
                if key in self.wars or self.turn<self.peace.get(key,0):continue
                dist,_,_,_,_=self.fronts(a,b)
                if dist>max(18,self.side*.38):continue
                ratio=a.power()/max(1,b.power())
                danger=max(0,b.threat-.7)
                desire=ratio/(1+dist/25)+danger*2.5+(.4 if a.aim=="Domination" and b.capital() else 0)
                if (a.aim=="Domination" and ratio>1.05) or (danger>.12 and ratio>.70):
                    candidates.append((desire,b.id,b))
            if not candidates:continue
            _,_,b=max(candidates,key=lambda x:(x[0],-x[1]))
            if self.rng.random()>(.65 if a.aim=="Domination" else .17):continue
            key=tuple(sorted((a.id,b.id)))
            self.wars[key]={"attacker":a.id,"defender":b.id,"start":self.turn,"siege":0.,"target":-1}
            if a.ability=="jetstar":a.gold*=.95;a.state["delayed_departure_until"]=self.turn+5
            self.log("war",a.name+" declares war on "+b.name,[a.id,b.id])
    def peace_out(self,key):
        self.wars.pop(key,None);self.peace[key]=self.turn+self.cfg["war_cooldown"]
        self.log("peace",self.civs[key[0]].name+" and "+self.civs[key[1]].name+" make peace",key)
    def damage(self,c,units,amount):
        lost=0;hero_lost=False
        for u in units:
            u.hp-=amount*self.rng.uniform(.75,1.25)
            u.xp+=1.5;u.supply=max(.45,u.supply-.055)
            if u.hp<=0:
                c.army.remove(u);lost+=1;hero_lost|=u.role=="hero"
        if hero_lost:self.eliminate(c)
        return lost
    def fight(self):
        if self.turn%5:return
        committed=set()
        order=list(self.wars.items());self.rng.shuffle(order)
        for key,w in order:
            if key not in self.wars:continue
            a,b=self.civs[w["attacker"]],self.civs[w["defender"]]
            if not a.alive or not b.alive:continue
            if self.turn-w["start"]>=self.cfg["war_duration"] or a.fatigue>.9:
                self.peace_out(key);continue
            dist,_,_,origin,target=self.fronts(a,b)
            if w["target"]!=target.id:w["siege"]=0.;w["target"]=target.id
            attackers=sorted((u for u in a.army if self.turn>=u.immobilized_until and u.id not in committed),key=lambda u:(-u.power(),u.id))[:self.cfg.get("front_limit",8)]
            defenders=sorted((u for u in b.army if u.id not in committed),key=lambda u:(u.city!=target.id,-u.power(),u.id))[:self.cfg.get("front_limit",8)]
            if not attackers:continue
            committed.update(u.id for u in attackers+defenders)
            for u in attackers:u.city=origin.id
            for u in defenders:u.city=target.id
            ap=sum(formation_power(a,u,True,target,defenders,attackers)*wave2.unit_factor(self,a,u,True,target)*wave3.unit_factor(self,a,u,True,target,defenders)*wave4.unit_factor(self,a,u,True,target,defenders,attackers)*wave5.unit_factor(self,a,u,True,target,defenders,attackers) for u in attackers)*combat_factor(self,a,True)/(1+dist/50)
            dp=(sum(formation_power(b,u,False,target,attackers,defenders)*wave2.unit_factor(self,b,u,False,target)*wave3.unit_factor(self,b,u,False,target,attackers)*wave4.unit_factor(self,b,u,False,target,attackers,defenders)*wave5.unit_factor(self,b,u,False,target,attackers,defenders) for u in defenders)+target.population*2+(10 if "walls" in target.buildings else 0))*combat_factor(self,b,False)
            if b.ability=="jin" and "wallbastion" in target.buildings:dp+=10
            if b.ability=="white":dp+=(target.population*2+(10 if "walls" in target.buildings else 0))*(.0025*(target.state.get("defense_stacks",0)+b.state.get("foreign_city_losses",0)))
            if b.ability=="children" and self.turn<b.state.get("protection_until",0):dp+=(target.population*2+(10 if "walls" in target.buildings else 0))*.2
            if any(u.role=="Faker" for u in attackers):dp*=.9
            if any(u.role=="Faker" for u in defenders):ap*=.9
            ratio=ap/max(1,dp)
            al=self.damage(a,attackers,min(22,6/max(.25,ratio)))
            if not a.alive:continue
            dl=self.damage(b,defenders,min(22,6*ratio))
            on_battle(self,a,b,dl);on_battle(self,b,a,al)
            dead_a=[u for u in attackers if u.hp<=0];dead_b=[u for u in defenders if u.hp<=0]
            wave3.after_battle(self,a,attackers,defenders,dead_b,True)
            wave3.after_battle(self,b,defenders,attackers,dead_a,False)
            wave4.after_battle(self,a,attackers,defenders,dead_b,True)
            wave4.after_battle(self,b,defenders,attackers,dead_a,False)
            wave5.after_battle(self,a,attackers,defenders,dead_b,True)
            wave5.after_battle(self,b,defenders,attackers,dead_a,False)
            wave4.reconstruct(self,a,dead_a);wave4.reconstruct(self,b,dead_b)
            if a.ability=="lost":wave2.victory(self,a,kills=dl,q=target)
            if b.ability=="lost":wave2.victory(self,b,kills=al,q=target)
            if not b.alive:continue
            a.fatigue+=.012;b.fatigue+=.012
            if ratio>1.05:w["siege"]+=min(30,10*(ratio-1)+5+2*sum(u.kind=="siege" for u in attackers))
            else:w["siege"]=max(0,w["siege"]-5)
            if w["siege"]>=target.fort:
                if a.ability!="lastcity":self.capture(a,b,target)
                w["siege"]=0.
    def diplomacy(self):
        if self.turn%5:return
        live=self.live()
        if not live:return
        for c in self.civs:
            self.influence[c.id]=[v*.985 if c.alive else 0. for v in self.influence[c.id]]
        for c in live:
            if c.gold<10:continue
            budget=min(c.gold*.06,22*c.trait("diplomacy") if c.aim=="Diplomacy" else 1.5)
            # Concentrate spending on reachable, contestable states.
            home=c.capital() or c.cities[0]
            def merit(j):
                rival=max((self.influence[o.id][j] for o in live if o.id!=c.id),default=0)
                dist=math.hypot(home.x-self.citystates[j][0],home.y-self.citystates[j][1])
                return (rival-self.influence[c.id][j]+5)**2+dist*.8
            j=min(range(len(self.citystates)),key=merit)
            c.gold-=budget;self.influence[c.id][j]+=budget*c.trait("diplomacy")
        self.cs_owners=[]
        for j in range(len(self.citystates)):
            leader=max(live,key=lambda c:(self.influence[c.id][j],-c.id))
            self.cs_owners.append(leader.id if self.influence[leader.id][j]>=12 else -1)
        counts=Counter(self.cs_owners)
        for c in live:c.alliances=counts[c.id];c.votes=2+2*c.alliances
        # Every major's 2 delegates may endorse exactly one candidate.
        for c in live:
            if c.aim=="Diplomacy":continue
            options=[o for o in live if o.aim=="Diplomacy" and o.id!=c.id and o.id not in self.enemies(c.id) and not (o.ability=="phone" and c.id in o.state.get("phones",[]))]
            if not options:continue
            o=max(options,key=lambda o:(o.trait("diplomacy")*(o.alliances+1)/(1+o.threat),-o.id))
            if o.alliances>=2 and o.id not in self.enemies(c.id) and o.threat<.97:
                c.votes-=2;o.votes+=2
        self.total_votes=2*(len(live)+len(self.citystates))
    def evaluate(self):
        live=self.live();credits=self.credits()
        if not live:return
        if len(live)==1:
            self.winner={"id":live[0].id,"name":live[0].name,"method":"Last survivor","turn":self.turn};return
        candidates=[]
        for c in live:
            others=[o for o in live if o.id!=c.id]
            p=progress(c,others,credits,c.capital() is not None,self.total_votes,self.cfg)
            c.threat=max(p.values())
            c.score=round(c.research*2+c.culture*.3+sum(q.population*3+len(q.buildings)*2 for q in c.cities)+c.power()*.15+c.gold*.03+credits[c.id]*25,2)
            # Periodic adaptive strategic planning, not foreknowledge.
            if self.turn%25==0:
                eta=projected_eta(c,p,self.turn,self.cfg)
                if self.turn>=self.cfg.get("pivot_min_turn",300) and self.turn%self.cfg.get("pivot_interval",75)==0 and eta:
                    best=min(eta,key=lambda k:(eta[k]*(.75 if k==c.profile["preferred"] else 1),k))
                    # Require evidence of progress in the new path and a substantial ETA advantage.
                    if best!=c.aim and p[best]>=.35 and eta[best]<eta.get(c.aim,1200)*self.cfg.get("pivot_ratio",.65) and (c.aim!=c.profile["preferred"] or p[c.aim]<.25) and not self.at_war(c.id):
                        c.aim=best;self.log("pivot",c.name+" pivots to "+best,[c.id])
            culture=self.turn>=self.cfg["culture_min_turn"] and cultural_eligible(c,others,self.cfg)
            domination=domination_eligible(c,others,credits,c.capital() is not None,self.n,self.cfg)
            for method,ok in (("Culture",culture),("Domination",domination)):
                c.holds[method]=c.holds.get(method,0)+1 if ok else 0
            if c.holds["Culture"]>=self.cfg["culture_hold"]:candidates.append((c,"Culture"))
            if c.holds["Domination"]>=self.cfg["domination_hold"]:candidates.append((c,"Domination"))
            if c.research>=self.cfg["science_target"] and c.parts>=self.cfg["science_parts"]:candidates.append((c,"Science"))
            if self.turn>=self.cfg["diplomacy_vote_start"] and (self.turn-self.cfg["diplomacy_vote_start"])%self.cfg["diplomacy_vote_interval"]==0:
                if c.research>=self.cfg.get("diplomacy_min_research",0) and c.votes>=vote_target(self.total_votes,self.cfg) and c.alliances>=2:candidates.append((c,"Diplomacy"))
        if candidates:
            c,method=max(candidates,key=lambda x:(x[0].score,-x[0].id,x[1]))
            self.winner={"id":c.id,"name":c.name,"method":method,"turn":self.turn,"qualified":[[a.id,b] for a,b in candidates]}
    def frame(self):
        credits=self.credits()
        return {"turn":self.turn,"cities":[[q.id,q.owner,q.x,q.y,q.population,q.capital,q.destroyed] for q in self.cities],
            "standings":[{"id":c.id,"name":c.name,"collection":c.profile["collection"],"alive":c.alive,"score":c.score if c.alive else 0,
            "cities":len(c.cities),"capitals":credits[c.id],"science":round(c.research,3),"parts":c.parts,"culture":round(c.culture,2),
            "tourism":round(c.tourism,2),"gold":round(c.gold,2),"power":round(c.power(),2),"votes":c.votes,"aim":c.aim,"threat":round(c.threat,3)} for c in self.civs],
            "wars":[list(k) for k in self.wars],"fronts":[{"attacker":w["attacker"],"defender":w["defender"],"target":w["target"],"siege":w["siege"]} for w in self.wars.values()],"city_state_owners":self.cs_owners[:]}
    def run(self):
        for t in range(self.cfg["max_turn"]+1):
            self.turn=t
            if t:
                order=self.live();self.rng.shuffle(order)
                for c in order:
                    if not c.alive:continue
                    before=c.gold
                    self.recover(c);tick(self,c)
                    for q in list(c.cities):step(self,c,q)
                    c.state["last_gpt"]=c.gold-before
                self.diplomacy();self.declare();self.fight()
            self.evaluate()
            if self.winner:self.log("victory",self.winner["name"]+" wins "+self.winner["method"],[self.winner["id"]])
            if self.record and (t%self.cfg["snapshot_every"]==0 or self.winner or t==self.cfg["max_turn"]):self.snapshots.append(self.frame())
            if self.winner:break
        self.check()
        return {"model":"4.6-alpha","seed":self.seed,"settings":self.cfg,"roster":[c.profile for c in self.civs],
            "world":{"side":self.side,"city_states":self.citystates,"terrain":self.terrain},"winner":self.winner,"endturn":self.turn,
            "final":self.frame(),"snapshots":self.snapshots,"events":self.events,"ability_state":[c.state for c in self.civs],
            "matchups":[[a,b,n] for (a,b),n in sorted(self.matchups.items())]}
    def check(self):
        ids=[u.id for c in self.civs for u in c.army]
        assert len(ids)==len(set(ids))
        for c in self.civs:
            assert all(u.owner==c.id and u.hp>0 for u in c.army)
            assert all(q.owner==c.id and not q.destroyed for q in c.cities)
            assert c.gold>=0 and math.isfinite(c.research)
            if c.ability in RESTRICT_KEEP:assert len(c.cities)<=1
        assert sum(self.credits().values())<=self.n

def main():
    p=argparse.ArgumentParser();p.add_argument("--roster",type=Path,default=DEFAULT_ROSTER);p.add_argument("--config",type=Path,default=DEFAULT_CONFIG)
    p.add_argument("--seed",type=int,default=20261130087);p.add_argument("--max-turn",type=int);p.add_argument("--out",type=Path,default=ROOT/"output"/"v4")
    a=p.parse_args();cfg=load(a.config)
    if a.max_turn is not None:cfg["max_turn"]=a.max_turn
    result=Game(load(a.roster),cfg,a.seed).run()
    result["provenance"]={"roster_sha256":hashlib.sha256(a.roster.read_bytes()).hexdigest(),"config_sha256":hashlib.sha256(a.config.read_bytes()).hexdigest()}
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"campaign.json").write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    rows=sorted(result["final"]["standings"],key=lambda c:(-c["score"],c["id"]))
    with (a.out/"standings.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps({"winner":result["winner"],"endturn":result["endturn"],"alive":sum(c["alive"] for c in rows)}))
if __name__=="__main__":main()
