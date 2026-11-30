"""Wave V: final ten first-pass contracts. Strategic proxies, not native CP151."""
import hashlib
from collections import deque
import math
from .fidelity_wave4 import grant

KEYS={"mcpvp","urgal","jin","honeycomb","laureate","softkitty","phone","yesterday","cartographers","muisca"}
EXTRA={"jin":["pasture","dragonpavilion","wallbastion","warstable"],"laureate":["amphitheater"],"softkitty":["operahouse"],"phone":["bank"],"yesterday":["monument"]}
BUILDINGS={"pasture":38,"dragonpavilion":63,"wallbastion":100,"warstable":23,"operahouse":85,"bank":65}
GATES={"pasture":14,"dragonpavilion":28,"wallbastion":42,"warstable":14,"operahouse":56,"bank":56}
def add(s,key,n):s[key]=s.get(key,0)+n
def clamp(v,lo,hi):return min(hi,max(lo,v))
def memory(c,n):c.state["memories"]=min(100,c.state.get("memories",0)+n)
def potion_tick(game,c):
    s=c.state;t=game.turn
    old=s.get("potion_era",c.era)
    s.setdefault("potions",1);s["potions"]+=max(0,c.era-old);s["potion_era"]=c.era
    if t>=s.get("potion_ready",0) and s["potions"]>0 and game.at_war(c.id):
        eligible=[u for u in c.army if u.kind=="infantry" and not u.role and u.return_turn<0]
        if eligible:
            s["potions"]-=1;s["potion_until"]=t+12;s["potion_ready"]=t+18
            for u in eligible:u.state["potion_until"]=t+12
            add(s,"potions_used",1);game.log("ability",c.name+" drinks Strength II",[c.id])
def urgal_active(game,c,u):
    return u.owner==c.id and u.return_turn<0 and u.kind=="infantry" and game.turn<u.state.get("potion_until",0)

def jin_tick(game,c):
    s=c.state;t=game.turn
    cap=c.capital()
    if not cap:s["horses"]=0;return
    tier=sum(b in cap.buildings for b in ("pasture","dragonpavilion","wallbastion"))
    if tier==0:s["horses"]=0;return
    # Each completed Landmark supplies one ordinary site; the Pasture adds one.
    sites=s.setdefault("grasslands",[])
    desired=tier+int("pasture" in cap.buildings)
    while len(sites)<desired:sites.append({"horses":0,"next":t+15})
    interval={1:15,2:12,3:9}[tier]
    for site in sites[:desired]:
        if t>=site["next"]:site["horses"]=min(5,site["horses"]+1);site["next"]=t+interval
    s["horses"]=sum(x["horses"] for x in sites[:desired])
    stable=next((q for q in c.cities if ("warstable" in q.buildings or q==cap and "pasture" in q.buildings) and not q.occupation),None)
    # Gold price and local formation cap are explicit model proxies.
    price=math.ceil(145*.65)
    if stable and game.at_war(c.id) and s["horses"]>0 and c.gold>=price and len(c.army)<min(48,2+3*len(c.cities)) and t>=s.get("recruit_ready",0):
        site=next(x for x in sites[:desired] if x["horses"]>0)
        site["horses"]-=1;s["horses"]-=1;c.gold-=price
        u=game.add_unit(c,stable,"infantry",19);u.promotions.add("iron_pagoda");u.immobilized_until=t+1
        s["recruit_ready"]=t+3;add(s,"horse_recruits",1)

