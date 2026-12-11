r"""
verify_all.py -- run the Maude checks for every start/target pair.

For each network size N and every pair (S, T) it checks, by exhaustive
state-space exploration of the SGOL routing model in sgol.maude:

  1. Delivery   : every terminal state contains done(S, T, T, H)
                  and no undelivered query          (search =>!)
  2. Hop bound  : the number of hops H is at most levels(N) = ceil(log2 N)
  3. LTL        : <> delivered(S, T) /\ [] noOvershoot(S, T)   (modelCheck)

It then checks several queries running at the same time, and shows that the
deliberately faulty rule in sgol-buggy.maude is caught with a counterexample.

Requires the Maude Python bindings:  pip install maude
Usage:                               python verify_all.py [maxN]
"""
import os
import re
import sys

import maude

HERE = os.path.dirname(os.path.abspath(__file__))


def load():
    maude.init(advise=False)
    if not maude.load(os.path.join(HERE, "sgol-buggy.maude")):  # also loads sgol.maude
        sys.exit("could not load the Maude files")
    return maude.getModule("SGOL-CHECK"), maude.getModule("SGOL-BUGGY-CHECK")


def reduce(m, text):
    t = m.parseTerm(text)
    t.reduce()
    return t


def finals(m, text):
    """All terminal states reachable from the given initial state."""
    pattern = m.parseTerm("C:Config")
    return [str(sol) for sol, *_ in m.parseTerm(text).search(maude.NORMAL_FORM, pattern)]


def check_pair(m, n, s, t, levels):
    states = finals(m, f"init({n}, {s}, {t})")
    delivered = all(f"done({s}, {t}, {t}, " in st and "query(" not in st for st in states)
    hops = [int(h) for st in states for h in re.findall(rf"done\({s}, {t}, {t}, (\d+)\)", st)]
    ltl = str(reduce(m, f"modelCheck(init({n}, {s}, {t}), <> delivered({s}, {t}) /\\ [] noOvershoot({s}, {t}))"))
    return delivered and len(states) >= 1, max(hops) if hops else None, ltl == "true"


def main():
    max_n = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    good, buggy = load()

    print("SGOL routing: exhaustive check of every start/target pair")
    print(f"{'N':>3} {'L':>2} {'pairs':>6} {'delivered':>10} {'max hops':>9} {'<= L':>5} {'LTL ok':>7}")
    all_ok = True
    for n in range(2, max_n + 1):
        levels = int(str(reduce(good, f"levels({n})")))
        pairs = ok_del = ok_ltl = 0
        max_hops = 0
        for s in range(n):
            for t in range(n):
                d, h, l = check_pair(good, n, s, t, levels)
                pairs += 1
                ok_del += d
                ok_ltl += l
                max_hops = max(max_hops, h or 0)
        row_ok = ok_del == pairs and ok_ltl == pairs and max_hops <= levels
        all_ok &= row_ok
        print(f"{n:>3} {levels:>2} {pairs:>6} {ok_del:>10} {max_hops:>9} {str(max_hops <= levels):>5} {ok_ltl:>7}")

    print("\nConcurrent queries in an 8-node SGOL: 0->7, 7->0, 3->5, 6->1")
    conc = "net(8) query(0, 0, 7, 0) query(7, 7, 0, 0) query(3, 3, 5, 0) query(6, 6, 1, 0)"
    states = finals(good, conc)
    conc_ok = all(st.count("done(") == 4 and "query(" not in st for st in states)
    all_ok &= conc_ok
    print(f"  terminal states: {len(states)}; all four queries delivered in every interleaving: {conc_ok}")

    print("\nFaulty routing rule (sgol-buggy.maude), query 0 -> 5 in an 8-node SGOL")
    ce = str(reduce(buggy, "modelCheck(init(8, 0, 5), <> delivered(0, 5) /\\ [] noOvershoot(0, 5))"))
    if ce.startswith("counterexample"):
        path = [int(a) for a in re.findall(r"query\(0, (\d+), 5, \d+\)", ce)]
        short = []
        for a in path:
            if not short or short[-1] != a:
                short.append(a)
        print("  model checker returned a counterexample; the query visits nodes:")
        print("  " + " -> ".join(map(str, short[:10])) + (" -> ..." if len(short) > 10 else ""))
    else:
        all_ok = False
        print("  unexpected: no counterexample found")

    print("\nALL CHECKS PASSED" if all_ok else "\nSOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
