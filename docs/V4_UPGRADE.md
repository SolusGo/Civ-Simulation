# Balanced Mega-Simulation v4 — alpha

A separate Python strategic simulator for the 87 verified roster entries, not native Civilization V, CP151, or exact mod Lua. v2/v3 and archived War of 56 results are unchanged.

## Run from repository root

```sh
python -m unittest discover -s tests -p 'test_v4.py' -v
python -m engine.v4.simulation --seed 20261130087
python replay/build_v4_replay.py
python -m analytics.v4_monte_carlo --runs 100 --workers 4
python tools/v4_source_audit.py
```

Output: output/v4/campaign.json, standings.csv, replay.html, monte_carlo.json, source_audit.json. The full seed sweep may be expensive; start at 10 runs. No result or balance target is forced. No native game acceptance is claimed.

## Design

- Roster-driven initialization, seeded schematic terrain and spacing, configurable city-state ratio and world area. Supports 2–200 named entries when corresponding controllers are registered. Distinct variants may share a controller explicitly. 87 are supplied.
- Capital target: ceil(0.65 * min(N, sqrt(22*N))) with a minimum of two and maximum N. For 87 civs: 29 original capital credits, rather than 61. Hold 20 turns, own original capital, effective army lead and 15% credit lead. Unique razed-capital credit is exclusive and expires if its razer is eliminated.
- City-local population, food, production, buildings, specialists, happiness, occupation and terrain. Research cost rises 5% per additional city; spaceship parts use city production queues. Culture requires broad influence, with a continuous hold. Diplomacy requires a configurable share of real modeled delegate supply; every major delegates its own votes only once. No forced time victory.
- Formations persist with health, XP, equipment, location, supply, cooldown and identity. Combat uses limited front detachments, distance penalties, siege progress, fatigue and peace. War targeting considers geography, power and victory threats. Strategic pilots select city builds by aim and can pivot.
- Analytics: deterministic seeds, Wilson intervals, mean score rank, survival, victory type, directed conquest counts and mean ability counters. Matchup counts are not head-to-head win rates. Replay includes timeline, city nodes, filters and standings.
- Source audit: discover public repos, compare commit IDs, report inaccessible sources and potential new repos. It intentionally does not automatically infer or import new rules from arbitrary code.

## Ability coverage (honest alpha status)

Every roster entry has a distinct controller ID and a conditional city-level proxy. Complex state/event proxies cover Qu Biomass and city forms, Fleshborn food conversion, possession transfers, hero loss, Boundless/Last City restrictions, White Room adaptation, Arachnid spawning/evolution, Scorpion designation/mutations, T1 individual roles, Household recall, Werribee rewards, Covenant review rewards, Triumphal momentum, Wealthy audits, First Draft class rewards, and more.

No controller is certified faithful to the full CP151 implementation. In particular: possession variants do not yet implement their full distinct timing/capacity/swap rules; no individual tile improvements, native unit movement or naval pathfinding; terrain and trade routes are city-level proxies; permanent Main Host evolution, exact Last City invasions, Viltrum population constraints, detailed Boundless remote tiles, real exam scheduling and exact full Scripture text are not implemented. Borrowed Tomorrows' disabled debt advances remain disabled. This release is an engineering baseline, not completion of full mechanical parity. The model needs multi-seed calibration and per-civ source-to-controller acceptance tests.

## Verification and review

Run the dedicated unit tests and a full 87-civ campaign; then compare victory distributions across at least 100 seeds at roster sizes 22, 34, 56 and 87. The numerical defaults are initial assumptions, not experimentally established values. Review ability coverage before comparing the power of civs with detailed state versus city-only proxies. Do not overwrite old archive results.
