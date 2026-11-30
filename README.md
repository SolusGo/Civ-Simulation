## New: v4.6 — wave V, first-pass rollout complete

[Complete 87-civ fidelity dashboard](docs/V46_FIDELITY.md): 87 partial source-derived UAs, zero proxy-only UAs. Native parity and full UU/UB coverage remain incomplete. Adds potions, Horse inventory, targeted Tourism, Phone Stash, Old Friends and exploration/resource proxies.

## New: v4.5 — ability contracts wave IV

[Current fidelity dashboard](docs/V45_FIDELITY.md): 77 partial source-derived UAs, 10 proxy-only. Adds reconstruction, Beta, Joy, Ambition, Memories, sanctuary resources and political state. Native parity remains incomplete.

## New: v4.4 — ability contracts wave III

[Current fidelity dashboard](docs/V44_FIDELITY.md): 65 partial source-derived UAs, 22 proxy-only. Adds persistent fleet refits, partner training, Viltrum Scourge, Token resource economy, White Room elites and further contracts. Full CP151 parity and balance remain unverified.

## New: v4.3 — ability contracts wave 2

[Current 87-civ fidelity dashboard](docs/V43_FIDELITY.md): 55 partial source-derived UAs, 32 proxy-only. Includes local construction events, prayer stages, cat residency, momentum, quietude, and more. Native mechanics remain approximated.

## New: v4.2 Civilization Fidelity (alpha)

[87-civ source and ability coverage dashboard](docs/V42_FIDELITY.md). Source-derived resource, city-yield and combat contracts are replacing legacy generic modifiers. This is a partial strategic port, not native CP151 or full mechanical parity.

## New: v4.1 balance and political atlas

See [v4.1 design and calibration notes](docs/V41_BALANCE.md). The v4.0 release is preserved at commit dbdc51633ab297fa094508fa3b6995aea56c16bf. The replay now includes continental terrain, bounded territorial influence, borders, city/capital labels, siege fronts, zoom, pan and playback.

## New: Balanced Mega-Simulation v4 alpha

The independent v4 engine supports the current 87-civ roster, scalable victory conditions, city-local economics, formation combat, conditional and stateful ability proxies, replay, Monte Carlo and source discovery. See [v4 instructions and limitations](docs/V4_UPGRADE.md).

```sh
python -m unittest discover -s tests -p 'test_v4.py' -v
python -m engine.v4.simulation --seed 20261130087
python replay/build_v4_replay.py
```

The v2/v3 engines and historical archives below are preserved. v4 is a strategic approximation and requires calibration and full mechanical-parity work.

## New in v3: stronger strategy model

The original **v2 engine and War of 56 archive are preserved**. Version 3 adds externally configurable civilization profiles, more realistic siege defense and fatigue, and explicit (still approximate) mechanics for T1, Triumphal Imperium, Lantern Fleet, First Drafts and Boundless City.

```bash
python -m unittest discover -s tests -v
python engine/sim56_v3.py --seed 20261103 --snapshot-every 25
python replay/build_war56_v3_replay.py
```

Open `output/war56_v3_interactive_replay.html`. The baseline v3 showcase is seed `20261103`; see [v3 design notes](docs/V3_UPGRADE.md) for limitations. **Neither v2 nor v3 plays real Civ V or executes the mods' Lua logic.**

---

# Civ Simulation

A reproducible **strategic macro-simulator** for custom *Civilization V: Brave New World* civilizations. The current baseline is **War of 56 — Balanced Mega-Simulation 2.0**, using an approximate Marathon calendar, 56 civilization profiles, 11 City-States, turn-by-turn model decisions, and political-map checkpoints every 25 turns.

> **Important:** This is **not** the Civilization V game executable. It does not run Community Patch v151, custom Lua abilities, the game's AI, native combat, or exact game-speed yields. This is an original Python strategy sandbox with hand-tuned civilization traits, suitable for storytelling, testing proposed model rules, and comparing simulated runs—not establishing real in-game balance.

## Getting started

From the repository root, using Python 3.10+:

```bash
python -m pip install -r requirements.txt
python engine/sim56_v2.py
python replay/build_war56_replay.py
```

The engine creates `output/war56_results.json`, an illustrated atlas, final map, final CSV scoreboard, and campaign report. The second command uses that JSON to create a self-contained `output/war56_interactive_replay.html` you can open in a local browser.

Generated `output/` files are ignored by Git. For a preserved example, see `examples/war56/`.

## Structure

| Path | Contents |
| --- | --- |
| `engine/sim56_v2.py` | Seeded simulation, terrain, cities, conflict, victory race, JSON/map/report exporter |
| `replay/build_war56_replay.py` | Offline HTML timeline/replay generator |
| `docs/SIMULATION_RULES.md` | Current approximated balance and simulation contract |
| `examples/war56/war56_results.json` | Archived Turn 866 campaign including 36 map checkpoints and event timeline |
| `examples/war56/war56_campaign_report.md` | Historic narrative report |
| `examples/war56/war56_final_roster.csv` | Final archived standings |
| `requirements.txt` | Python dependencies |

## Determinism and caveats

The fixed baseline seed is `20261102`. On the verified local environment, re-running the engine reproduced the archived JSON data and the replay generator generated its HTML file. Python/library versions can affect exact floating-point behavior or output files across environments.

The **56 profiles are currently hardcoded**; there is no automatic GitHub synchronization with the source Civilization V mods. They are not guaranteed to be currently complete or to match every native Lua mechanic. The repository is a foundation for future enhancements, not a literal Civ V combat simulator.

## Next improvements

1. Extract civilization profiles, victory conditions, and map presets into versioned configuration.
2. Add automated tests, reproducibility manifests and a CI check.
3. Model specific unique abilities through explicit, testable state transitions rather than only numeric trait modifiers.
4. Run many seeds before drawing balance conclusions and document uncertainty.

## Status

Initial import through a review pull request. Engine Python compilation, deterministic archive comparison, and HTML replay generation were checked locally.
