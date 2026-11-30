"""City-local stocks, queues and opportunity costs."""
from .abilities import city_yields,on_build,on_growth,RESTRICT_FOUND
from .fidelity import EXTRA_BUILDINGS,apply_percent
from . import fidelity_wave2 as wave2
from . import fidelity_wave3 as wave3
from . import fidelity_wave4 as wave4
from . import fidelity_wave5 as wave5
BUILDINGS={"granary":25,"library":40,"workshop":55,"market":40,"walls":35,"barracks":40,"temple":35,"university":65}
TECH_GATE={"granary":0,"library":0,"market":10,"walls":5,"barracks":5,"temple":12,"workshop":24,"university":40}
BUILDINGS.update({"courthouse":60,"harbor":55,"museum":70,"amphitheater":45,"garden":45,"colosseum":45,"armory":65})
TECH_GATE.update({"courthouse":25,"harbor":24,"museum":70,"amphitheater":20,"garden":25,"colosseum":20,"armory":35})
BUILDINGS.update({"watermill":45,"caravansary":45,"publicschool":85})
TECH_GATE.update({"watermill":10,"caravansary":20,"publicschool":70})
BUILDINGS.update(wave3.BUILDINGS)
TECH_GATE.update(wave3.GATES)
BUILDINGS.update(wave4.BUILDINGS)
TECH_GATE.update(wave4.GATES)
BUILDINGS.update(wave5.BUILDINGS)
TECH_GATE.update(wave5.GATES)
def choose(c,q,game):
    priorities={
      "Science":["granary","library","workshop","university","walls","market","barracks","temple"],
      "Culture":["granary","temple","library","market","walls","workshop","university","barracks"],
      "Domination":["granary","barracks","walls","workshop","market","library","university","temple"],
      "Diplomacy":["granary","market","library","workshop","walls","temple","university","barracks"]}
    if game.at_war(c.id) and len(c.army)<max(3,len(c.cities)*(3 if c.aim=="Domination" else 2)):return wave5.unit_order(c,q,wave3.unit_order(c,q))
    for b in EXTRA_BUILDINGS.get(c.ability,[])+wave2.EXTRA.get(c.ability,[])+wave3.EXTRA.get(c.ability,[])+wave4.EXTRA.get(c.ability,[])+wave5.EXTRA.get(c.ability,[]):
        if b in ("pasture","dragonpavilion","wallbastion") and q!=c.capital():continue
        if b=="dragonpavilion" and "pasture" not in q.buildings:continue
        if b=="wallbastion" and "dragonpavilion" not in q.buildings:continue
        if b=="warstable" and q!=c.capital():continue
        if b=="bank" and "market" not in q.buildings:continue
        if b=="courthouse" and (q.founder==c.id or q.occupation):continue
        if b=="harbor" and q.terrain!="coast":continue
        if b=="lighthouse" and q.terrain!="coast":continue
        if b=="choir" and (q!=c.capital() or any("choir" in z.buildings for z in c.cities) or any("barracks" not in z.buildings for z in c.cities)):continue
        if b=="plateau" and (q!=c.capital() or any("plateau" in z.buildings for z in c.cities) or any("barracks" not in z.buildings for z in c.cities)):continue
        if b=="watermill":continue # river map unavailable: do not grant a free unrestricted Cistern
        if b not in q.buildings and c.research>=TECH_GATE[b]:return b
    for b in priorities[c.aim]:
        if b not in q.buildings and c.research>=TECH_GATE[b]:return b
    if c.aim=="Science" and c.research>=game.cfg["science_target"] and "workshop" in q.buildings and "university" in q.buildings and c.parts<game.cfg["science_parts"]: return "spaceship"
    if c.aim=="Domination" and len(c.army)<min(48,4+3*len(c.cities)):return wave3.unit_order(c,q)
    if c.ability not in RESTRICT_FOUND and not (c.ability=="viltrum" and wave3.quarantine(c)) and len(c.cities)<7 and q.population>=4 and c.gold>=45 and not game.at_war(c.id) and game.turn>=70:
        return "settler"
    return wave3.unit_order(c,q) if len(c.army)<min(24,2+2*len(c.cities)) else "grow" if c.ability=="fleshborn" else "wealth"

