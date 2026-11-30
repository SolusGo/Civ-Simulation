"""Source-grounded strategic contracts, distinct from native CP151 execution.
Flat native science/culture are converted by economy.step; map tiles and tech
milestones are proxies. All mechanics not implemented remain explicit gaps.
"""
import math

CITY_CONTRACTS={"almost","summer","timetable","candle","paleo","makuria","salt","ryukyu","mirror","kites","postal","carapace","fog","borrowed","lichen","glass","chairs","chachapoya","holidays","octopus","qu","conical","library","threshold","arachnid","scorpion"}
EXTRA_BUILDINGS={
 "qu":["courthouse"],"ryukyu":["harbor"],"paleo":["museum"],
 "kites":["amphitheater"],"glass":["garden"],"holidays":["colosseum"],
 "scorpion":["armory"]}
def nearby(game,q,kind):
    return sum(game.terrain[y][x]==kind for y in range(max(0,q.y-3),min(game.side,q.y+4))
        for x in range(max(0,q.x-3),min(game.side,q.x+4)) if (x-q.x)**2+(y-q.y)**2<=9)
def worked(game,q,kind,cap):
    # Explicit proxy: nearby suitable terrain is not proof of tile ownership or actual workers.
    return min(cap,q.population,nearby(game,q,kind))
def connected(c,q):
    # Existing engine lacks a road graph; adjacency to the capital is a connection proxy.
    return not q.capital and c.capital() is not None
