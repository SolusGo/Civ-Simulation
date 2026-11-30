"""Second source-guide fidelity tranche. Native yields/tech/terrain remain proxies."""
import math
from .fidelity import nearby, worked, connected

KEYS={"luna","terra","sol","roman","twelfth","children","cats","bell","drafts","triumph","lost","scarecrow","werribee","colony","kadamba","saba","hollow","pigeons"}
EXTRA={"cats":["garden"],"hollow":["amphitheater"],"saba":["watermill"],"pigeons":["caravansary"],"sol":["publicschool"]}
MODE={"library":"science","university":"science","publicschool":"science","market":"gold","harbor":"gold","temple":"culture","amphitheater":"culture","museum":"culture","workshop":"production","walls":"production","barracks":"production","armory":"production"}
CAT_CHAPTERS=[["Luna"],["Bonnie"],["Appa","Loki","Kuro"],["Oscar","Boomie"],["Charlotte","Sisi"],["Max"]]
CAT_FLAT={"Luna":{},"Bonnie":{"gold":1},"Appa":{"food":1,"production":1},"Loki":{"food":1},"Kuro":{"food":1,"gold":1},"Oscar":{"food":2},"Boomie":{"culture":1},"Charlotte":{"production":1},"Sisi":{},"Max":{"gold":1}}

def route_count(game,c,q):
    # Deterministic route-origin abstraction: city has a modeled connection
    # and one reachable peaceful destination, not a native Caravan simulation.
    if "market" not in q.buildings and "caravansary" not in q.buildings:return 0
    for other in game.civs:
        if not other.alive or other.id in game.enemies(c.id):continue
        for dest in other.cities:
            if dest.id!=q.id and math.hypot(dest.x-q.x,dest.y-q.y)<=18:
                return 1
    return 0

