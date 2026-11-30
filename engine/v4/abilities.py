"""Event-driven civilization controllers. All effects are strategic proxies.

Events are unique simulation actions, not native CP callbacks. Conditional
building and terrain rules use city state; unsupported native mechanics stay
disabled. Numeric proxy coefficients need empirical calibration.
"""
from collections import Counter

# Every roster entry has a named controller. These rules model recurring city
# conditions separately from legacy strategy traits; more complex state is below.
# tuple: yield, amount, condition. Amounts are per city per model turn.
CITY_RULES = {
"paradise":("culture",.36,"specialist"), "relentless":("production",.22,"barracks"),
"rouls":("production",.22,"barracks"), "luna":("production",.35,"connected"),
"terra":("science",.30,"specialist"), "capano":("science",.35,"hill"),
"filthy":("culture",.28,"market"), "dual":("faith",.35,"temple"),
"roman":("food",.35,"connected"), "messi":("culture",.35,"specialist"),
"sky":("culture",.25,"plains"), "firstnight":("science",.24,"library"),
"viltrum":("production",.2,"barracks"), "token":("science",.40,"library"),
"sol":("science",.55,"specialist"), "kingdoms":("production",.25,"walls"),
"shattered":("gold",.25,"connected"), "lastcity":("production",.45,"walls"),
"boundless":("science",.45,"library"), "pigeons":("gold",.45,"connected"),
"indigo":("production",.18,"barracks"), "mcpvp":("production",.25,"barracks"),
"children":("faith",.4,"temple"), "twelfth":("science",.45,"cycle"),
"circus":("culture",.5,"cycle"), "cats":("food",.3,"specialist"),
"saba":("gold",.35,"market"), "substitute":("production",.35,"cycle"),
"conical":("production",.35,"connected"), "bell":("culture",.25,"peace"),
"urgal":("production",.2,"barracks"), "jin":("gold",.35,"connected"),
"threshold":("production",.25,"walls"), "honeycomb":("food",.4,"grass"),
"laureate":("culture",.4,"specialist"), "t1":("production",.15,"barracks"),
"drafts":("science",.22,"library"), "lantern":("science",.35,"guarded_coast"),
"triumph":("production",.15,"barracks"), "freehold":("food",.3,"capital"),
"dominion":("production",.3,"capital"), "ultimate":("production",.2,"barracks"),
"softkitty":("culture",.45,"peace"), "library":("science",.5,"library"),
"phone":("science",.2,"capital"), "princedom":("culture",.25,"capital"),
"wealthy":("gold",.6,"market"), "browser":("culture",.2,"market"),
"boulder":("science",.32,"hill"), "azul":("production",.22,"barracks"),
"fleshborn":("food",.7,"always"), "jetstar":("gold",.5,"coast"),
"yesterday":("culture",.3,"old"), "colony":("science",.3,"walls"),
"kadamba":("production",.35,"jungle"), "white":("science",.5,"capital"),
"covenant":("culture",.35,"always"), "almost":("science",.3,"behind"),
"hollow":("science",.35,"hill"), "summer":("production",.55,"emergence"),
"timetable":("production",.30,"connected"), "candle":("culture",.35,"temple"),
"paleo":("science",.38,"library"), "lost":("culture",.3,"curios"),
"scarecrow":("food",.35,"grass"), "makuria":("culture",.3,"walls"),
"salt":("production",.3,"connected"), "ryukyu":("gold",.4,"coast"),
"mirror":("science",.3,"lessons"), "kites":("culture",.3,"plains"),
"postal":("science",.3,"market"), "carapace":("production",.35,"coast"),
"octopus":("science",.3,"enlightenment"), "fog":("science",.55,"marsh"),
"borrowed":("science",.25,"market"), "lichen":("food",.5,"cold"),
"glass":("food",.5,"desert"), "cartographers":("science",.3,"library"),
"muisca":("faith",.35,"hill"), "chairs":("culture",.4,"garrison"),
"chachapoya":("science",.35,"walls"), "holidays":("production",.45,"celebration"),
"qu":("science",.25,"workshop"), "arachnid":("production",.22,"capital"),
"scorpion":("science",.30,"barracks"), "werribee":("gold",.5,"market"),
"household":("food",.30,"granary"),
}
POSSESSORS={"freehold","dominion","ultimate","princedom","browser"}
HEROES={"freehold","dominion","princedom"}
RESTRICT_FOUND={"boundless","lastcity","white"}
RESTRICT_KEEP={"boundless","lastcity"}
STATEFUL=POSSESSORS | {"boundless","lastcity","white","qu","fleshborn","t1","arachnid","scorpion","household","werribee","covenant","viltrum","triumph","wealthy","drafts","lantern","mirror","candle","lost","phone","octopus","cartographers","yesterday"}