def mcpvp_tick(game,c):
    s=c.state;t=game.turn
    match=max(0,(t-1)//60)
    if s.get("match")!=match:
        s["match"]=match;s["match_kill_legacy"]=0;s["match_won"]=False;s["mode"]="Hardcore Games"
        add(s,"matches_started",1)
    # No tactical movement graph: Feast, CTF and Sabotage objectives stay unsupported.

def softkitty_tick(game,c):
    s=c.state;t=game.turn
    if t<s.get("song_ready",0) or t<s.get("recovery_until",0):return
    candidates=[o for o in game.civs if o.alive and o.id!=c.id and o.id not in game.enemies(c.id)]
    if not candidates:return
    # Model has no native approach state. Shared enemy is a friendship proxy;
    # held phone grievances and previous wars are guarded proxies.
    def terms(o):
        shared=set(game.enemies(c.id))&set(game.enemies(o.id))
        guarded=o.id in c.state.get("phones",[]) or tuple(sorted((o.id,c.id))) in game.peace
        factor,risk=(2,0) if shared else (.75,.25) if guarded else (1,.1)
        if s.get("ex")==o.id:factor*=1.25;risk=max(.15,risk)
        return factor,risk
    audience=max(candidates,key=lambda o:(terms(o)[0]*(1-terms(o)[1]),o.culture,-o.id))
    factor,risk=terms(audience);s["song_ready"]=t+45;add(s,"songs",1)
    if game.rng.random()<risk:
        s.setdefault("ex",audience.id);s["recovery_until"]=t+15;add(s,"backlashes",1)
        game.log("ability",c.name+" suffers song backlash",[c.id,audience.id]);return
    culture=30*(c.era+1)*3*factor;tourism=20*(c.era+1)*3*factor
    grant(c,culture=culture)
    targeted=s.setdefault("targeted_tourism",{});add(targeted,str(audience.id),tourism*.18)
    for j,owner in enumerate(game.cs_owners):
        if owner==audience.id:game.influence[c.id][j]+=5
    add(s,"successful_songs",1)

def phone_tick(game,c):
    s=c.state;t=game.turn
    if c.era<3:return # Renaissance espionage proxy
    phones=s.setdefault("phones",[]);mission=s.get("phone_mission")
    if mission:
        o=game.civs[mission["target"]];q=o.capital()
        if not o.alive or q is None or q.id!=mission["capital"]:
            s.pop("phone_mission",None);return
        if t>=mission["due"]:
            if o.id not in phones:phones.append(o.id);game.log("ability",c.name+" snatches a phone",[c.id,o.id])
            s.pop("phone_mission",None)
        return
    # One abstract Spy: 24-turn mission, no claim of native surveillance timing.
    candidates=[o for o in game.civs if o.alive and o.id!=c.id and o.capital() and o.id not in phones and t>=s.get("phone_protection",{}).get(str(o.id),0)]
    if candidates and len(phones)<21:
        o=min(candidates,key=lambda o:(o.threat,o.id))
        s["phone_mission"]={"target":o.id,"capital":o.capital().id,"due":t+24}

def return_phone(game,c,target):
    phones=c.state.setdefault("phones",[])
    if target not in phones:return False
    phones.remove(target);c.state.setdefault("phone_protection",{})[str(target)]=game.turn+90
    return True

def yesterday_tick(game,c):
    s=c.state;t=game.turn;prior=s.get("memory_era",c.era)
    for era in range(prior+1,c.era+1):
        s["activation_count"]=0
        for u in c.army:
            if "old_friend" in u.promotions:
                u.hp=min(100,u.hp+25);memory(c,1);u.state["years_together"]=min(6,u.state.get("years_together",0)+1)
        for q in c.cities:
            if "monument" in q.buildings and q.state.get("bedroom_era",era)<era and q.state.get("keepsakes",0)<4:
                add(q.state,"keepsakes",1);memory(c,2)
    s["memory_era"]=c.era
    if t>=s.get("melancholy_until",0):
        price=25+10*s.get("activation_count",0)
        if s.get("memories",0)>=price:
            s["memories"]-=price;add(s,"activation_count",1)
            s["reminiscence"]="military" if game.at_war(c.id) else "culture"
            s["reminiscence_until"]=t+24;s["melancholy_until"]=t+36
            game.log("ability",c.name+" begins a Reminiscence",[c.id])

def atlas_tick(game,c):
    s=c.state;t=game.turn
    q=c.capital()
    if not q:return
    # Dedicated abstract Pathfinder walks adjacent land; not a combat teleport.
    if s.get("atlas_exhausted") and s.get("atlas_pending",0)<10:return
    pos=s.setdefault("pathfinder",[q.x,q.y])
    seen=set(tuple(x) for x in s.get("atlas_seen",[]))
    x,y=pos
    def visible(x,y):
        return {(xx,yy) for yy in range(max(0,y-2),min(game.side,y+3)) for xx in range(max(0,x-2),min(game.side,x+3)) if game.terrain[yy][xx]!="water" and (xx-x)**2+(yy-y)**2<=4}
    if not seen:seen=visible(x,y) # starting reveal not eligible for rewards
    steps=[(xx,yy) for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if 0<=xx<game.side and 0<=yy<game.side and game.terrain[yy][xx]!="water"]
    if steps and not s.get("atlas_exhausted"):
        # Traverse explored land towards nearest reachable frontier if locally exhausted.
        nx,ny=max(steps,key=lambda p:(len(visible(*p)-seen),-p[0],-p[1]))
        if not visible(nx,ny)-seen:
            queue=deque((p,p) for p in steps);visited={(x,y),*steps}
            while queue:
                (xx,yy),first=queue.popleft()
                if visible(xx,yy)-seen:nx,ny=first;break
                for a,b in ((xx-1,yy),(xx+1,yy),(xx,yy-1),(xx,yy+1)):
                    if (a,b) not in visited and 0<=a<game.side and 0<=b<game.side and game.terrain[b][a]!="water":
                        visited.add((a,b));queue.append(((a,b),first))
            else:
                nx,ny=x,y
                s["atlas_exhausted"]=True
        new=visible(nx,ny)-seen;seen|=new;s["pathfinder"]=[nx,ny];add(s,"atlas_pending",len(new))
    s["atlas_seen"]=sorted([list(p) for p in seen]);s["revealed"]=len(seen)
    if s.get("atlas_era")!=c.era:s["atlas_era"]=c.era;s["atlas_rewards_era"]=0
    while s.get("atlas_pending",0)>=10 and s.get("atlas_rewards_era",0)<10:
        s["atlas_pending"]-=10;add(s,"atlas_rewards_era",1);add(s,"atlas_rewards",1);grant(c,science=45,culture=30)

def tile_inventory(game,c,q):
    # Synthetic resources are stable by seed/coordinate, assigned to nearest living city.
    # A developed tile is only a proxy for an improvement worked by one citizen.
    candidates=[]
    for y in range(max(0,q.y-3),min(game.side,q.y+4)):
        for x in range(max(0,q.x-3),min(game.side,q.x+4)):
            d=(x-q.x)**2+(y-q.y)**2
            if d==0 or d>9 or game.terrain[y][x]=="water":continue
            if any(not z.destroyed and z.id!=q.id and ((x-z.x)**2+(y-z.y)**2,z.id)<(d,q.id) for z in game.cities if abs(z.x-x)<=3 and abs(z.y-y)<=3):continue
            terrain=game.terrain[y][x]
            h=int(hashlib.sha256(f"{game.seed}:{x}:{y}".encode()).hexdigest()[:8],16)%100
            kind="plantation" if terrain in ("grass","jungle","plains") and h<23 else "precious" if terrain=="hill" and h<15 else "mine" if terrain=="hill" and h<55 else None
            if kind:candidates.append((d,x,y,kind))
    return sorted(candidates)
def inland_water(game):
    if hasattr(game,"_inland_water"):return game._inland_water
    water={(x,y) for y,row in enumerate(game.terrain) for x,t in enumerate(row) if t=="water"}
    inland=set();remaining=set(water)
    while remaining:
        root=remaining.pop();component={root};queue=deque([root]);edge=False
        while queue:
            x,y=queue.popleft();edge|=x in (0,game.side-1) or y in (0,game.side-1)
            for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if p in remaining:remaining.remove(p);component.add(p);queue.append(p)
        if not edge:inland|=component
    game._inland_water=inland;return inland

def tile_tick(game,c):
    if game.turn%15:return
    for q in c.cities:
        valid=tile_inventory(game,c,q)
        # Development requires market and production investment, at most one tile per interval.
        developed={tuple(x) for x in q.state.get("developed_resources",[])}
        allowed={(x,y,k) for _,x,y,k in valid};developed&=allowed
        if "market" in q.buildings and q.production>=5:
            preferred=[(x,y,k) for _,x,y,k in valid if (x,y,k) not in developed and (k=="plantation" if c.ability=="honeycomb" else k in ("precious","mine"))]
            if preferred:developed.add(preferred[0]);q.production-=5
        q.state["developed_resources"]=sorted([list(p) for p in developed])
        worked=sorted(developed)[:q.population]
        q.state["plantations"]=sum(k=="plantation" for _,_,k in worked)
        q.state["mines"]=sum(k in ("precious","mine") for _,_,k in worked)
        q.state["precious"]=any(k=="precious" for _,_,k in worked)
        if c.ability=="muisca":
            q.state["lake"]=any((x-q.x)**2+(y-q.y)**2<=9 and not any(not z.destroyed and z.id!=q.id and ((x-z.x)**2+(y-z.y)**2,z.id)<((x-q.x)**2+(y-q.y)**2,q.id) for z in game.cities if abs(z.x-x)<=3 and abs(z.y-y)<=3) for x,y in inland_water(game))

def laureate_tick(game,c):
    s=c.state;t=game.turn
    # Native Golden Age threshold not modeled: declare a separate proxy meter.
    add(s,"golden_age_points",sum("amphitheater" in q.buildings and not q.occupation for q in c.cities))
    for u in c.army:
        if not u.state.get("laurel_awarded") and u.xp>=30 and u.return_turn<0:
            u.state["laurel_awarded"]=True;add(s,"golden_age_points",3*(10+2*c.era))
    threshold=300+100*s.get("golden_ages",0)
    if t>=s.get("golden_age_until",0) and s.get("golden_age_points",0)>=threshold:
        s["golden_age_points"]-=threshold;add(s,"golden_ages",1);s["golden_age_until"]=t+30

def tick(game,c):
    k=c.ability
    if k=="urgal":potion_tick(game,c)
    elif k=="jin":jin_tick(game,c)
    elif k=="mcpvp":mcpvp_tick(game,c)
    elif k=="softkitty":softkitty_tick(game,c)
    elif k=="phone":phone_tick(game,c)
    elif k=="yesterday":yesterday_tick(game,c)
    elif k=="cartographers":atlas_tick(game,c)
    elif k in ("honeycomb","muisca"):tile_tick(game,c)
    elif k=="laureate":laureate_tick(game,c)

def city(game,c,q,y):
    k=c.ability;s=c.state;b=q.buildings;t=game.turn
    if k not in KEYS:return False
    if k=="mcpvp":
        if "barracks" in b:y["culture"]+=1;y["gold"]+=1
        if q==c.capital():y["culture"]+=min(8,s.get("legacy",0)//25)+(min(10,s.get("legacy",0)//50) if c.era>=7 else 0)
    if k=="honeycomb":
        n=q.state.get("plantations",0);y["production"]+=min(4,n);y["culture"]+=int(n>=2)
        if "market" in b:y["food"]+=1;y["gold"]+=min(2,n//2)
    if k=="phone" and q==c.capital():
        n=min(21,len(s.get("phones",[])));y["science"]+=2*n;y["gold"]+=2*n;y["culture"]+=n
    if k=="softkitty" and "operahouse" in b:y["culture"]+=1+3*int(t<s.get("recovery_until",0))
    if k=="yesterday" and "monument" in b:
        y["culture"]+=2+q.state.get("keepsakes",0)
        if t<s.get("reminiscence_until",0) and s.get("reminiscence")=="culture":y["food"]+=1
    if k=="cartographers" and "library" in b:
        y["science"]+=1;y["culture"]+=int(s.get("revealed",0)>=100);y["gold"]+=int(s.get("revealed",0)>=200)
    if k=="muisca":
        if q.state.get("precious"):y["faith"]+=2;y["culture"]+=1
        if q.state.get("lake"):y["gold"]+=1
        if "market" in b:y["faith"]+=1;y["gold"]+=min(2,q.state.get("mines",0))
    return True

def percent(game,c,q,y):
    k=c.ability;s=c.state;t=game.turn
    if k=="urgal" and "barracks" in q.buildings and q.queue=="urgal_rusher":y["production"]*=1.1
    if k=="softkitty" and t<s.get("recovery_until",0):y["production"]*=1-max(0,.15-.01*sum("operahouse" in z.buildings for z in c.cities))
    if k=="yesterday":
        mode=s.get("reminiscence")
        if t<s.get("reminiscence_until",0):
            if mode=="military":y["production"]*=1.15
            if mode=="culture":y["culture"]*=1.15
        elif t<s.get("melancholy_until",0):
            if mode=="military" and q.queue=="army":y["production"]*=.9
            if mode=="culture":y["culture"]*=.9

def happiness(game,c,q):
    k=c.ability;s=c.state;t=game.turn;v=0
    if k=="laureate" and "amphitheater" in q.buildings:v+=1
    if k=="softkitty" and "operahouse" in q.buildings:v+=1
    if k=="phone":
        if "bank" in q.buildings:v+=1
        # Global happiness is not modeled; distribute no more than the global total.
        if q==c.capital():v+=min(21,len(s.get("phones",[])))//3
    if k=="yesterday":
        if "monument" in q.buildings:v+=1
        if s.get("reminiscence")=="culture":
            if t<s.get("reminiscence_until",0):v+=2
            elif t<s.get("melancholy_until",0) and q==c.capital():v-=2
    return v
def on_build(game,c,q,b):
    if c.ability=="yesterday" and b=="monument":q.state.setdefault("bedroom_era",c.era)
def init_unit(c,u):
    if c.ability=="yesterday" and c.era==0 and u.kind=="infantry":u.promotions.add("old_friend")
def on_train(game,c,q,u):
    if not u:return
    k=c.ability
    if k=="mcpvp" and "barracks" in q.buildings:add(c.state,"legacy",2);u.promotions.add("hub_trained")
    if k=="laureate" and c.era==1 and u.kind=="infantry":u.promotions.add("laureate_champion")
    if k=="muisca" and c.era<=1 and u.kind=="infantry":u.promotions.add("guecha")
def unit_order(c,q,order):
    return "urgal_rusher" if c.ability=="urgal" and c.era==1 and order=="army" else order
def train(game,c,q,order):
    if order=="urgal_rusher":
        u=game.add_unit(c,q,"infantry",14);u.promotions.add("pot_chaser");return u
def unit_factor(game,c,u,attack,target,opponents,allies):
    k=c.ability;s=c.state;t=game.turn;f=1
    if k=="urgal" and attack and urgal_active(game,c,u):f*=1.5
    if k=="mcpvp" and not attack and (t-1)%60<9:f*=1.1
    if k=="laureate" and attack and "laureate_champion" in u.promotions and any(v.hp<100 for v in opponents):f*=1.15
    if k=="softkitty" and t<s.get("recovery_until",0):f*=.9
    if k=="yesterday":
        if "old_friend" in u.promotions:
            f*=1+.02*u.state.get("years_together",0)
            if any(v.id!=u.id and "old_friend" in v.promotions for v in allies):f*=1.10
        if t<s.get("reminiscence_until",0) and s.get("reminiscence")=="military" and len(allies)>1:f*=1.1
    if k=="muisca" and not attack and "guecha" in u.promotions and target.terrain=="hill":f*=1.15
    if k=="jin" and "iron_pagoda" in u.promotions:
        # Effective durability proxy, not healing or changing the 100 HP ledger.
        f*=1+.02*s.get("horses",0)
    return f
def after_battle(game,c,units,opponents,dead,attack):
    k=c.ability;s=c.state;t=game.turn;live=[u for u in units if u in c.army]
    if k=="mcpvp" and (t-1)%60>=45:
        n=min(15-s.get("match_kill_legacy",0),3*len(dead));add(s,"match_kill_legacy",n);add(s,"legacy",n)
        for u in live:u.xp+=.3
    if k=="laureate" and t<s.get("golden_age_until",0):
        for u in live:u.xp+=.225
    for i,v in enumerate(dead):
        if not live:break
        u=live[i%len(live)]
        if k=="urgal" and "pot_chaser" in u.promotions and urgal_active(game,c,u):u.hp=min(100,u.hp+15)
        if k=="laureate" and "laureate_champion" in u.promotions:u.hp=min(100,u.hp+15)
