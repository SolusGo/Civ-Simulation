"""Wave III: source-derived strategic contracts, not native unit/tile parity."""
import math
from .fidelity_wave2 import route_count

KEYS={"viltrum","azul","indigo","token","white","boulder","substitute","circus","lantern","jetstar"}
EXTRA={"viltrum":["academy"],"token":["researchlab"],"indigo":["plateau"],"substitute":["publicschool"],"lantern":["lighthouse"],"jetstar":["airport"]}
BUILDINGS={"academy":95,"researchlab":110,"plateau":100,"lighthouse":40,"airport":100}
GATES={"academy":70,"researchlab":84,"plateau":28,"lighthouse":10,"airport":70}
FIGHTER=[(4,8,65),(5,12,85),(8,18,115),(11,26,150),(16,37,205),(24,55,285),(34,77,385),(47,105,510)]
DESTROYER=[(28,36,360),(40,52,475),(58,74,630),(82,104,825),(110,138,1060)]
TESTUDON=[(65,85,900),(90,118,1175),(120,158,1500),(155,205,1875)]
HULLS={"fighter":(0,FIGHTER),"destroyer":(3,DESTROYER),"testudon":(4,TESTUDON)}

def hull_stats(kind,era):
    start,table=HULLS[kind]
    return table[max(0,min(len(table)-1,era-start))]

def round_half(x):return math.floor(x+.5)

