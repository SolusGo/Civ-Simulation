"""Wave IV: source-derived contracts; native tactical events remain abstract."""
import math

KEYS={"relentless","rouls","capano","dual","sky","firstnight","lastcity","paradise","filthy","messi","kingdoms","shattered"}
EXTRA={"rouls":["hospital","choir"],"capano":["armory"],"dual":["armory"],"firstnight":["monument"],"paradise":["amphitheater"],"filthy":["broadcast"],"messi":["garden"],"lastcity":["refugeebarracks","residential","shelter"],"shattered":["monument"]}
BUILDINGS={"hospital":90,"choir":100,"monument":25,"broadcast":95,"refugeebarracks":40,"residential":70,"shelter":100}
GATES={"hospital":70,"choir":28,"monument":0,"broadcast":84,"refugeebarracks":10,"residential":28,"shelter":56}
def clamp(v,lo,hi):return min(hi,max(lo,v))
def grant(c,science=0,culture=0):
    c.research+=science*.035;c.culture+=culture*.18
def add(s,key,n):s[key]=s.get(key,0)+n
def memory(c,key,science=0,culture=0):
    m=c.state.setdefault("memories",{})
    if key not in m:
        m[key]=c.era;grant(c,science*3,culture*3)
def anima_cap(c):return 7 if any("choir" in q.buildings for q in c.cities) else 5
def anima(c,n):c.state["anima"]=min(anima_cap(c),c.state.get("anima",0)+n)
def joy(game,c,n):
    s=c.state
    if game.turn<s.get("beyond_until",0):return
    s["joy"]=min(100,s.get("joy",0)+n)
    if s["joy"]==100:s["beyond_until"]=game.turn+6
def chapter(c,thresholds,eras,key):
    n=c.state.get(key,0)
    return sum(n>=v and c.era>=e for v,e in zip(thresholds,eras))

def lastcity_tick(game,c):
    s=c.state;q=c.capital()
    if not q:return
    t=game.turn
    s.setdefault("provisions",45);s.setdefault("morale",65);s.setdefault("ration","standard")
    b=q.buildings;s["housing"]=12+6*("granary" in b)+4*("refugeebarracks" in b)+8*("residential" in b)+10*("shelter" in b)
    if t>=s.get("ration_ready",0):
        stock=s["provisions"]
        s["ration"]="emergency" if stock<12 else "strict" if stock<35 else "generous" if stock>150 else "standard"
        s["ration_ready"]=t+15
    multiplier,change={"standard":(1,0),"generous":(1.5,.3),"strict":(.75,-.4),"emergency":(.5,-.9)}[s["ration"]]
    income=4+2*("granary" in b)
    # No improvement or expert assignment graph yet; do not invent their income.
    expense=math.ceil(math.ceil(q.population*.6+len(c.army)*.4)*multiplier)
    s["provisions"]=clamp(s["provisions"]+income-expense,0,200)
    crowd=max(0,q.population-s["housing"])
    crowd_loss=2.5 if crowd>=6 else 1.2 if crowd>=3 else .4 if crowd else 0
    s["morale"]=clamp(s["morale"]+(change-crowd_loss)/3,0,100)
    if s["provisions"]==0:
        add(s,"shortage",1);s["morale"]=max(0,s["morale"]-.3)
    else:s["shortage"]=max(0,s.get("shortage",0)-2)

def government_tick(game,c):
    # Political choices are pilot approximations, not native political events.
    k=c.ability;s=c.state;t=game.turn
    if k=="shattered":
        s.setdefault("authority",82)
        if t%15==0:
            for q in c.cities:
                if q==c.capital():continue
                a=q.state
                if "governor" not in a:
                    a["governor"]=["loyalist","militarist","merchant","populist","ambitious"][q.id%5];a["loyalty"]=70
                delta=2*int("monument" in q.buildings)+int(any(u.city==q.id for u in c.army))+int(s["authority"]>=60)-2*int(game.at_war(c.id))-2*int(len(c.cities)>5+2*c.era)
                a["loyalty"]=clamp(a["loyalty"]+clamp(delta,-8,8),0,100)
            if t%30==0 and c.capital() and "monument" in c.capital().buildings:s["authority"]=min(100,s["authority"]+1)
        c.gold=max(0,c.gold-max(0,len(c.cities)-1))
    if k=="kingdoms":
        for q in c.cities:
            a=q.state
            target=2+sum(q.population>=v for v in (4,7,10,14,19))
            houses=a.setdefault("houses",[])
            if not houses:houses.extend({"id":i,"loyalty":70,"influence":1} for i in range(2))
            elif len(houses)<target and t%15==0:houses.append({"id":len(houses),"loyalty":70,"influence":1})
            if not houses:continue
            if t%15==0:
                for h in houses:
                    h["loyalty"]=clamp(h["loyalty"]+(1 if "walls" in q.buildings else 0)-(2 if game.at_war(c.id) else 0),0,100)
            a["stability"]=clamp(sum(h["loyalty"]*h["influence"] for h in houses)/sum(h["influence"] for h in houses)+5*("walls" in q.buildings),0,100)
        s["stability"]=sum(q.state.get("stability",70) for q in c.cities)/max(1,len(c.cities))
        if s["stability"]<45 and t>=s.get("civil_until",0) and t>=s.get("civil_ready",0):
            s["civil_until"]=t+60;s["civil_ready"]=t+90
            game.log("ability",c.name+" enters a modeled civil war",[c.id])

