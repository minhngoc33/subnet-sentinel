import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from subnet_sentinel import Scenario, simulate, run_preset, compare

def test_deterministic():
    assert run_preset("mixed-attack")==run_preset("mixed-attack")
def test_emission_conserved():
    r=run_preset("baseline"); assert abs(r["emission_total"]-100)<0.01
def test_sybil_alert():
    r=run_preset("sybil-attack")
    assert r["reward_share_by_strategy"]["sybil"]>0.2
    assert any("owner" in a or "adversarial" in a for a in r["alerts"])
def test_copycat_captures():
    r=run_preset("copycat-attack")
    assert r["reward_share_by_strategy"]["copycat"]>0.15
def test_baseline_honest_all():
    assert run_preset("baseline")["reward_share_by_strategy"]=={"honest":1.0}
def test_compare_all():
    assert set(compare())=={"baseline","copycat-attack","sybil-attack","collusion","mixed-attack"}
def test_invalid_scenario():
    try:
        simulate(Scenario(miners=4,copycats=4)); assert False
    except ValueError: pass

if __name__ == "__main__":
    # Stdlib-only runner (no pytest required): python3 tests/test_core.py
    import traceback
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn(); print(f"PASS {name}")
        except Exception:
            failed += 1; print(f"FAIL {name}"); traceback.print_exc()
    print(f"{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)