def city(game,c,q,y):
    k=c.ability;s=c.state; b=q.buildings; a=q.state;p=q.population;t=game.turn
    if k not in KEYS:return False
    if k=="luna" and "library" in b:y["production"]+=1
    elif k=="terra" and "market" in b:
        y["science"]+=1;y["culture"]+=1;y["production"]+=route_count(game,c,q)
    elif k=="sol":
        if "university" in b:y["science"]+=q.specialists;y["culture"]+=q.specialists//3
        if "publicschool" in b:y["science"]+=a.get("insight",0)//2
    elif k=="roman":
        y["gold"]+=p//2;y["science"]+=p//4;y["culture"]+=p//5
        if q.founder==c.id:y["gold"]+=1;y["culture"]+=2
    elif k=="twelfth" and "workshop" in b:
        y["culture"]+=1;y["production"]+=2*int(t>0 and t%6==0)
    elif k=="children":
        if "temple" in b:y["faith"]+=1;y["culture"]+=1
        if q==c.capital():
            grace=s.get("grace",0);y["faith"]+=grace;y["culture"]+=grace
            if t<s.get("address_until",0):y["faith"]+=2;y["food"]+=1
    elif k=="cats":
        cats={name for name,home in s.get("cat_homes",{}).items() if home==q.id}
        for name in cats:
            y["culture"]+=1
            for key,value in CAT_FLAT[name].items():y[key]+=value
        if "Luna" in cats and q==c.capital():y["culture"]+=1
        if "Bonnie" in cats and cats&{"Appa","Loki","Kuro","Oscar","Boomie"}:y["food"]+=1;y["gold"]+=1
        if "garden" in b:y["culture"]+=1;y["food"]+=int(bool(cats))
    elif k=="bell":
        quiet=s.get("quietude",0);y["culture"]+=quiet
        if "temple" in b:y["culture"]+=1;y["science"]+=quiet
    elif k=="drafts" and "workshop" in b:
        y["culture"]+=1;y["science"]+=min(3,len(b)//4)
    elif k=="triumph" and "barracks" in b:y["culture"]+=1
    elif k=="lost":
        n=s.get("curio_cities",{}).get(str(q.id),0)
        y["science"]+=n;y["culture"]+=n
        if "library" in b:y["culture"]+=n;y["gold"]+=n
    elif k=="scarecrow":
        # Farm inventory proxy: nearby grass/plains, capped by developed population.
        farms=min(p,nearby(game,q,"grass")+nearby(game,q,"plains"))
        y["culture"]+=2*int(farms>=3);y["production"]+=int(farms>=3);y["food"]+=2*int(farms>=6)
        if "granary" in b:y["culture"]+=1;y["gold"]+=min(3,farms//3)
    elif k=="werribee":
        improved=min(6,p,nearby(game,q,"grass")+nearby(game,q,"plains")+nearby(game,q,"hill"))
        y["gold"]+=improved
        if "market" in b:y["gold"]+=p//3+min(p,nearby(game,q,"grass")+nearby(game,q,"plains"))
    elif k=="colony":
        nodes=a.get("nodes",0)
        if "library" in b:y["science"]+=nodes
        # Node improvement output counted once per modeled worked node.
        y["production"]+=min(p,nodes);y["science"]+=min(p,nodes)
    elif k=="kadamba":
        if q.terrain=="coast":y["gold"]+=2;y["culture"]+=1
        if c.era>=2:y["production"]+=worked(game,q,"jungle",p)
    elif k=="saba":
        if q.terrain=="desert":y["culture"]+=1
        if "watermill" in b:y["food"]+=1;y["gold"]+=1
    elif k=="hollow":
        if q.terrain=="hill":y["production"]+=1
        if "amphitheater" in b:y["culture"]+=1
        # Mountain-specific effects omitted: world terrain has no mountains.
    elif k=="pigeons":
        n=route_count(game,c,q);y["science"]+=n*(3 if c.era>=3 else 2);y["culture"]+=n*(3 if c.era>=3 else 2)
        if "caravansary" in b:y["culture"]+=1;y["production"]+=2*int(n>0)
    return True

def percent(game,c,q,y):
    k=c.ability;s=c.state;a=q.state;t=game.turn
    if k=="terra" and t<a.get("mode_until",0):
        mode=a.get("mode")
        if mode in y:y[mode]*=1.08 if mode=="culture" else 1.10
        if mode=="culture":y["faith"]*=1.08
    if k=="twelfth" and t>0 and t%6==0:y["production"]*=1.75;y["science"]*=1.5
    if k=="roman" and t<a.get("opening_until",0):y["food"]*=1.5
    if k=="children" and t<s.get("seek_until",0):y["culture"]*=1.15
    if k=="triumph" and q.queue=="army":
        m=s.get("momentum",0);y["production"]*=1+.04*m+.10*int(m>=4 and "barracks" in q.buildings)
    if k=="werribee":
        factor=(.10 if q.population>=10 else .05) if connected(c,q) else 0
        y["gold"]*=1+factor;y["production"]*=1+factor
        if t<a.get("sale_until",0):y["production"]*=1.10
        if "market" in q.buildings and q.queue not in ("army","settler","spaceship","wealth","grow") and y["food"]>.28*q.population:y["production"]*=1.10
    if k=="colony":y["science"]*=1+.01*a.get("nodes",0)
    if k=="cats" and s.get("cat_homes",{}).get("Bonnie")==q.id:y["production"]*=1.05

def order_cost(c,q,order,cost):
    if c.ability=="luna":
        if order=="settler":return math.floor(cost*.9)
        if order=="library":return math.floor(cost*.85)
    if c.ability=="roman" and order=="settler":return math.floor(cost*1.6)
    return cost

def on_complete(game,c,q,order,cost,building):
    k=c.ability;a=q.state;s=c.state
    if k=="luna" and (building or order=="army"):
        refund=max(1,math.floor(cost*.10));q.production+=refund;s["refunded_production"]=s.get("refunded_production",0)+refund
    if k=="terra" and building and order in MODE:
        a["mode"]=MODE[order];a["mode_until"]=game.turn+10
    if k=="sol" and building and a.get("queue_turns",0)>=4:
        rate=min(.24,.12+.02*(a["queue_turns"]-4))
        native=max(1,math.floor(cost*rate));c.research+=native*.035
        s["deliberation_science"]=s.get("deliberation_science",0)+native
    if k=="drafts" and building:
        known=s.setdefault("classes",[])
        if order not in known:
            known.append(order);c.culture+=36*.18;c.gold+=60
    if k=="werribee" and building:
        known=a.setdefault("commissioned",[])
        if order not in known:
            known.append(order);amount=math.floor(cost*.20);c.gold+=amount;s["commissions"]=s.get("commissions",0)+amount

def on_growth(game,c,q):
    if c.ability!="werribee":return
    a=q.state
    if q.population<=a.get("high_pop",1):return
    a["high_pop"]=q.population
    if "market" in q.buildings:c.gold+=10*q.population
    # Guide excerpt does not specify probability; preserve prior 35% pilot assumption.
    if game.rng.random()<.35:
        reward=math.floor(20*q.population*[1,1,1.5,2,2.5,3,3.5,4][c.era])
        c.gold+=reward;a["sale_until"]=game.turn+15
        c.state["sales"]=c.state.get("sales",0)+reward

def tick(game,c):
    k=c.ability;s=c.state;t=game.turn
    if k=="children" and c.capital() and t>=s.get("prayer_ready",1):
        q=c.capital();stage=s.get("prayer_stage",0);era=c.era+1
        if stage==0:s["address_until"]=t+15
        elif stage==1:c.faith+=10*era
        elif stage==2:s["seek_until"]=t+15
        elif stage==3:q.food+=8*era;q.production+=8*era
        elif stage==4:s["repent_until"]=t+15
        elif stage==5:s["protection_until"]=t+15
        else:
            s["golden_age_points"]=s.get("golden_age_points",0)+(45 if s.get("grace",0)>=7 else 20)*era
            s["grace"]=min(7,s.get("grace",0)+1);c.faith+=10*sum("temple" in z.buildings for z in c.cities)
        s["prayer_stage"]=(stage+1)%7;s["prayer_ready"]=t+15
        game.log("ability",c.name+" completes prayer stage "+str(stage+1),[c.id])
    if k=="cats":
        homes=s.setdefault("cat_homes",{});recovery=s.setdefault("cat_recovery",{})
        for name,home in list(homes.items()):
            if not any(q.id==home for q in c.cities):
                del homes[name];recovery[name]=t+9
        for name in [x for era in CAT_CHAPTERS[:c.era+1] for x in era]:
            if name in homes or t<recovery.get(name,0):continue
            available=[q for q in c.cities if sum(v==q.id for v in homes.values())<3]
            if available:
                q=min(available,key=lambda q:(q.id!=getattr(c.capital(),"id",-1) if name=="Luna" else sum(v==q.id for v in homes.values()),q.id))
                homes[name]=q.id
    if k=="bell":
        if game.at_war(c.id):
            if not s.get("bell_war",False):
                s["toll"]=s.get("quietude",0);s["toll_until"]=t+5
            s["bell_war"]=True;s["peace_turns"]=0;s["quietude"]=0
            if t>=s.get("toll_until",0):s["toll"]=0
        else:
            s["bell_war"]=False;s["toll"]=0;s["peace_turns"]=s.get("peace_turns",0)+1;s["quietude"]=min(3,s["peace_turns"]//5)
    if k=="triumph" and t>1 and s.get("last_victory",-1)<t-1:s["momentum"]=max(0,s.get("momentum",0)-1)
    if k=="colony":
        for q in c.cities:
            a=q.state
            if a.get("nodes",0)<6:
                a["node_timer"]=a.get("node_timer",0)+1
                if a["node_timer"]>=90:a["nodes"]=a.get("nodes",0)+1;a["node_timer"]=0
    if k=="roman":
        for q in c.cities:
            if q.founder==c.id and "opening_until" not in q.state and not q.capital:q.state["opening_until"]=t+10

def victory(game,c,kills=0,q=None):
    if c.ability=="triumph":
        gain=kills
        if q is not None:
            seen=c.state.setdefault("conquered_sites",[]);site=[q.x,q.y]
            if site not in seen:seen.append(site);gain+=2
        if kills or q is not None:
            c.state["momentum"]=min(6,c.state.get("momentum",0)+gain);c.state["last_victory"]=game.turn
    if c.ability=="lost" and kills and q is not None:
        candidates=[x for x in c.cities if math.hypot(x.x-q.x,x.y-q.y)<=3]
        if candidates:
            city=min(candidates,key=lambda x:(math.hypot(x.x-q.x,x.y-q.y),x.id))
            ledger=c.state.setdefault("curio_cities",{});key=str(city.id);ledger[key]=min(4,ledger.get(key,0)+kills)

def unit_factor(game,c,u,attack,target):
    k=c.ability;t=game.turn;f=1.
    # Formation lineage is tracked from production, not inferred from the current tier.
    if k=="triumph" and "unbroken" in u.promotions and attack:f*=1.10
    if k=="hollow" and "chorus_sentinel" in u.promotions and not attack and target.terrain=="hill":f*=1.20
    if k=="saba" and "wadi_sentinel" in u.promotions and not attack and target.terrain=="desert":f*=1.15
    if k=="children" and not attack:
        f*=1+.15*int("keeper" in u.promotions)+.15*int(t<c.state.get("protection_until",0))
    if k=="twelfth" and not attack and "pendulum" in u.promotions:f*=1.15
    if k=="bell" and not attack:f*=1+.05*c.state.get("toll",0)+.15*int("bellwarden" in u.promotions)
    if k=="kadamba" and not attack:f*=1.10
    if k=="colony" and not attack and target.state.get("nodes",0)>0:
        f*=1.03*(1.08 if "swarm_host" in u.promotions else 1)
    return f

def tag_unit(c,u):
    if u.kind=="infantry" and c.era>=1:
        tags={"triumph":"unbroken","hollow":"chorus_sentinel","saba":"wadi_sentinel","children":"keeper","bell":"bellwarden","twelfth":"pendulum"}
        if c.ability in tags:u.promotions.add(tags[c.ability])
    if c.ability=="colony" and u.kind=="ranged" and c.era>=1:u.promotions.add("swarm_host")
