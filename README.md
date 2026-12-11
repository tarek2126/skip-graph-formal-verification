# sgol-maude

A small executable model of query routing on **SGOL** (Skip Graph based on Order-Preserving Linear Hashing), written in [Maude](https://maude.cs.illinois.edu/), with exhaustive checks of safety and liveness properties.

This is a first step toward formally verifying the routing protocol of my Master's research (routing in an OPLH-based extendible Skip Graph, ESGOL).

## The model

| Part | In the model |
|---|---|
| Nodes | `N` nodes with consecutive labels `0 … N-1` |
| Routing table | At level `i`, node `a` links to `a + 2^i` and `a - 2^i` when they exist (`i = 0 … L-1`, `2^L ≥ N`) |
| Local knowledge | Each rule reads the state of **one** node only: its label and its own table |
| Query | A message `query(start, at, target, hops)` |
| Routing rule | Forward along the farthest own link that does **not** pass the target; deliver at the node whose label is the target |
| TTL | A query is forwarded at most `ttl` (32) times, so the state space stays finite even for a faulty rule |

The routing rule is the **baseline** greedy SGOL routing. It is not yet the direction-vector / detour routing of ESGOL.

## Properties checked

For every network size `N = 2 … 16` and **every** start–target pair (1,495 pairs, including each node querying itself), by exhaustive state-space exploration:

1. **Delivery (no stuck query):** every terminal state contains `done(S, T, T, H)` and no undelivered query (`search =>!`).
2. **Correct owner:** a query is never delivered at a node other than its target.
3. **Hop bound:** a query takes at most `L = ⌈log₂ N⌉` hops.
4. **LTL:** `<> delivered(S, T) /\ [] noOvershoot(S, T)`, i.e. the query is eventually delivered and is never on the wrong side of its target (Maude LTL model checker).
5. **Concurrency:** four queries running at the same time in an 8-node network are all delivered in every interleaving.

`sgol-buggy.maude` contains a deliberately faulty rule (it forgets the "do not pass the target" check). The model checker finds the error and returns a counterexample in which the query loops `0 → 4 → 6 → 2 → 6 → 2 → …`.

## Results

```
  N  L  pairs  delivered  max hops  <= L  LTL ok
  2  1      4          4         1  True       4
  ...
  8  3     64         64         3  True      64
  ...
 16  4    256        256         4  True     256

Concurrent queries in an 8-node SGOL: 0->7, 7->0, 3->5, 6->1
  all four queries delivered in every interleaving: True

Faulty routing rule, query 0 -> 5 in an 8-node SGOL
  counterexample: 0 -> 4 -> 6 -> 2 -> 6 -> 2 -> ...

ALL CHECKS PASSED
```

The full output is in `results.txt`.

## Files

| File | Contents |
|---|---|
| `sgol.maude` | The model: routing tables, network configuration, routing rules, LTL propositions |
| `sgol-buggy.maude` | The same network with a faulty routing rule |
| `examples.maude` | Example commands: `red`, `rew`, `search`, `modelCheck` |
| `verify_all.py` | Checks every start–target pair for `N = 2 … 16` |
| `results.txt` | Output of `verify_all.py` |

## How to run

With the Maude system installed:

```
maude examples.maude
```

With the Maude Python bindings:

```
pip install maude
python verify_all.py        # N = 2 … 16
python verify_all.py 32     # larger networks
```

## Limitations and next steps

- Model checking covers only finite instances (`N ≤ 16` here). It is not a proof for every `N`.
- Next: prove the delivery and no-overshoot properties for **all** `N` as invariants of an observational transition system (OTS) in **CafeOBJ**, using proof scores.
- Next: model ESGOL's additional (proxy) routing elements and the direction-vector routing with detour transformation.
- Next: model node joining and leaving, and check that queries are still delivered while routing tables are being updated.

## References

- J. Aspnes and G. Shah, "Skip graphs," *ACM Transactions on Algorithms*, vol. 3, no. 4, 2007.
- M. Yoshida, K. Higuchi, T. Tsuji, "An implementation and evaluation of distributed key-value store based on order preserving linear hashing and Skip Graph," *IEICE Trans. (Japanese Ed.)*, vol. J98-D, no. 5, pp. 742–750, 2015.
- M. Clavel et al., *All About Maude — A High-Performance Logical Framework*, LNCS 4350, Springer, 2007.