def unit_order(c,q):
    """Choose a concrete paid hull or elite order; ordinary formations otherwise."""
    k=c.ability;era=c.era
    if k=="azul":
        if era>=4 and sum(u.kind=="testudon" for u in c.army)<era-3:return "testudon"
        if era>=3 and sum(u.kind=="destroyer" for u in c.army)<max(1,len(c.army)//4):return "destroyer"
        return "fighter"
    if k=="viltrum" and era>=4 and not quarantine(c) and sum(u.kind=="viltrumite" for u in c.army)<max(2,len(c.cities)):return "viltrumite"
    if k=="white" and era>=7 and not any(u.kind=="kiyotaka" for u in c.army):return "kiyotaka"
    if k=="white" and era>=6 and sum(u.kind=="operative" for u in c.army)<3:return "operative"
    if k=="lantern" and q.terrain=="coast" and not any(u.kind=="naval" and u.city==q.id for u in c.army):return "naval"
    return "army"

SPECIAL=set(HULLS)|{"viltrumite","kiyotaka","operative","naval"}
def cost(c,order,base):
    # Native costs use a declared conversion into the model's compressed economy.
    if order in HULLS:return max(1,round_half(hull_stats(order,c.era)[2]*.25))
    if order=="viltrumite":return 325
    if order=="kiyotaka":return 300
    if order=="operative":return 180 # approximation: source exact cost not verified
    if order=="naval":return 55
    return base

def init_unit(c,u):
    if c.ability=="azul":
        if u.kind not in HULLS:u.kind="fighter"
        refit(c,u)

def refit(c,u):
    a,b,_=hull_stats(u.kind,c.era)
    u.strength=max(a,b)*2 # declared mapping of native strength to formation scale
    u.tier=0
    u.state["melee"]=a;u.state["ranged"]=b

def train(game,c,q,order):
    if order in HULLS:
        if c.era<HULLS[order][0] or order=="testudon" and sum(u.kind==order for u in c.army)>=c.era-3:return
        return game.add_unit(c,q,order,1)
    if order=="viltrumite":
        if c.era<4 or quarantine(c):return
        u=game.add_unit(c,q,order,82*2);u.promotions.add("bloodline");return u
    if order=="kiyotaka":
        if c.era<7 or any(u.kind==order for u in c.army):return
        return game.add_unit(c,q,order,130*2)
    if order=="operative":
        if c.era<6 or sum(u.kind==order for u in c.army)>=3:return
        return game.add_unit(c,q,order,50*2)
    if order=="naval" and q.terrain=="coast":return game.add_unit(c,q,order,15)

def quarantine(c):return c.state.get("scourge_phase")=="quarantine"

def scourge(game,c):
    s=c.state;t=game.turn
    if c.era>=4 and "scourge_tech" not in s:s["scourge_tech"]=t
    if "scourge_tech" in s and "scourge_outbreak" not in s and (any("bloodline" in u.promotions for u in c.army) or t>=s["scourge_tech"]+36):
        s["scourge_outbreak"]=t+24
    if t>=s.get("scourge_outbreak",10**9) and "scourge_phase" not in s:
        # Pilot chooses safer quarantine; alternate crusade remains unimplemented.
        s["scourge_phase"]="quarantine";s["phase_until"]=t+60;s["momentum_until"]=0
        for q in c.cities:
            q.population=min(q.population,max(2 if q==c.capital() else 1,math.floor(q.population*.25))+int("academy" in q.buildings))
        blood=[u for u in c.army if "bloodline" in u.promotions]
        victims=min(round_half(.8*len(blood)),max(0,len(blood)-min(2,len(blood))))
        for u in sorted(blood,key=lambda u:(u.xp,u.id))[:victims]:c.army.remove(u)
        for u in blood:
            if u in c.army:u.hp=25;u.promotions.add("scourge_hardened")
        s["scourge_casualties"]=victims
        game.log("ability",c.name+" suffers the Scourge",[c.id])
    elif s.get("scourge_phase")=="quarantine" and t>=s["phase_until"]:
        s["scourge_phase"]="recovery";s["phase_until"]=t+60
    elif s.get("scourge_phase")=="recovery" and t>=s["phase_until"]:s["scourge_phase"]="finished"

def rank(u):
    threshold=[0,13.5,31.5,58.5,90] if "partner" in u.promotions else [0,15,35,65,100]
    return sum(u.state.get("training",0)>=x for x in threshold)-1

def indigo_tick(c):
    cap=c.capital();slots=6 if any("plateau" in q.buildings for q in c.cities) else min(4,2+c.era)
    partners=[u for u in c.army if "partner" in u.promotions]
    for u in sorted(c.army,key=lambda u:(-u.state.get("training",0),u.id)):
        if len(partners)>=slots:break
        if u not in partners and rank(u)>=3 and u.kind!="air":u.promotions.add("partner");partners.append(u)
    for u in c.army:
        if cap and u.city==cap.id and u.hp<100:u.state["training"]=u.state.get("training",0)+2
        if cap and u.city==cap.id and "partner" in u.promotions and any("plateau" in q.buildings for q in c.cities):
            u.state["training"]=u.state.get("training",0)+2

def context_capacity(c):
    return 3*([1000,1500,2250,3250,4500,6000,8000,10000][c.era]+sum(75*("university" in q.buildings)+500*("researchlab" in q.buildings) for q in c.cities))

def token_spend(game,c,prompt,base):
    s=c.state;t=game.turn;cap=context_capacity(c)
    chain=s.get("cache_chain",0)+1 if s.get("cache_prompt")==prompt and t<s.get("cache_until",0) else 0
    factor=[1,.75,.58][chain] if chain<=2 else .5
    price=round_half(base*3*(.9 if c.era>=6 else 1)*factor)
    if s.get("tokens",0)<price:return False
    s["tokens"]-=price;s["cache_chain"]=chain;s["cache_prompt"]=prompt;s["cache_until"]=t+30
    if s.get("spend_turn")!=t:s["spend_turn"]=t;s["spent"]=0
    s["spent"]+=price
    ratio=s["spent"]/cap
    tier=3 if ratio>=.6 else 2 if ratio>=.3 else 1 if ratio>=.1 else 0
    tier=max(0,tier-int(c.era>=6))
    current=s.get("saturation",0) if t<s.get("saturation_until",0) else 0
    if tier and tier>=current:s["saturation"]=tier;s["saturation_until"]=t+3*(tier+1)
    return True

def token_tick(game,c):
    s=c.state;t=game.turn;cap=context_capacity(c)
    income=0
    for q in c.cities:
        local=10+2*q.population+15*q.specialists
        if "university" in q.buildings:local+=15+5*q.specialists
        if "researchlab" in q.buildings:local=(local+50)*1.1
        income+=local
    if t>=s.get("saturation_until",0):s["saturation"]=0
    s["tokens"]=min(cap,s.get("tokens",750)+math.floor(income*[1,.9,.75,.6][s.get("saturation",0)]))
    # Pilot deliberately uses two supported prompts; other prompt types remain gaps.
    if t>=s.get("gold_until",0) and c.aim=="Diplomacy" and token_spend(game,c,"gold",800):s["gold_until"]=t+15
    elif t%6==0 and c.aim=="Science" and token_spend(game,c,"research",750):
        # 14 model progress units per era, not a native technology cost.
        c.research+=.05*14;s["research_queries"]=s.get("research_queries",0)+1
    if game.at_war(c.id):
        slots=1 if c.era<5 else 2 if c.era<7 else 3
        active=int(t<s.get("gold_until",0))+sum(t<u.state.get("inference_until",0) for u in c.army)
        eligible=[u for u in c.army if "inference_agent" in u.promotions and t>=u.state.get("inference_until",0)]
        if active<slots and eligible and token_spend(game,c,"agent",250):
            u=max(eligible,key=lambda u:(u.power(),-u.id));u.state["inference"]="offense" if c.aim=="Domination" else "defense";u.state["inference_until"]=t+9

def city(game,c,q,y):
    k=c.ability;b=q.buildings;s=c.state
    if k not in KEYS:return False
    if k=="viltrum" and "academy" in b:y["food"]+=1;y["production"]+=2
    if k=="indigo" and q==c.capital() and any("plateau" in z.buildings for z in c.cities):
        n=sum(rank(u) for u in c.army if "partner" in u.promotions);y["culture"]+=n;y["science"]+=n
    if k=="boulder" and "barracks" in b:y["culture"]+=1
    if k=="substitute" and "publicschool" in b:y["culture"]+=2;y["production"]+=2
    if k=="circus":
        active=game.turn<q.state.get("festival_until",0)
        if active:y["culture"]+=3;y["gold"]+=2
        if "market" in b:y["culture"]+=1;y["production"]+=2*int(active)
    if k=="lantern":
        guard=q.terrain=="coast" and any(u.kind=="naval" and u.city==q.id for u in c.army)
        if guard:y["science"]+=2;y["culture"]+=1
        if "lighthouse" in b:y["culture"]+=1;y["gold"]+=2*int(guard)
    if k=="jetstar" and "airport" in b:y["gold"]+=3
    return True

def percent(game,c,q,y):
    s=c.state;k=c.ability;t=game.turn;mil=q.queue=="army" or q.queue in SPECIAL
    if k=="viltrum":
        if mil:y["production"]*=1+.15*int(t<s.get("momentum_until",0))+.05*int("academy" in q.buildings)
        if quarantine(c):y["production"]*=.6*(.5 if mil else 1);y["food"]=0
        if s.get("scourge_phase")=="recovery":y["production"]*=1.15;y["food"]*=1.25
    if k=="indigo" and mil and "plateau" in q.buildings:y["production"]*=1.15
    if k=="token" and t<s.get("gold_until",0):y["gold"]*=1.10
    if k=="white":y["gold"]*=1+.00125*s.get("route_count",0)
    if k=="substitute":
        bonus=s.get("student") if t<s.get("student_until",0) else None
        if bonus=="timothy":
            for key in ("production","gold","science","culture","faith"):y[key]*=1.1
        if bonus in ("science","culture"):y[bonus]*=1.15
        if bonus=="army" and mil:y["production"]*=1.15
        if t<s.get("detention_until",0):
            if mil:y["production"]*=1.2
            if "publicschool" in q.buildings:y["science"]*=1.1

def tick(game,c):
    k=c.ability;s=c.state;t=game.turn
    if k=="viltrum":scourge(game,c)
    if k=="azul":
        for u in c.army:
            if u.kind in HULLS:refit(c,u)
        if not any(u.state.get("player") for u in c.army):
            eligible=[u for u in c.army if u.kind in ("fighter","destroyer")]
            if eligible:min(eligible,key=lambda u:(-u.xp,u.id)).state["player"]=True
    if k=="indigo":indigo_tick(c)
    if k=="token":token_tick(game,c)
    if k=="substitute" and t>=s.get("roll_ready",12):
        choice="combat" if game.at_war(c.id) else {"Science":"science","Culture":"culture","Domination":"army","Diplomacy":"timothy"}[c.aim]
        s["student"]=choice;s["student_until"]=t+8;s["roll_ready"]=t+12
        if choice!="timothy" and game.rng.random()<.5:
            s["insubordination"]=s.get("insubordination",0)+1
            if s["insubordination"]>=3:s["insubordination"]=0;s["detention_until"]=t+5
    if k=="circus":
        # One abstract Crew can host one festival at a time; no free crew per city.
        available=[q for q in c.cities if t>=q.state.get("festival_ready",1) and not q.occupation]
        if available and t>=s.get("crew_ready",1):
            q=min(available,key=lambda q:(q.state.get("festival_ready",0),q.id))
            q.state["festival_until"]=t+3;q.state["festival_ready"]=t+12;s["crew_ready"]=t+3
    if k in ("white","boulder") and t%10==0:
        seen=s.setdefault("route_ledger",[])
        for q in c.cities:
            if "market" not in q.buildings:continue
            candidates=[z for o in game.civs if o.alive and o.id not in game.enemies(c.id) for z in o.cities if z.id!=q.id and math.hypot(z.x-q.x,z.y-q.y)<=18]
            if not candidates:continue
            z=min(candidates,key=lambda z:(math.hypot(z.x-q.x,z.y-q.y),z.id))
            key=[z.x,z.y,c.era] if k=="boulder" else [q.id,z.x,z.y]
            if key in seen:continue
            seen.append(key)
            if k=="boulder":c.research+=(15+5*c.era)*.035;c.culture+=(15+5*c.era)*.18
            else:s["route_count"]=s.get("route_count",0)+1
    if k=="jetstar":
        c.gold=max(0,c.gold-len(c.army)//7)
        # Trade route bonus requires a modeled foreign destination, not all coastal cities.
        for q in c.cities:
            if "market" in q.buildings and any(o.alive and o.id!=c.id and o.id not in game.enemies(c.id) and any(math.hypot(q.x-z.x,q.y-z.y)<=18 for z in o.cities) for o in game.civs):c.gold+=1

def on_build(game,c,q,b):
    if c.ability=="viltrum" and b=="academy" and not q.state.get("academy_pop_paid"):
        q.state["academy_pop_paid"]=True;q.population+=1

def on_capture(game,c,q,former_owner):
    s=c.state;t=game.turn
    if c.ability=="viltrum":
        seen=s.setdefault("conquests",[])
        if q.id not in seen:
            seen.append(q.id)
            if not quarantine(c):
                if c.capital():c.capital().population+=1
                q.occupation=max(0,q.occupation-math.ceil(q.occupation*.2))
                s["momentum_until"]=t+min(54,max(0,s.get("momentum_until",0)-t)+9) if t<s.get("momentum_until",0) else t+24
    if c.ability=="indigo" and q.capital and q.founder!=c.id:
        seen=s.setdefault("capital_claims",[])
        if q.founder not in seen:
            seen.append(q.founder)
            for u in c.army:
                if "partner" in u.promotions:u.hp=100;u.state["ribbons"]=min(5,u.state.get("ribbons",0)+1)
    for o in game.civs:
        if o.alive and o.ability=="white" and o.id not in (c.id,former_owner):
            o.state["foreign_city_losses"]=o.state.get("foreign_city_losses",0)+1

def unit_factor(game,c,u,attack,target,opponents):
    k=c.ability;s=c.state;t=game.turn;f=1.
    if k=="azul" and u.kind in HULLS:
        # Separate defensive melee hull from offensive ranged strength.
        if not attack:f*=u.state.get("melee",1)/max(1,u.state.get("ranged",1))
    if k=="indigo":f*=1+.05*rank(u)+.03*u.state.get("ribbons",0)
    if k=="viltrum":
        if "scourge_hardened" in u.promotions:f*=1.10
        if attack and "bloodline" in u.promotions and any(o.hp<50 for o in opponents):f*=1.15
        if attack and t<s.get("momentum_until",0):f*=1.05
    if k=="boulder" and attack and opponents:
        # One combat round represents five model turns. Track one paired target.
        project=u.state.get("project",{})
        if project.get("target")==opponents[0].id and t-project.get("turn",-100)<=5:f*=1+.05*min(3,project.get("attempts",0))
    if k=="boulder" and target.terrain=="hill":
        if "route_reading" in u.promotions:f*=1.10
        if not attack and "gym_hopper_proxy" in u.promotions:f*=1.15
    if k=="white":
        if u.kind=="kiyotaka":f*=1+u.state.get("adaptation",0)*.01 # coefficient is a strategic proxy
        if u.kind=="operative" and (not attack or any(o.hp<100 for o in opponents)):f*=1.15
        if attack:f*=1+.005*s.get("foreign_city_losses",0)
    if k=="token" and t<u.state.get("inference_until",0):
        if (attack and u.state.get("inference")=="offense") or (not attack and u.state.get("inference")=="defense"):f*=1.2
    if k=="substitute":
        f*=1+.15*int(s.get("student")=="combat" and t<s.get("student_until",0))+.2*int(t<s.get("detention_until",0))
    if k=="lantern" and not attack and u.kind=="naval":f*=1.15
    return f

def after_battle(game,c,units,opponents,dead,attack):
    # Formation resolution has no killing-blow identity. Attribute each casualty
    # once to a surviving participating formation, explicitly a strategic proxy.
    live=[u for u in units if u in c.army]
    if not live:return
    k=c.ability
    if k=="indigo":
        for u in live:
            if any(o.strength>=1.15*u.strength for o in opponents):u.state["training"]=u.state.get("training",0)+5
    for i,victim in enumerate(dead):
        u=live[i%len(live)]
        if k=="indigo":
            u.state["training"]=u.state.get("training",0)+10
            if attack and rank(u)==4:u.hp=min(100,u.hp+10)
        if k=="viltrum" and not quarantine(c):u.hp=min(100,u.hp+15)
    if k=="boulder" and attack and opponents:
        victim=opponents[0]
        for u in live:
            previous=u.state.get("project",{})
            attempts=1+previous.get("attempts",0) if previous.get("target")==victim.id and game.turn-previous.get("turn",-100)<=5 else 1
            if victim in dead:
                if attempts>=3:u.hp=min(100,u.hp+15);u.xp+=5
                u.state.pop("project",None)
            else:u.state["project"]={"target":victim.id,"turn":game.turn,"attempts":attempts}
    if k=="white":
        for u in live:
            if u.kind=="kiyotaka":u.state["adaptation"]=u.state.get("adaptation",0)+2+int(u.hp<25)*2
        if not attack:target=next((q for q in c.cities if q.id==live[0].city),None)
        else:target=None
        if target:target.state["defense_stacks"]=target.state.get("defense_stacks",0)+1

def on_train(c,q,u):
    if not u:return
    if c.ability=="token" and c.era>=4 and u.kind=="infantry":u.promotions.add("inference_agent")
    if c.ability=="boulder" and "barracks" in q.buildings:u.xp+=15;u.promotions.add("route_reading")
    if c.ability=="viltrum" and "academy" in q.buildings:u.xp+=15;u.promotions.add("conditioning")
    if c.ability=="indigo" and "plateau" in q.buildings:u.promotions.add("morale")