def tick(game,c):
    k=c.ability;s=c.state;t=game.turn
    if k=="rouls":
        if t%10==0 and s.get("anima",0)==0 and any("hospital" in q.buildings for q in c.cities):anima(c,1)
        s["anima"]=min(anima_cap(c),s.get("anima",0))
    if k=="sky":
        if s.get("beyond_until",0) and t>=s["beyond_until"]:s["beyond_until"]=0;s["joy"]=25
        for q in c.cities:
            if "barracks" in q.buildings and any(u.city==q.id for u in c.army):
                add(q.state,"practice_turns",1)
                if q.state["practice_turns"]%3==0:joy(game,c,1)
    if k=="firstnight":
        if c.capital():memory(c,"night",5,5)
        if len(c.cities)>=2:memory(c,"world",0,15)
        prior=s.get("recall_era",0);current=c.era
        for era in range(prior+1,current+1):
            n=sum(3*(era-born) for born in s.get("memories",{}).values() if born<era)
            grant(c,n*3,n*3)
        s["recall_era"]=current
    if k=="relentless":
        seen=s.setdefault("pop_milestones",[])
        for n in (12,24,36):
            if n not in seen and any(q.population>=n for q in c.cities):seen.append(n);add(s,"ambition",6)
        s["chapter"]=chapter(c,[60,135,240,360,495,645,825],[0,1,3,4,5,6,7],"ambition")
    if k=="messi":
        s["chapter"]=chapter(c,[25,55,90,130,180,240],[0,1,3,4,5,6],"legacy")
        if c.alliances and c.era not in s.setdefault("alliance_eras",[]):s["alliance_eras"].append(c.era);add(s,"legacy",3)
    if k=="paradise":
        if c.alliances and c.era not in s.setdefault("alliance_eras",[]):s["alliance_eras"].append(c.era);add(s,"dreams",2)
        if c.capital() and s.get("dreams",0)>=6 and c.era not in s.setdefault("magic_eras",[]):
            # Select defense/production Moment; no fake research or GP event.
            s["dreams"]-=6;s["magic_eras"].append(c.era);c.capital().state["magic_until"]=t+24
    if k=="lastcity":lastcity_tick(game,c)
    if k in ("kingdoms","shattered"):government_tick(game,c)
    if k=="filthy":
        ledger=s.setdefault("filth",{});contact=set()
        for o in game.civs:
            if not o.alive or o.id==c.id:continue
            q=o.capital()
            if not q:continue
            near=any("market" in z.buildings and math.hypot(z.x-q.x,z.y-q.y)<=18 for z in c.cities)
            familiar=c.tourism>=.3*max(1,o.culture*.8+75)
            key=str(q.id)
            if near or familiar:contact.add(key)
            if (near and t%6==0) or (familiar and t%10==0):ledger[key]=min(5,ledger.get(key,0)+1)
        if t%10==0:
            for key in list(ledger):
                if key not in contact:ledger[key]=max(0,ledger[key]-1)