def step(game,c,q):
    if q.occupation>0:q.occupation-=1
    q.specialists=int("library" in q.buildings and q.population>=4)+int("university" in q.buildings and q.population>=7)
    q.happiness=3-q.population*.18-len(c.cities)*.18-(1.5 if q.occupation else 0)
    if c.ability=="kingdoms" and "walls" in q.buildings:q.happiness+=1
    q.happiness+=wave5.happiness(game,c,q)
    p=q.population
    if q.queue=="grow":q.queue=""
    q.queue=q.queue or choose(c,q,game)
    if q.state.get("tracked_order")!=q.queue:
        q.state["tracked_order"]=q.queue;q.state["queue_turns"]=0
    q.state["queue_turns"]=q.state.get("queue_turns",0)+1
    y={"food":(1.3+p*.35)*q.quality+(.65 if "granary" in q.buildings else 0),
       "production":(.7+p*.23)*q.quality+(.65 if "workshop" in q.buildings else 0),
       "gold":(.65+p*.14+(.6 if "market" in q.buildings else 0))*c.trait("economy"),
       "science":(.024+p*.010+(.022 if "library" in q.buildings else 0)+.025*q.specialists)*c.trait("science"),
       "culture":(.065+p*.028+(.05 if "temple" in q.buildings else 0))*c.trait("culture"),
       "faith":.12 if "temple" in q.buildings else 0}
    # Ability city bonuses use abstract yield units; normalize science/culture.
    raw_science,raw_culture=y["science"],y["culture"]
    city_yields(game,c,q,y)
    y["science"]=raw_science+(y["science"]-raw_science)*.035
    y["culture"]=raw_culture+(y["culture"]-raw_culture)*.18
    apply_percent(game,c,q,y)
    wave2.percent(game,c,q,y)
    wave3.percent(game,c,q,y)
    wave4.percent(game,c,q,y)
    wave5.percent(game,c,q,y)
    scale=(.65 if q.occupation else 1)*(.8 if q.happiness<0 and c.ability!="fleshborn" else 1)
    food=max(0,y["food"]-.28*p)*scale
    if c.ability=="fleshborn":
        # Mutually exclusive native growth/project modes; separate modeled food ledger.
        if p<4 or (p<12 and not game.at_war(c.id) and game.turn%30<8):
            q.food+=food
        else:
            factor=1.15 if q.queue=="army" else 1.30 if q.queue=="settler" else 1.35
            if q.queue not in ("wealth","grow"):q.production+=food/factor
            else:q.food+=food
    else:
        q.food+=food;q.production+=y["production"]*scale
    if q.food>=20+7*p and p<30 and not (c.ability=="viltrum" and wave3.quarantine(c)):
        q.food-=20+7*p;q.population+=1;on_growth(game,c,q)
    c.gold+=y["gold"]*scale;c.faith+=y["faith"]*scale
    c.research+=y["science"]*scale*game.cfg.get("science_rate",1)*(1.12 if c.aim=="Science" else .83)/(1+game.cfg["city_tech_penalty"]*max(0,len(c.cities)-1))
    c.culture+=y["culture"]*scale
    c.tourism+=y["culture"]*scale*game.cfg.get("culture_rate",1)*max(0,min(2,(c.research-25)/55))*(1.65 if c.aim=="Culture" else .55)
    if c.ability=="yesterday" and c.era>=4 and "monument" in q.buildings:c.tourism+=(q.state.get("keepsakes",0)//2)*.18*scale
    if c.ability=="filthy" and "broadcast" in q.buildings:c.tourism+=2*.18*scale
    order=q.queue
    cost=BUILDINGS.get(order,{"army":55,"settler":80,"spaceship":game.cfg.get("spaceship_cost",45),"wealth":25}.get(order,100))
    cost=wave3.cost(c,order,wave2.order_cost(c,q,order,cost))
    if c.ability=="yesterday" and order=="monument":cost=40
    if order=="urgal_rusher":cost=80
    if q.production>=cost:
        q.production-=cost;q.queue=""
        wave2.on_complete(game,c,q,order,cost,order in BUILDINGS)
        q.state["tracked_order"]="";q.state["queue_turns"]=0
        if order in BUILDINGS:
            q.buildings.add(order);on_build(game,c,q,order,cost);wave3.on_build(game,c,q,order);wave4.on_build(game,c,q,order);wave5.on_build(game,c,q,order)
        elif order=="urgal_rusher":
            if len(c.army)<max(3,min(48,2+3*len(c.cities))):wave5.train(game,c,q,order)
        elif order in wave3.SPECIAL:
            if len(c.army)<max(3,min(48,2+3*len(c.cities))):wave3.on_train(c,q,wave3.train(game,c,q,order))
        elif order=="army":
            if len(c.army)<max(3,min(48,2+3*len(c.cities))):
                kind=game.rng.choices(["infantry","ranged","siege"],weights=[5,3,3 if c.aim=="Domination" else 1])[0]
                u=game.add_unit(c,q,kind,15*c.trait("military"))
                wave2.tag_unit(c,u);wave3.on_train(c,q,u);wave4.on_train(game,c,q,u);wave5.on_train(game,c,q,u)
        elif order=="settler":
            if c.ability=="viltrum" and wave3.quarantine(c):q.production+=cost*.5
            elif not game.found(c,q):q.production+=cost*.5
            elif c.ability=="fleshborn":q.population=max(1,q.population-1)
            elif c.ability=="roman":q.population=max(1,q.population-2)
        elif order=="spaceship":c.parts=min(game.cfg["science_parts"],c.parts+4)
        elif order=="wealth":c.gold+=12