def qualifies(game,c,q,condition):
    if condition=="always": return True
    if condition in {"plains","grass","hill","coast","marsh","cold","desert","jungle"}: return q.terrain==condition
    if condition=="capital": return q.founder==c.id and q.capital
    if condition=="connected": return not q.capital and c.capital() is not None
    if condition=="specialist": return q.specialists>0
    if condition=="old": return q.population>=5
    if condition=="peace": return not game.at_war(c.id)
    if condition=="cycle": return game.turn%36<12
    if condition=="emergence": return game.turn%51>=39
    if condition=="behind": return max(o.research for o in game.civs)-c.research>=3
    if condition=="curios": return c.state.get("curios",0)>0
    if condition=="lessons": return c.state.get("lessons",0)>=3
    if condition=="enlightenment": return c.state.get("resolution")=="Enlightenment"
    if condition in {"garrison","guarded_coast"}:
        return (condition!="guarded_coast" or q.terrain=="coast") and any(u.city==q.id for u in c.army)
    if condition=="celebration": return q.happiness>=1 and game.turn%45<12
    return condition in q.buildings

def mark(c,key,amount=1):
    c.state[key]=c.state.get(key,0)+amount

def city_yields(game,c,q,y):
    key=c.ability
    yield_name,amount,condition=CITY_RULES[key]
    if qualifies(game,c,q,condition):
        y[yield_name]+=amount
        mark(c,"city_activations")
    if key=="fleshborn":
        # All production is paid from food, not conventional hammers.
        y["production"]=0.
    if key=="boundless" and q.capital:
        y["science"]+=min(2.0,c.state.get("workforce",0)*.025)
    if key=="qu":
        form=c.state.get("forms",{}).get(str(q.id))
        if form: y[form]+=.5
    if key=="almost":
        gap=max(o.research for o in game.civs)-c.research
        if gap>=6: y["science"]+=.3
    if key=="octopus":
        resolution=c.state.get("resolution")
        if resolution=="Prosperity": y["production"]+=.25; y["gold"]+=.25
        if resolution=="Enlightenment": y["culture"]+=.25
    if key=="summer" and game.turn%51<39: y["food"]+=.3
    return y

def combat_factor(game,c,attack):
    k=c.ability;s=c.state;t=game.turn
    f=1.
    if k=="triumph": f+=.02*s.get("momentum",0)
    if k=="viltrum": f*=.65 if 635<=t<=725 else 1.12
    if k=="white": f*=.72+min(.50,s.get("adaptation",0)*.012)+.04*c.era
    if k=="urgal" and t%160<32: f*=1.22
    if k=="jin" and 180<t<660: f*=1.15
    if k in {"lastcity","colony","carapace","threshold","chairs","chachapoya"} and not attack: f*=1.13
    if k=="summer" and t%51>=39: f*=1.20
    if k=="octopus" and s.get("resolution")=="Defence": f*=1.10
    if k=="mirror" and t<s.get("combat_until",0): f*=1.10
    if k=="arachnid": f*=1+.035*min(5,s.get("evolutions",0))
    if k=="scorpion": f*=1+.035*sum("ascendant" in u.promotions for u in c.army)
    return f

def on_build(game,c,q,building,cost):
    k=c.ability
    if k=="werribee": c.gold+=.2*cost;mark(c,"commissions",.2*cost)
    if k=="drafts":
        known=c.state.setdefault("classes",[])
        if building not in known:
            known.append(building);c.culture+=6;c.gold+=10;mark(c,"first_classes")
    if k=="white": mark(c,"adaptation")

def on_growth(game,c,q):
    if c.ability=="werribee":
        high=c.state.setdefault("pop_high",{})
        key=str(q.id)
        if q.population>high.get(key,1):
            high[key]=q.population
            if game.rng.random()<.35:
                reward=2*q.population*(1+c.era*.5)
                c.gold+=reward;mark(c,"sales",reward)

def on_battle(game,winner,loser,losses):
    if losses<=0: return
    k=winner.ability
    if k=="qu": mark(winner,"biomass",losses)
    if k=="arachnid": mark(winner,"spawn",4*losses);mark(winner,"evolution",losses)
    if k=="triumph": winner.state["momentum"]=min(10,winner.state.get("momentum",0)+1)
    if k=="lost": winner.state["curios"]=min(4*len(winner.cities),winner.state.get("curios",0)+losses)
    if k=="white": mark(winner,"adaptation")
    if loser.ability=="white": mark(loser,"adaptation")
    if loser.ability=="mirror": loser.state["lessons"]=min(5,loser.state.get("lessons",0)+losses)

def on_capture(game,c,q):
    if c.ability=="qu" and not q.destroyed and c.state.get("biomass",0)>=3:
        c.state["biomass"]-=3
        c.state.setdefault("forms",{})[str(q.id)]="science" if c.aim=="Science" else "production"
    if q.destroyed:
        for other in game.civs:
            if other.alive and other.id!=q.founder and other.ability=="candle":
                other.state["flames"]=min(12,other.state.get("flames",0)+1)

