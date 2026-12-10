"""Exact shortest-path solver for make.fun (Python 3.13, stdlib only).

Reads one case from /input/<id>.in, writes one answer line per query to
/output/<id>.out.  For every query (s, t) the exact minimum total weight of
a directed path from s to t, or -1 when t is unreachable from s.  Weights
are non-negative integers up to 10^12, so path totals can pass 2**53 and
are kept as exact Python ints throughout (never floats).

Speed design (ranking is by least CPU time over repeated runs):
- one streaming pass over the input: parse, build adjacency and group the
  queries by source in a single pass, so the token list is never kept;
- queries grouped by source and de-duplicated by (source, target), so each
  distinct source is searched once and each distinct pair answered once;
- Dijkstra per source that stops as soon as that source's last target is
  settled, with version-stamped distance arrays (no fresh N-sized list per
  source, which matters on the many-source tests);
- Dial's bucket algorithm when every weight is small (max weight <= 64 and
  max weight * N <= 100000, which bounds the bucket scan): bucket pushes
  and pops replace heap operations, about 1.7x faster than the heap on
  weight-0/1/2 graphs;
- binary heap (heapq, C implementation) otherwise, adjacency as lists of
  (neighbour, weight) tuples, the fastest layout measured locally.
"""

import gc
import os
import sys
from heapq import heappop, heappush


def main():
    gc.disable()
    argv = sys.argv
    if len(argv) > 1:
        in_path = argv[1]
        out_path = argv[2] if len(argv) > 2 else None
    else:
        in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        names = sorted(os.listdir(in_dir))
        in_path = os.path.join(in_dir, names[0])
        out_path = os.path.join(out_dir, names[0][:-3] + ".out")
    with open(in_path, "rb") as f:
        data = f.read()

    # One streaming pass: parse ints, build adjacency, group queries.
    it = iter(map(int, data.split()))
    n = next(it)
    m = next(it)
    q = next(it)
    adj = [[] for _ in range(n)]
    appends = [a.append for a in adj]
    max_w = 0
    for _ in range(m):
        u = next(it)
        v = next(it)
        w = next(it)
        if w > max_w:
            max_w = w
        appends[u]((v, w))
    # by_src[s] = {t: [query indexes]}; s == t answered 0 below.
    by_src = {}
    get_src = by_src.get
    for qi in range(q):
        s = next(it)
        t = next(it)
        d = get_src(s)
        if d is None:
            d = by_src[s] = {}
        if t in d:
            d[t].append(qi)
        else:
            d[t] = [qi]

    ans = [""] * q
    if m == 0:
        # No edges: only s == t is reachable, at distance 0.
        for s, tgts in by_src.items():
            for t, idxs in tgts.items():
                val = "0" if t == s else "-1"
                for qi in idxs:
                    ans[qi] = val
    else:
        dist = [0] * n
        seen = [0] * n
        istgt = [0] * n
        use_dial = max_w <= 64 and max_w * n <= 100000
        mark = 0
        for s, tgts in by_src.items():
            mark += 1
            # Mark targets except s itself: s == t is answered 0 above
            # and must not be counted again when s is popped, or the
            # search would stop one target early and leave one blank.
            for t in tgts:
                if t != s:
                    istgt[t] = mark
            rem = len(tgts)
            if s in tgts:
                for qi in tgts[s]:
                    ans[qi] = "0"
                rem -= 1
            if rem == 0:
                continue
            if not adj[s]:
                for t, idxs in tgts.items():
                    if t != s:
                        for qi in idxs:
                            ans[qi] = "-1"
                continue
            dist[s] = 0
            seen[s] = mark
            if use_dial:
                rem = _dial(adj, s, tgts, dist, seen, istgt, mark, rem, ans, max_w)
            else:
                rem = _heap(adj, s, tgts, dist, seen, istgt, mark, rem, ans)
            if rem:
                for t, idxs in tgts.items():
                    if ans[idxs[0]] == "":
                        for qi in idxs:
                            ans[qi] = "-1"

    data = ("\n".join(ans) + "\n").encode()
    if out_path is None:
        sys.stdout.buffer.write(data)
    else:
        out_dir = os.path.dirname(out_path)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(data)


def _heap(adj, s, tgts, dist, seen, istgt, mark, rem, ans):
    """Binary-heap Dijkstra from s until every target in tgts is settled.

    Returns how many targets are still unsettled (0 when all were found).
    """
    heap = [(0, s)]
    push = heappush
    pop = heappop
    while heap:
        d, u = pop(heap)
        if d != dist[u]:
            continue
        if istgt[u] == mark:
            rem -= 1
            for qi in tgts[u]:
                ans[qi] = str(d)
            if rem == 0:
                return 0
        for v, w in adj[u]:
            nd = d + w
            if seen[v] != mark or nd < dist[v]:
                seen[v] = mark
                dist[v] = nd
                push(heap, (nd, v))
    return rem


def _dial(adj, s, tgts, dist, seen, istgt, mark, rem, ans, max_w):
    """Dial's bucket Dijkstra for small integer weights.

    Pending distances always lie within [d, d + max_w], so max_w + 1
    circular buckets hold them all.  The bucket scan advances d only up
    to the largest settled distance, at most max_w * N by the caller's
    guard, so the scan stays cheap.  Returns unsettled targets left.
    """
    mod = max_w + 1
    buckets = [[] for _ in range(mod)]
    buckets[0].append(s)
    inheap = 1
    d = 0
    while rem:
        if inheap == 0:
            return rem
        while not buckets[d % mod]:
            d += 1
        b = buckets[d % mod]
        while b:
            u = b.pop()
            inheap -= 1
            if dist[u] != d:
                continue
            if istgt[u] == mark:
                rem -= 1
                for qi in tgts[u]:
                    ans[qi] = str(d)
                if rem == 0:
                    return 0
            for v, w in adj[u]:
                nd = d + w
                if seen[v] != mark or nd < dist[v]:
                    seen[v] = mark
                    dist[v] = nd
                    buckets[nd % mod].append(v)
                    inheap += 1
    return rem


if __name__ == "__main__":
    main()
