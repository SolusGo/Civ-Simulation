"""Scalable seeded schematic world; distances are not native Civ V hex paths."""
import math
import random

def distance(a,b):
    return math.hypot(a.x-b.x,a.y-b.y)

def world(n,cfg,rng):
    count=max(1,round(n*cfg["city_states_per_civ"]))
    side=math.ceil(math.sqrt(n*cfg["map_area_per_civ"]))
    # Jittered grid maintains comparable space per player as roster grows.
    grid=math.ceil(math.sqrt(n+count))
    gap=side/grid
    positions=[(int((x+.5)*gap+rng.uniform(-.22,.22)*gap),
                int((y+.5)*gap+rng.uniform(-.22,.22)*gap))
               for y in range(grid) for x in range(grid)]
    rng.shuffle(positions)
    terrain=["plains","grass","hill","coast","marsh","desert","cold","jungle"]
    return side,[(x,y,rng.choice(terrain),rng.uniform(.88,1.12)) for x,y in positions[:n]],positions[n:n+count]
