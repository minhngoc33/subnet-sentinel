import argparse, json
from .core import compare, run_preset, PRESETS

def md_report(results):
    lines=["# Subnet Sentinel report","",
      "| Scenario | Honest share | Adversarial share | Top owner | Gini | Alerts |",
      "|---|---:|---:|---:|---:|---|"]
    for name,r in results.items():
        honest=r["reward_share_by_strategy"].get("honest",0)
        lines.append(f"| {name} | {honest:.1%} | {1-honest:.1%} | {r['top_owner_share']:.1%} | {r['gini']} | {'; '.join(r['alerts'])} |")
    return "\n".join(lines)+"\n"

def main(argv=None):
    p=argparse.ArgumentParser(prog="subnet-sentinel",description="Stress-test Bittensor subnet incentives locally")
    p.add_argument("scenario",nargs="?",default="all",choices=["all"]+list(PRESETS))
    p.add_argument("--format",choices=["md","json"],default="md")
    a=p.parse_args(argv)
    results=compare() if a.scenario=="all" else {a.scenario:run_preset(a.scenario)}
    print(json.dumps(results,indent=2) if a.format=="json" else md_report(results),end="")
    return 0
if __name__=="__main__": raise SystemExit(main())
