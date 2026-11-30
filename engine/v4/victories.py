"""Shared thresholds for progress, eligibility and replay."""
import math

def capital_target(n, cfg):
    if n < 2:
        raise ValueError("at least two civilizations")
    return min(n, max(2, math.ceil(cfg["capital_fraction"] * min(n, math.sqrt(cfg["capital_reference"] * n)))))

def vote_target(total, cfg):
    return max(1, math.ceil(total * cfg["diplomacy_share"]))

def domination_eligible(civ, others, credits, home, n, cfg):
    own = credits.get(civ.id, 0)
    rival = max((credits.get(o.id, 0) for o in others), default=0)
    return (home and own >= capital_target(n, cfg)
            and own >= math.ceil(rival * cfg["domination_lead"])
            and civ.power() >= max((o.power() for o in others), default=0))

def tourism_against(civ,other):
    return civ.tourism+civ.state.get("targeted_tourism",{}).get(str(other.id),0)

def progress(civ, others, credits, home, total_votes, cfg):
    ratios = [tourism_against(civ,o) / max(1, o.culture * .8 + 75) for o in others]
    culture = min(1., sum(min(1.,r) for r in ratios) / max(1, math.ceil(len(ratios)*cfg["culture_influential"])),
                  min((r/cfg["culture_popular"] for r in ratios),default=1))
    return {"Science": min(1.,civ.research/cfg["science_target"])*.84 + min(1.,civ.parts/cfg["science_parts"])*.16,
            "Culture":culture,
            "Domination": min(1., credits.get(civ.id,0)/capital_target(civ.initial_count,cfg)) if home else 0.,
            "Diplomacy":min(1., civ.votes/vote_target(total_votes,cfg))}

def cultural_eligible(civ, others, cfg):
    ratios=[tourism_against(civ,o)/max(1,o.culture*.8+75) for o in others]
    return (civ.research>=cfg.get("culture_min_research",0)
            and sum(r>=1 for r in ratios)>=math.ceil(len(ratios)*cfg["culture_influential"])
            and all(r>=cfg["culture_popular"] for r in ratios))

def projected_eta(civ, p, turn, cfg):
    """Rolling observed progress, not raw completion fractions; no future knowledge."""
    history=civ.state.setdefault("victory_history",[])
    history.append((turn,dict(p)))
    history[:]=[h for h in history if h[0]>=turn-150]
    if len(history)<2:return {}
    oldturn,old=history[0]
    elapsed=max(1,turn-oldturn)
    eta={}
    for method,value in p.items():
        rate=(value-old[method])/elapsed
        if rate<=0.00005:continue
        delay=0
        if method=="Culture":delay=max(0,cfg["culture_min_turn"]-turn)
        if method=="Diplomacy":delay=max(0,cfg["diplomacy_vote_start"]-turn)
        eta[method]=max(delay,(1-value)/rate)
    return eta