def city(game,c,q,y):
    k=c.ability;s=c.state;b=q.buildings;t=game.turn
    if k not in KEYS:return False
    if k=="relentless":
        if "barracks" in b:y["production"]+=1+int(s.get("chapter",0)>=2);y["culture"]+=1
        if q==c.capital() and s.get("chapter",0)>=1:y["food"]+=1;y["production"]+=1
    if k=="rouls":
        if q==c.capital():y["science"]+=1
        if "hospital" in b:y["science"]+=2;y["production"]+=2
    if k=="capano" and "armory" in b:y["science"]+=2;y["culture"]+=2
    if k=="dual":
        count=sum(x in b for x in ("barracks","armory","temple"));y["production"]+=count;y["faith"]+=count
        if "armory" in b:y["faith"]+=3;y["production"]+=2
    if k=="sky" and "barracks" in b:y["culture"]+=1;y["science"]+=1
    if k=="firstnight" and "monument" in b:
        y["culture"]+=2
        if q==c.capital() and "home_era" in q.state:y["culture"]+=min(3,max(0,(c.era-q.state["home_era"])//2))
    if k=="paradise":
        if q==c.capital():y["culture"]+=3
        if "amphitheater" in b:y["culture"]+=1
    if k=="messi":
        if "garden" in b:y["culture"]+=1;y["food"]+=q.specialists//2
        if q==c.capital() and s.get("chapter",0)>=1:y["food"]+=1;y["production"]+=1
        if q==c.capital() and s.get("chapter",0)>=2:y["science"]+=q.specialists
    if k=="kingdoms" and "walls" in b:y["production"]+=2
    if k=="shattered" and "monument" in b:y["gold"]+=1
    return True

def percent(game,c,q,y):
    k=c.ability;s=c.state;t=game.turn
    if k=="dual" and any("temple" in z.buildings or "barracks" in z.buildings or "armory" in z.buildings for z in c.cities):
        y["production"]*=1+.01*min(5,len(game.enemies(c.id)))
    if k=="paradise" and t<q.state.get("magic_until",0):y["production"]*=1.2
    if k=="lastcity":
        morale=s.get("morale",65)
        y["production"]*=1.10 if morale>=80 else 1 if morale>=60 else .95 if morale>=40 else .85 if morale>=20 else .7
        # Modify surplus only, not gross food.
        consumption=.28*q.population
        surplus=max(0,y["food"]-consumption)
        mult={"generous":1.15,"standard":1,"strict":.85,"emergency":.65}[s.get("ration","standard")]
        if s.get("provisions",45)==0:mult*=.4
        y["food"]=min(y["food"],consumption)+surplus*mult
    if k=="kingdoms" and t<s.get("civil_until",0):
        for key,f in {"food":.75,"production":.7,"gold":.8,"science":.85}.items():y[key]*=f
    if k=="shattered":
        g=q.state.get("governor")
        if g=="loyalist":y["gold"]*=1.05
        if g=="merchant":y["gold"]*=1.10
        if g=="militarist" and q.queue=="army":y["production"]*=1.10
        if g=="populist":y["food"]*=1.10
        if g=="ambitious":y["production"]*=1.10

def on_build(game,c,q,b):
    if c.ability=="firstnight" and b=="monument":
        memory(c,"shelter",0,10)
        if q==c.capital():q.state.setdefault("home_era",c.era)
    if c.ability=="paradise" and b=="amphitheater":
        if c.era not in c.state.setdefault("potrero_eras",[]):c.state["potrero_eras"].append(c.era);add(c.state,"dreams",1)

def on_train(game,c,q,u):
    if not u:return
    k=c.ability
    if k=="rouls":
        if c.era>=3 and u.kind=="infantry":u.promotions.add("hollowhound")
        if "hospital" in q.buildings and game.rng.random()<.25:anima(c,1)
        if "choir" in q.buildings:u.xp+=5
    if k=="dual":
        if "temple" in q.buildings and ({"barracks","armory"}&q.buildings):u.promotions.add("zeal")
        if "armory" in q.buildings:u.xp+=5
        if c.era>=2 and u.kind=="infantry":u.promotions.add("templar")
    if k=="relentless":
        if "barracks" in q.buildings:u.promotions.add("sporting")
        if c.state.get("chapter",0)>=2:u.xp+=5
    if k=="sky" and c.state.get("joy",0)>=50:u.xp+=5
    if k=="shattered" and c.era==0 and u.kind=="infantry":u.promotions.add("legion")
    if k=="filthy" and c.era>=4 and u.kind=="infantry":u.promotions.add("peace_lord")

def upgrade(c,u):
    if c.ability=="relentless":u.state["reinvention"]=min(4 if c.state.get("chapter",0)>=6 else 3,u.state.get("reinvention",0)+1)

def capture(game,c,q,former):
    s=c.state
    if c.ability=="relentless" and q.capital and q.founder!=c.id:
        seen=s.setdefault("ambition_capitals",[])
        if q.founder not in seen:seen.append(q.founder);add(s,"ambition",18)
    if c.ability=="shattered":
        seen=s.setdefault("authority_sites",[]);key=[q.x,q.y]
        if key not in seen:seen.append(key);s["authority"]=min(100,s.get("authority",82)+4)
    b=game.civs[former]
    if b.ability=="shattered":b.state["authority"]=max(0,b.state.get("authority",82)-(20 if q.capital and q.founder==b.id else 8))

def unit_factor(game,c,u,attack,target,opponents,allies):
    k=c.ability;s=c.state;t=game.turn;f=1
    if k=="relentless":f*=1+.02*u.state.get("reinvention",0)
    if k=="rouls" and "hollowhound" in u.promotions:f*=1+.03*min(5,max(0,len(allies)-1))
    if k=="capano" and attack and opponents:
        p=u.state.get("beta",{})
        if p.get("target")==opponents[0].id:f*=1+.05*min(4,p.get("count",0))
    if k=="dual":
        if not attack and "zeal" in u.promotions:f*=1.10
        if attack and "templar" in u.promotions and any(v.hp<50 for v in opponents):f*=1.20
        if any({"temple","barracks","armory"}&q.buildings for q in c.cities):f*=1+.02*min(5,len(game.enemies(c.id)))
    if k=="sky" and attack and t<s.get("beyond_until",0):f*=1.15
    if k=="messi" and len(allies)>=3:f*=1.08 if s.get("chapter",0)>=3 else 1.05
    if k=="lastcity" and not attack and target==c.capital():f*=1.15*(1.05 if s.get("morale",65)>=80 else 1)
    if k=="kingdoms" and t<s.get("civil_until",0):f*=.85
    if k=="shattered" and not attack and "legion" in u.promotions and s.get("authority",82)>=60:f*=1.15
    return f

def after_battle(game,c,units,opponents,dead,attack):
    live=[u for u in units if u in c.army];k=c.ability;s=c.state;t=game.turn
    if k=="rouls":anima(c,len(dead))
    if k=="sky":
        for u in live:
            if u.state.get("joy_combat_turn")!=t:
                u.state["joy_combat_turn"]=t;joy(game,c,2)
                if s.get("joy",0)>=50:u.xp+=.15
    if k=="relentless":
        if s.get("ambition_turn")!=t:s["ambition_turn"]=t;s["ambition_kills"]=0
        for v in dead:
            if live and v.strength>=live[0].strength and s["ambition_kills"]<3:add(s,"ambition",1);add(s,"ambition_kills",1)
    if k=="shattered" and not attack and dead:
        if s.get("defense_turn")!=t:s["defense_turn"]=t;s["defense_paid"]=0
        n=min(len(dead),2-s["defense_paid"]);s["authority"]=min(100,s.get("authority",82)+n);add(s,"defense_paid",n)
    if k=="capano" and attack and opponents:
        v=opponents[0]
        for i,u in enumerate(live):
            p=u.state.get("beta",{})
            same=p.get("target")==v.id
            if v in dead:
                if i==0 and same and p.get("count",0)>=4 and p.get("qualifies"):
                    u.hp=min(100,u.hp+25);u.xp+=10;add(s,"sends",1)
                    # Exact native SEND reward formula not mapped; no invented yields.
                u.state.pop("beta",None)
            else:u.state["beta"]={"target":v.id,"count":min(4,p.get("count",0)+1) if same else 1,"qualifies":p.get("qualifies",False) if same else v.strength>=u.strength}
    for i,v in enumerate(dead):
        if not live:break
        u=live[i%len(live)]
        if k=="relentless":u.hp=min(100,u.hp+3*u.state.get("reinvention",0))
        if k=="dual" and "zeal" in u.promotions:u.hp=min(100,u.hp+10)
        if k=="filthy" and "peace_lord" in u.promotions:add(s,"filthy_points",5)
        if k=="messi" and len(live)>=3:
            if s.get("assist_turn")!=t:s["assist_turn"]=t;s["assists_paid"]=0
            if s["assists_paid"]<2:
                add(s,"assists_paid",1);add(s,"legacy",1);grant(c,culture=clamp(math.floor(v.strength*.15),2,12))

def reconstruct(game,c,dead):
    """Restore identity only after resolving losses; no extra kill/reconstruction loop."""
    if c.ability!="rouls" or not c.alive or not c.cities:return
    s=c.state;t=game.turn
    if s.get("reconstruct_turn")!=t:s["reconstruct_turn"]=t;s["reconstructed_now"]=0
    for u in dead:
        if s["reconstructed_now"]>=2:break
        if u.role or u.kind in ("naval","air","fighter","destroyer","testudon") or u.return_turn>=0 or u.state.get("returned_turn")==t:continue
        free="hollowhound" in u.promotions and t>=s.get("second_skin_ready",0)
        if u in c.army:continue
        if not free and s.get("anima",0)<1:continue
        if free:s["second_skin_ready"]=t+15
        else:s["anima"]-=1
        q=next((q for q in c.cities if q.id==u.city),c.capital() or c.cities[0])
        u.city=q.id;u.hp=50;u.immobilized_until=t+1;u.state["returned_turn"]=t;c.army.append(u)
        add(s,"reconstructed_now",1);add(s,"reconstructions",1)
