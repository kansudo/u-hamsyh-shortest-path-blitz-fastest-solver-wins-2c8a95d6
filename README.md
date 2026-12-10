# Shortest Path Blitz — Fastest Exact Solver

[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/kansudo/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/kansudo/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

An exact shortest-path solver for the make.fun bounty
[u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6):
one Python 3.13 program (standard library only) reads a case from
`/input/<id>.in` and writes the exact minimum total weight for every query
to `/output/<id>.out` — `-1` when the target is unreachable. Ranking is by
least CPU time over repeated runs, so every part of the program is built
for speed as well as exactness.

## How it works

- **One streaming pass** — the input is parsed, the adjacency built and
  the queries grouped by source in a single pass, so the token list is
  never materialised.
- **Grouped + de-duplicated queries** — each distinct source is searched
  once, each distinct `(source, target)` pair answered once. The repeated
  -pairs test (50,000 queries over 25 pairs) is searched 6 times, not
  50,000.
- **Dijkstra per source, early stop** — the search stops as soon as that
  source's last target is settled. Distances live in version-stamped
  arrays, so a test with hundreds of sources (458 in the edge-graphs
  test, 291 in the many-sources test) pays no fresh N-sized list per
  source.
- **Dial's buckets for small weights** — when every weight is at most 64
  and `max weight * N <= 100,000`, bucket pushes/pops replace heap
  operations (about 1.7x faster than the heap on the weight-0/1/2 test).
- **Binary heap otherwise** — `heapq` (C implementation), adjacency as
  lists of `(neighbour, weight)` tuples, the fastest layout measured
  locally. Packed-int heaps and CSR layouts were measured and rejected
  (slower on this workload).

Exactness: all arithmetic is integer, never float, so path totals past
2^53 (up to about 10^16 on the hidden tests) stay exact. Zero-weight
edges and cycles, self-loops, parallel edges (lightest wins), `s == t`
(answer 0) and unreachable targets (`-1`) are all handled; the output is
deterministic (no clock, no randomness, no environment input, no reads
outside `/input`).

## Measured results

All 4 public examples pass byte-identically. Against a plain reference
(heapq Dijkstra, fresh distance list per source, early stop) on this
machine, net of a do-nothing null entry:

| case | ours (net) | reference (net) |
|------|-----------:|----------------:|
| p1-practice | 128 ms | 134 ms |
| ex1-brief / ex2-edges / ex3-single | ~4 ms | ~3 ms |

On a synthetic ties graph (12,345 nodes, 35,249 edges, weights 0/1/2,
3 sources, 10,000 queries) Dial runs in 62 ms vs 104 ms for the heap.

Ten hidden-test-shaped synthetic cases (edge graphs, no edges, random
sparse, long chain, fan-out, repeated pairs, many ties, road grid, many
sources, mixed) plus hand-made edge cases all agree exactly with an
independent oracle implementation. See `JUDGE-REVIEW.md` for the full
timings and the review against each ranked criterion in the kit's
`competition.yaml`.

## Run it

```sh
python3 main.py /input/<id>.in /output/<id>.out
```

With no arguments it reads the single file in `/input` and writes
`/output/<id>.out`, as the grader runs it.

## Files

- `main.py` — the whole solver (single file, Python standard library only)
- `LICENSE` — MIT
- `README.md` — this file
- `JUDGE-REVIEW.md` — review against each ranked criterion in the kit's
  `competition.yaml`
