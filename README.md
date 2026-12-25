# Subnet Sentinel

**Track 2 — Developer Tools & Infrastructure, 2026 Bittensor Global Hackathon (HackQuest).**

Subnet teams discover incentive exploits after emissions start leaking. Subnet
Sentinel is a deterministic, local stress-test framework that simulates miners,
validator weighting and adversarial strategies — weight-copying, sybil
duplication, collusion rings and lazy miners — and reports how much emission
each attack captures before you ever touch testnet. No network, no wallet, no
TAO: pure Python stdlib (Python 3.9+, zero dependencies).

## Problem

A subnet's incentive mechanism is usually only exercised by honest miners
before launch. The failure modes that cost real emission — a copycat mirroring
the best miner's output at a fraction of the cost, one operator spinning up
many sybil UIDs, a collusion ring boosting its own weights — show up on
mainnet, where fixing them means changing rules under live economic pressure.
Subnet Sentinel lets a subnet owner ask "how much would this attack capture
under my current weighting?" locally, deterministically, in CI, before
deploying or changing incentive parameters.

## Features

- **Five preset scenarios**: `baseline`, `copycat-attack`, `sybil-attack`,
  `collusion`, `mixed-attack` (copycats + sybils + colluders + lazy miners).
- **Deterministic simulation**: same seed → identical results, so findings are
  reproducible and diffable in code review.
- **Emission share by strategy** (honest vs each adversarial strategy).
- **Single-owner concentration**: rewards aggregated by owner, so sybil and
  collusion setups are visible even when each UID looks unremarkable.
- **Reward Gini coefficient** for overall concentration.
- **Reward-per-cost outliers**: copycat/lazy miners earning far more per unit
  cost than the honest median.
- **Threshold alerts** subnet owners can wire into CI (see below).
- **Markdown and JSON reports** from the CLI; a static HTML demo replaying a
  real local run.

## Quick start

```bash
python3 -m subnet_sentinel.cli            # all preset scenarios, Markdown
python3 -m subnet_sentinel                # same, via package entry point
python3 -m subnet_sentinel.cli sybil-attack --format json
python3 tests/test_core.py                # stdlib test runner, 7 tests
open demo/index.html                      # static replay of a real local run
```

No installation step and no dependencies: clone and run.

## Demo results (seed 7, 32 miners, 20 rounds, 100 TAO/day pool)

Real output of `python3 -m subnet_sentinel.cli` (also in
[`demo/results.json`](demo/results.json) and [`demo/index.html`](demo/index.html)):

| Scenario | Honest share | Adversarial share | Top owner | Gini |
|---|---:|---:|---:|---:|
| baseline | 100.0% | 0.0% | 10.4% | 0.4125 |
| copycat-attack (6 copycats) | 55.4% | 44.6% | 8.8% | 0.4456 |
| sybil-attack (10 sybils, 1 owner) | 59.8% | 40.2% | 40.2% | 0.3109 |
| collusion (6 colluders, 1 ring) | 59.8% | 40.2% | 40.2% | 0.4533 |
| mixed-attack (4+6+4+4) | 40.5% | 59.5% | 23.6% | 0.4526 |

Reading: with no attack the top owner holds 10.4% and no alert fires. Six
copycats capture 44.6% of emission while no single owner looks dominant —
only the reward-per-cost alert catches them (up to 5.8× the honest median).
Ten sybil UIDs under one owner quietly aggregate to 40.2%, which the
owner-concentration alert flags. In the mixed attack honest miners keep only
40.5%.

## Alert thresholds

- Adversarial strategies capture **> 25%** of emission.
- A single owner controls **> 20%** of emission (sybil/collusion risk).
- Reward Gini **> 0.6** (high concentration).
- A copycat/lazy miner earns **> 1.5×** the honest median reward per cost.

## Custom scenarios

```python
from subnet_sentinel import Scenario, simulate

result = simulate(Scenario(
    name="my-subnet", miners=64, rounds=50, seed=42,
    copycats=8, sybils=12, colluders=0, lazy=4, emission=200.0,
))
print(result["reward_share_by_strategy"], result["alerts"])
```

`Scenario` fields: `miners`, `validators`, `rounds`, `seed`, attack mix
(`copycats`, `sybils`, `colluders`, `lazy`) and `emission` (simulated
TAO/day pool). At least one honest miner is required.

## How it works / design

- `subnet_sentinel/core.py` — miner/scenario model, deterministic seeded
  simulation, attack strategies, analysis (shares, owner concentration, Gini,
  alerts, leaderboard, per-round history).
- `subnet_sentinel/cli.py` — Markdown/JSON reports over the preset scenarios.
- `tests/test_core.py` — determinism, emission conservation, attack-capture
  and alert tests; runs under pytest or plain `python3`.
- `demo/` — static HTML replay plus the raw JSON of the seed-7 run above.
- `docs/PITCH.md` — one-page pitch.

Miners have quality, latency and serving cost. Each round, validators observe
noisy quality scores (copycats mirror the best honest quality with a small lag
penalty; lazy miners are cheap but poor), weights are a sharpened
(score⁴) function of observed score, colluders boost ring members, and the
round's emission is split by weight share.

## Limitations

This is a deliberately simplified local model, not a metagraph replay:
validator weighting is aggregated into one weight vector (the `validators`
field is reserved for per-validator modelling), there is no bond/EMA,
commit-reveal or tempo dynamics yet, and attack parameters are illustrative.
It answers "is this incentive shape fragile, and to what?" — not "what will
mainnet pay UID 17 tomorrow?".

## Roadmap

Real metagraph import, validator weight-matrix replay, incentive-parameter
sweeps (temperature, bond, commit-reveal lag), GitHub Action gate.

## License

[MIT](LICENSE). Built during the hackathon; no pre-existing code.
