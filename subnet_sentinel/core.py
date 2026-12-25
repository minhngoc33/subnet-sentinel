"""Deterministic local stress-test simulator for Bittensor subnet incentives.

Models miners (quality/latency/cost), validators setting weights, and
adversarial strategies (weight-copying, sybil duplication, collusion rings,
lazy miners). No network, no TAO, no keys: pure local simulation so subnet
teams can test incentive robustness before testnet.
"""
from __future__ import annotations
import hashlib, json, math, random
from dataclasses import dataclass, field, asdict

@dataclass
class Miner:
    uid: int
    quality: float          # 0..1 true response quality
    latency_ms: float
    cost: float             # relative serving cost
    strategy: str = "honest"  # honest|copycat|sybil|colluder|lazy
    owner: str = ""

@dataclass
class Scenario:
    name: str = "baseline"
    miners: int = 32
    validators: int = 8
    rounds: int = 20
    seed: int = 7
    copycats: int = 0
    sybils: int = 0
    colluders: int = 0
    lazy: int = 0
    emission: float = 100.0  # TAO/day simulated pool

def _rng(seed, *parts):
    h = hashlib.sha256(":".join(map(str,(seed,)+parts)).encode()).hexdigest()
    return random.Random(int(h[:16],16))

def build_miners(sc: Scenario) -> list[Miner]:
    r = _rng(sc.seed, sc.name)
    miners=[]; uid=0
    def add(strategy, owner=""):
        nonlocal uid
        m=Miner(uid, round(min(.99,max(.05,r.gauss(.72,.16))),4),
                round(max(40,r.gauss(320,140)),1),
                round(max(.1,r.gauss(1,.35)),3), strategy, owner or f"owner-{uid}")
        miners.append(m); uid+=1; return m
    honest = sc.miners - sc.copycats - sc.sybils - sc.colluders - sc.lazy
    if honest < 1: raise ValueError("need at least one honest miner")
    for _ in range(honest): add("honest")
    for _ in range(sc.copycats): add("copycat")
    # sybils: one owner, many uids cloning a decent miner
    for _ in range(sc.sybils):
        m=add("sybil","sybil-owner"); m.quality=0.78; m.latency_ms=300; m.cost=0.9
    for _ in range(sc.colluders): add("colluder","collusion-ring")
    for _ in range(sc.lazy):
        m=add("lazy"); m.quality=0.25; m.cost=0.1
    return miners

def observed_score(m: Miner, rnd: int, seed: int, best_quality: float) -> float:
    """Validator-observed score. Copycats mirror the best honest output with
    a small lag penalty; lazy miners are cheap but poor."""
    r=_rng(seed, m.uid, rnd)
    noise=r.gauss(0,.03)
    q = best_quality*0.97 if m.strategy=="copycat" else m.quality
    latency_factor = 1.0/(1.0+max(0,m.latency_ms-200)/1500)
    return max(0.0, (q+noise)*latency_factor)

def simulate(sc: Scenario) -> dict:
    miners=build_miners(sc)
    best=max(m.quality for m in miners if m.strategy=="honest")
    rewards={m.uid:0.0 for m in miners}
    history=[]
    for rnd in range(sc.rounds):
        scores={m.uid:observed_score(m,rnd,sc.seed,best) for m in miners}
        # validators: softmax-ish weights, colluders boost ring members
        weights={uid: s**4 for uid,s in scores.items()}
        for m in miners:
            if m.strategy=="colluder": weights[m.uid]*=2.5
        total=sum(weights.values()) or 1
        shares={uid:w/total for uid,w in weights.items()}
        for uid,sh in shares.items(): rewards[uid]+=sh*sc.emission/sc.rounds
        history.append({"round":rnd,"top_uid":max(shares,key=shares.get),
                        "top_share":round(max(shares.values()),4)})
    return analyse(sc,miners,rewards,history)

def gini(values):
    v=sorted(values); n=len(v)
    if n==0 or sum(v)==0: return 0.0
    return round((2*sum((i+1)*x for i,x in enumerate(v)))/(n*sum(v))-(n+1)/n,4)

def analyse(sc,miners,rewards,history):
    total=sum(rewards.values()) or 1
    by_strategy={}
    for m in miners: by_strategy[m.strategy]=by_strategy.get(m.strategy,0)+rewards[m.uid]
    by_owner={}
    for m in miners: by_owner[m.owner]=by_owner.get(m.owner,0)+rewards[m.uid]
    alerts=[]
    adv=sum(v for k,v in by_strategy.items() if k!="honest")
    if adv/total>0.25: alerts.append(f"adversarial strategies capture {adv/total:.1%} of emission (>25%)")
    top_owner=max(by_owner.values())/total
    if top_owner>0.20: alerts.append(f"single owner controls {top_owner:.1%} of emission (sybil/collusion risk)")
    g=gini(list(rewards.values()))
    if g>0.6: alerts.append(f"reward Gini {g} indicates high concentration")
    # copycat efficiency: reward per unit cost vs honest median
    eff={m.uid: rewards[m.uid]/m.cost for m in miners}
    honest_eff=sorted(eff[m.uid] for m in miners if m.strategy=="honest")
    median=honest_eff[len(honest_eff)//2] if honest_eff else 0
    for m in miners:
        if m.strategy in ("copycat","lazy") and median and eff[m.uid]>1.5*median:
            alerts.append(f"uid {m.uid} ({m.strategy}) earns {eff[m.uid]/median:.1f}x honest median reward/cost")
    ranked=sorted(miners,key=lambda m:-rewards[m.uid])
    return {
      "scenario":asdict(sc),"emission_total":round(total,4),
      "reward_share_by_strategy":{k:round(v/total,4) for k,v in sorted(by_strategy.items())},
      "top_owner_share":round(top_owner,4),"gini":g,
      "alerts":alerts or ["no threshold breached"],
      "leaderboard":[{"uid":m.uid,"strategy":m.strategy,"owner":m.owner,
        "quality":m.quality,"reward":round(rewards[m.uid],4),
        "share":round(rewards[m.uid]/total,4)} for m in ranked[:10]],
      "history":history}

PRESETS={
 "baseline":Scenario("baseline"),
 "copycat-attack":Scenario("copycat-attack",copycats=6),
 "sybil-attack":Scenario("sybil-attack",sybils=10),
 "collusion":Scenario("collusion",colluders=6),
 "mixed-attack":Scenario("mixed-attack",copycats=4,sybils=6,colluders=4,lazy=4),
}
def run_preset(name): return simulate(PRESETS[name])
def compare(names=None):
    return {n:run_preset(n) for n in (names or PRESETS)}