def tick(game,c):
    k=c.ability;s=c.state;t=game.turn
    if k=="boundless": s["workforce"]=min(80,c.cities[0].population*3)
    if k=="arachnid" and c.capital():
        mark(c,"spawn",2+min(2,sum("workshop" in q.buildings for q in c.cities)))
        if s.get("evolution",0)>=8 and s.get("evolutions",0)<5:
            s["evolution"]-=8;mark(c,"evolutions")
        cap=3+min(5,s.get("evolutions",0))
        if s["spawn"]>=45 and sum(u.kind=="brood" for u in c.army)<cap:
            s["spawn"]-=45;game.add_unit(c,c.capital(),"brood",15);mark(c,"broods_spawned")
    if k=="scorpion":
        slots=2+c.era//2+int(any("barracks" in q.buildings for q in c.cities))
        if t%6==0 and c.gold>=120+60*c.era and sum("ascendant" in u.promotions for u in c.army)<slots:
            eligible=[u for u in c.army if u.kind=="infantry" and "ascendant" not in u.promotions]
            if eligible:
                u=max(eligible,key=lambda u:u.xp);u.promotions.add("ascendant");c.gold-=120+60*c.era;mark(c,"designations")
        for u in c.army:
            if "ascendant" in u.promotions and c.era>=1 and u.xp>=30 and "branch" not in u.promotions:
                u.promotions.add("branch");u.strength*=1.15;mark(c,"mutations")
            if "branch" in u.promotions and c.era>=4 and u.xp>=100 and "apex" not in u.promotions:
                u.promotions.add("apex");u.strength*=1.1;mark(c,"mutations")
    if k=="household" and game.at_war(c.id) and c.capital() and t>=s.get("recall_until",0):
        injured=[u for u in c.army if u.hp<45]
        if len(injured)>=2:
            for u in c.army:
                u.city=c.capital().id;u.hp=100;u.immobilized_until=t+(1 if "granary" in c.capital().buildings else 2)
            s["recall_until"]=t+20;mark(c,"recalls");game.log("ability",c.name+" uses Dinnertime!",[c.id])
    if k=="covenant" and t%3==0:
        c.faith+=10;c.culture+=.9*(c.era+1);mark(c,"successful_reviews")
    if k=="octopus":
        s["resolution"]="Defence" if game.at_war(c.id) else ("Enlightenment" if c.aim=="Science" else "Prosperity")
    if k=="triumph" and t%10==0:s["momentum"]=max(0,s.get("momentum",0)-1)
    if k=="candle": c.culture+=.06*s.get("flames",0)
    if k=="mirror" and s.get("lessons",0)>=2 and t>=s.get("cooldown",0) and game.at_war(c.id):
        s["lessons"]-=2;s["combat_until"]=t+3;s["cooldown"]=t+10
    if k=="wealthy" and t>=100 and t%110==0:
        for donor in sorted((o for o in game.civs if o.alive and o.id!=c.id),key=lambda o:(-o.gold,o.id))[:2]:
            amount=donor.gold*.05 if donor.gold>=200 else 0
            donor.gold-=amount;c.gold+=amount;mark(c,"audited_gold",amount)
    if k=="phone" and t>=300 and t%45==0:
        rivals=[o.id for o in game.civs if o.alive and o.id!=c.id and o.id not in s.setdefault("phones",[])]
        if rivals:s["phones"].append(rivals[0]);c.gold+=8;c.research+=.08
    if k=="t1":
        roles=["Zeus","Oner","Faker","Gumayusi","Keria"]
        for u in c.army:
            if u.role and u.tier<c.era and c.gold>=40:
                c.gold-=40;u.tier+=1;mark(c,"upgrades")
        if t%30==0 and c.gold>=70:
            present={u.role for u in c.army}
            missing=[r for r in roles if r not in present]
            if missing:
                c.gold-=70;game.add_unit(c,c.capital() or c.cities[0],"infantry",18,role=missing[0]);mark(c,"replacements")
    if k in POSSESSORS and t>=s.get("possess_until",0):
        enemies=[game.civs[i] for i in game.enemies(c.id)]
        candidates=[(o,u) for o in enemies for u in o.army if not u.role and u.return_turn<0 and u.hp<75]
        if candidates and (k!="browser" or t%12==0):
            other,u=min(candidates,key=lambda p:(p[1].hp,p[1].id))
            other.army.remove(u);c.army.append(u);u.home_owner=other.id;u.owner=c.id
            u.return_turn=t+12;u.city=(c.capital() or c.cities[0]).id
            s["possess_until"]=t+30;mark(c,"possessions");game.log("ability",c.name+" possesses an enemy formation",[c.id,other.id])
