"""Seeded continental world and actual land-only city placement."""
import math
import random

def distance(a,b):
    return math.hypot(a.x-b.x,a.y-b.y)

def world(n,cfg,rng):
    count=max(1,round(n*cfg["city_states_per_civ"]))
    side=math.ceil(math.sqrt(n*cfg["map_area_per_civ"]/cfg.get("land_fraction",.73)))
    # Smooth overlapping continental lobes with seeded coast variation.
    lobes=[(.23,.24,.24,.24),(.67,.22,.27,.22),(.34,.68,.30,.25),(.79,.70,.23,.26)]
    lobes=[(x+rng.uniform(-.035,.035),y+rng.uniform(-.035,.035),a,b) for x,y,a,b in lobes]
    phase=[rng.uniform(0,math.tau) for _ in range(5)]
    height=[]
    for y in range(side):
        row=[]
        for x in range(side):
            a,b=x/(side-1),y/(side-1)
            base=max(1-((a-cx)/rx)**2-((b-cy)/ry)**2 for cx,cy,rx,ry in lobes)
            noise=.13*math.sin(a*22+b*13+phase[0])+.08*math.sin(a*49-b*41+phase[1])+.04*math.sin(a*91+b*72+phase[2])
            row.append(base+noise if 1<x<side-2 and 1<y<side-2 else -10)
        height.append(row)
    # Quantile threshold keeps land area roughly comparable across roster sizes.
    vals=sorted(v for row in height for v in row)
    cutoff=vals[int(len(vals)*(1-cfg.get("land_fraction",.73)))]
    land=[[v>cutoff and v>-9 for v in row] for row in height]
    terrain=[]
    for y in range(side):
        row=[]
        for x in range(side):
            if not land[y][x]:row.append("water");continue
            coastal=any(not land[yy][xx] for yy,xx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)) if 0<=yy<side and 0<=xx<side)
            lat=abs(y/(side-1)-.5)*2
            moisture=math.sin(x*.12+y*.08+phase[3])+math.sin(x*.055-y*.13+phase[4])
            relief=math.sin(x*.19+y*.11+phase[1])+math.sin(x*.07-y*.17+phase[0])
            biome="coast" if coastal else "cold" if lat>.76 else "hill" if relief>1.05 else "marsh" if moisture>1.3 else "desert" if moisture<-.85 and lat<.55 else "jungle" if moisture>.35 and lat<.45 else "grass" if moisture>-.2 else "plains"
            row.append(biome)
        terrain.append(row)
    spots=[(x,y) for y in range(side) for x in range(side) if land[y][x]]
    if len(spots)<n+count:raise ValueError("insufficient land")
    first=rng.randrange(len(spots));chosen=[spots[first]]
    distances=[(x-chosen[0][0])**2+(y-chosen[0][1])**2 for x,y in spots]
    # Farthest-point sampling spreads capitals and city-states on actual land.
    for _ in range(n+count-1):
        i=max(range(len(spots)),key=lambda i:distances[i])
        px,py=spots[i];chosen.append((px,py))
        distances=[min(d,(x-px)**2+(y-py)**2) for (x,y),d in zip(spots,distances)]
    rng.shuffle(chosen)
    starts=[(x,y,terrain[y][x],rng.uniform(.88,1.12)) for x,y in chosen[:n]]
    return side,starts,chosen[n:],terrain
