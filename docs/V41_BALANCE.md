# V4.1 — victory pacing and political atlas (alpha)

## Changes
- 87-civ domination target 25 original capital credits (previous 29; original v3 formula 61); 20-turn hold, home capital, military and capital lead retained. Longer wars, larger fronts, siege formations, more aggressive specialist recruitment. A formation may participate in only one front per combat tick.
- Science target 210 (110), part target 64 (32), part cost 100 (45), research rate 0.62, +9% city tech penalty and workshop/university prerequisite for spaceship projects. Culture/diplomacy gates use research progress plus earlier minimum turns, not the old late fixed dates. Culture requires actual influential and popular rival coverage, not a rounded average. Delegate target 48% of modeled supply.
- Pilot switching uses rolling observed progress ETA, preferred-path bias, a minimum improvement threshold and no switching during war. This is still a proxy, not optimal AI.
- Arachnid spawning requires original capital and tracks spawn count; unused points may still accumulate at capacity. Covenant review rewards are normalized into the abstract culture economy. Fleshborn preserves more food for growth.
- New seeded continental terrain and land-only settlements. Replay has political, terrain and combined layers, territory shading, borders, capital labels, city-state markers, siege-target arrows, zoom/pan, playback and civ/event filtering. Claimed areas are **visualized influence**, not a native or mechanically simulated tile ownership system; naval routes remain approximated by distance.
- Prior release is reproducible at commit dbdc51633ab297fa094508fa3b6995aea56c16bf; previous campaign workflow is separate. V2/v3 unchanged.

## Run
```sh
python -m unittest discover -s tests -p 'test_v4.py' -v
python -m engine.v4.simulation --seed 20261130087
python replay/build_v4_replay.py
python -m analytics.v4_monte_carlo --runs 100 --workers 4
```
The rates are experimental. Do not infer balanced win rates from one campaign; run multiple seeds and verify exact ability controllers separately. Source-parity and naval/terrain-aware military pathfinding remain incomplete.