def apply_city(game,c,q,y):
    k=c.ability;b=q.buildings;s=c.state
    if k not in CITY_CONTRACTS:return False
    if k=="almost":
        gap=max(o.era for o in game.civs if o.alive)-c.era
        # Research units are not technologies; use research milestones as explicit proxy.
        gap=max(0,int((max(o.research for o in game.civs if o.alive)-c.research)/3))
        y["science"]+=2 if gap>=6 else 1 if gap>=3 else 0
        y["culture"]+=int(gap>=3)+int("library" in b)
        y["production"]+=int(gap>=6 and "library" in b)
    elif k=="summer":
        if (max(1,game.turn)-1)%51<39:y["food"]+=1
        else:y["production"]+=2;y["culture"]+=1
        if "granary" in b:y["faith"]+=1;y["production"]+=int((max(1,game.turn)-1)%51>=39)
    elif k=="timetable":
        if connected(c,q):y["production"]+=1;y["science"]+=1;y["culture"]+=int(c.era>=5)
        if "workshop" in b:y["gold"]+=1;y["culture"]+=int(connected(c,q));y["production"]+=int(connected(c,q) and c.era>=5)
    elif k=="candle":
        f=s.get("flames",0)
        if q==c.capital():y["culture"]+=f;y["science"]+=f//3
        if "temple" in b:y["culture"]+=1;y["science"]+=int(f>=3)+int(f>=9)
    elif k=="paleo":
        y["science"]+=int("library" in b)+2*int("museum" in b)
        y["culture"]+=int("university" in b)+int("museum" in b)
    elif k=="makuria":
        if "walls" in b:y["culture"]+=1;y["faith"]+=1
        if "temple" in b:y["culture"]+=1;y["science"]+=1
    elif k=="salt":
        if connected(c,q):y["production"]+=2;y["culture"]+=1
        if "market" in b:y["food"]+=1;y["gold"]+=1;y["science"]+=int(connected(c,q))
    elif k=="ryukyu" and "harbor" in b:
        y["gold"]+=2+int(q.terrain=="coast");y["science"]+=1;y["culture"]+=int(q.terrain=="coast")
    elif k=="mirror" and "university" in b:
        y["culture"]+=1;y["science"]+=1+int(s.get("lessons",0)>=3)
    elif k=="kites":
        if q.terrain in ("plains","grass"):y["production"]+=1
        if nearby(game,q,"plains")+nearby(game,q,"grass")>=3:y["culture"]+=1
        if "amphitheater" in b:y["culture"]+=1;y["gold"]+=int(q.terrain in ("plains","grass"))
    elif k=="postal" and "market" in b:
        y["science"]+=2;y["gold"]+=1;y["culture"]+=min(2,sum("market" in x.buildings for x in c.cities)//3)
    elif k=="carapace" and q.terrain=="coast":
        y["production"]+=1+int("walls" in b);y["science"]+=int("walls" in b);y["gold"]+=int("walls" in b)
    elif k=="fog":
        n=nearby(game,q,"marsh");y["science"]+=worked(game,q,"marsh",4);y["culture"]+=int(n>=2)
        if "library" in b:y["science"]+=1+int(n>=4);y["food"]+=int(n>=2)
    elif k=="borrowed" and "market" in b:y["gold"]+=1;y["science"]+=1
    elif k=="lichen":
        n=nearby(game,q,"cold")
        y["food"]+=worked(game,q,"cold",4);y["culture"]+=int(q.terrain=="cold")
        # Cold combines snow and tundra in this engine: snow-specific UA remains unsupported.
        if "granary" in b:y["food"]+=1;y["science"]+=int(n>=3);y["culture"]+=int(n>=6)
    elif k=="glass":
        d=worked(game,q,"desert",4);y["food"]+=d;y["science"]+=int(q.terrain=="desert")
        y["gold"]+=2*int(d>=3 and not game.at_war(c.id))
        if "garden" in b:y["food"]+=1;y["science"]+=min(2,d//2);y["culture"]+=int(q.terrain=="desert")
    elif k=="chairs":
        guard=any(u.city==q.id for u in c.army)
        if guard:y["culture"]+=2;y["production"]+=1
        if "walls" in b:y["culture"]+=1;y["gold"]+=int(guard)
    elif k=="chachapoya":
        y["culture"]+=int(q.terrain=="hill");y["science"]+=int("walls" in b)
        if "granary" in b:y["food"]+=1;y["production"]+=int(q.terrain=="hill")
    elif k=="holidays":
        # A synthetic WLTKD state, not native happiness/luxury demand.
        active=q.happiness>=1 and game.turn%45<12
        if active:y["production"]+=2;y["science"]+=1
        if "colosseum" in b:y["culture"]+=1;y["gold"]+=2*int(active)
    elif k=="octopus":
        res=s.get("resolution")
        if res=="Prosperity":y["gold"]+=1;y["production"]+=1
        if res=="Enlightenment":y["science"]+=1;y["culture"]+=1
        if "library" in b:y["culture"]+=1;y["gold"]+=int(res=="Prosperity");y["science"]+=int(res=="Enlightenment")
    elif k=="qu":
        if "workshop" in b:y["science"]+=int(q.population>=5)+int(q.population>=10)
        # Percent effects are applied after flat-yield conversion by economy.step.
    elif k=="conical":
        if connected(c,q):y["production"]+=2;y["culture"]+=1
        if "walls" in b:y["culture"]+=1;y["gold"]+=2*int(connected(c,q))
    elif k=="library" and "library" in b:
        y["culture"]+=1
    elif k=="threshold" and "market" in b:y["culture"]+=1
    elif k=="arachnid" and "barracks" in b and "intelligence2" in s.get("nodes",[]):y["science"]+=1
    elif k=="scorpion":
        if "armory" in b:y["science"]+=2;y["production"]+=1
        if q==c.capital():y["science"]+=2*sum("apex" in u.promotions for u in c.army)
    return True

def apply_percent(game,c,q,y):
    if c.ability=="qu":
        f=c.state.get("forms",{}).get(str(q.id))
        if f=="labor":y["production"]*=1.12;y["science"]*=.90
        if f=="cognitive":y["science"]*=1.12;y["production"]*=.90
        if f=="brood":y["food"]*=1.15;y["science"]*=.90
    if c.ability=="library" and "library" in q.buildings:
        factor=1+.03*min(3,len(game.enemies(c.id)));y["science"]*=factor;y["culture"]*=factor
    if c.ability=="mirror" and q==c.capital() and game.turn<c.state.get("science_until",0):y["science"]*=1.10

def qu_biomass(c,turn,kills):
    s=c.state
    if s.get("biomass_turn")!=turn:s["biomass_turn"]=turn;s["biomass_kills"]=0
    reward=min(max(0,kills),3-s.get("biomass_kills",0))
    s["biomass_kills"]+=reward;s["biomass"]=min(10,s.get("biomass",0)+reward)
def qu_tick(game,c):
    s=c.state;last=s.get("biomass_era",0)
    if c.era>last:s["biomass"]=min(10,s.get("biomass",0)+2*(c.era-last));s["biomass_era"]=c.era
    if s.get("biomass",0)<5:return
    for q in sorted(c.cities,key=lambda q:(-q.population,q.id)):
        if q.founder==c.id or q.occupation or q.population<6 or "courthouse" not in q.buildings or str(q.id) in s.setdefault("forms",{}):continue
        form="cognitive" if c.aim=="Science" and c.era>=3 else "brood" if q.population<8 and c.era>=3 else "labor" if c.era>=2 else None
        if form:
            s["biomass"]-=5;q.population-=1;s["forms"][str(q.id)]=form
            s["installations"]=s.get("installations",0)+1
            game.log("ability",c.name+" installs "+form+" forms",[c.id]);break

NODES=[("intelligence1",3,0,()),("venom",4,0,()),("chitin",5,0,()),("intelligence2",6,2,("intelligence1",)),("neurotoxin",6,2,("venom",)),("regeneration",6,2,("chitin",)),("apex",10,4,("intelligence2","neurotoxin","regeneration"))]
def arachnid_tick(game,c):
    s=c.state;cap=c.capital()
    if not cap or cap.occupation:return
    s["spawn"]=s.get("spawn",0)+2+min(2,sum("barracks" in q.buildings for q in c.cities))
    nodes=s.setdefault("nodes",[])
    for name,cost,era,req in NODES:
        if name not in nodes and c.era>=era and all(r in nodes for r in req) and s.get("evolution",0)>=cost:
            s["evolution"]-=cost;nodes.append(name);game.log("ability",c.name+" evolves "+name,[c.id]);break
    capacity=3+2*int("intelligence1" in nodes)+3*int("intelligence2" in nodes)
    used=sum(2 if u.kind in ("venom","armoured") else 1 if u.kind=="brood" else 0 for u in c.army)
    s["capacity"]=capacity;s["occupied_cp"]=used
    if game.turn<s.get("spawn_ready",0):return
    options=[("armoured",80,2,"chitin"),("venom",65,2,"venom"),("brood",45,1,None)]
    for kind,base,cp,required in options:
        cost=base+15*c.era
        if used+cp<=capacity and s["spawn"]>=cost and (required is None or required in nodes):
            s["spawn"]-=cost;s["spawn_ready"]=game.turn+3;s["occupied_cp"]=used+cp
            game.add_unit(c,cap,kind,15 if kind=="brood" else 17)
            s["broods_spawned"]=s.get("broods_spawned",0)+1;break

def possession_terms(k,era,count=1,mastery=0):
    if k=="freehold":return 9,90,1
    if k=="dominion":return 6,36,1
    if k=="ultimate":return (6 if count<=4 else 3),3*(8+5*(count-1)),era+1
    if k=="princedom":return 3*(1 if mastery<6 else 2 if mastery<12 else 3),24,1
    if k=="browser":return 9,0,1
    raise ValueError(k)

def formation_power(c,u,attack,target,opponents,allies):
    """Scoped promotion proxies; no army-wide bonus for one upgraded unit."""
    k=c.ability;power=u.power();p=u.promotions
    if k=="scorpion" and "ascendant" in p:
        power*=1+.10*int(not attack)+.15*int(attack and "pincers" in p)+.10*int("apex" in p)
        if "carapace" in p and any(o.kind=="ranged" for o in opponents):power*=1.2
    if k=="arachnid" and u.kind in ("brood","venom","armoured"):
        power*=1+.15*int(not attack and u.kind=="armoured")+.10*int("apex" in c.state.get("nodes",[]))
    if k=="t1" and u.role:
        roles={x.role for x in allies if x.role}
        power*=1+.15*int(len(roles)==5)+.10*int(3<=len(roles)<=4)
        if u.role=="Zeus" and attack:power*=1.15
        if u.role=="Gumayusi" and attack and any(o.hp<100 for o in opponents):power*=1.15
    if k=="qu" and u.kind=="infantry" and c.era>=3 and any(o.hp<100 for o in opponents):power*=1.15
    if not attack:
        terrain=target.terrain
        if k=="fog" and terrain=="marsh":power*=1.10
        if k=="carapace" and terrain=="coast" and u.kind=="infantry":power*=1.20
        if k in ("chachapoya","muisca") and terrain=="hill":power*=1.15
        if k=="glass" and terrain=="desert":power*=1.15
        if k in ("almost","ryukyu","makuria","holidays","borrowed","threshold","octopus") and u.kind=="infantry":power*=1.15
    return power

def wealthy_tick(game,c):
    s=c.state;t=game.turn
    pending=s.setdefault("installments",[])
    for item in list(pending):
        donor=game.civs[item["donor"]]
        if not donor.alive:pending.remove(item);continue
        if t>=item["next"]:
            amount=min(donor.gold,math.floor(max(0,donor.state.get("last_gpt",0))*.20))
            donor.gold-=amount;c.gold+=amount;s["audited_gold"]=s.get("audited_gold",0)+amount
            item["remaining"]-=1;item["next"]=t+1
            if not item["remaining"]:pending.remove(item)
    if t==0 or t%75:return
    donors=sorted((o for o in game.civs if o.alive and o.id!=c.id),key=lambda o:(-o.gold,o.id))
    donors=[o for o in donors[:math.ceil(len(donors)/3)] if o.gold>=500 and o.state.get("last_gpt",0)>=10][:2]
    for donor in donors:
        amount=math.floor(donor.gold*.05);donor.gold-=amount;c.gold+=amount
        s["audited_gold"]=s.get("audited_gold",0)+amount
        pending.append({"donor":donor.id,"remaining":5,"next":t+1})
