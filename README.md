# link-cut-tree

A link-cut tree - built entirely from scratch - representing a
dynamic forest with `link`, `cut`, `connected`, and amortized
O(log n) path-sum queries, backed by a splay tree per preferred
path.

## Decisions worth knowing

- **Each tree in the forest is decomposed into disjoint preferred
  paths**, each kept as a splay tree ordered by depth, linked to
  the rest of the structure by a single **path-parent** pointer
  from the path's topmost node - a pointer that is deliberately
  not one of the splay tree's own child pointers, which is what
  `_is_splay_root` uses to tell one preferred path from the next.
- **`_access` is the one operation everything else builds on**:
  walking from a node up to the root of its represented tree,
  switching the preferred path to run through that node at every
  step, leaving the node as the root of a splay tree whose
  in-order walk is exactly the path from the forest's root down to
  it.
- **Path queries re-root the tree first**: `_make_root(u)` calls
  `_access(u)` and then sets a lazy reversal flag on it, so that a
  following `_access(v)` leaves `v`'s splay tree holding exactly
  the path from `u` to `v` (not from the old root to `v`) - its
  aggregate sum is then sitting directly at `v`.
- **The lazy reversal flag (`flipped`) is pushed down lazily**,
  the same discipline a lazy segment tree uses, swapping a node's
  children and propagating the flag to them only when that node is
  about to be inspected or rotated through - never eagerly.

## Usage

```python
from link_cut_tree import LinkCutTree

network = LinkCutTree([5, 3, 8, 2, 7])
network.link(0, 1)
network.link(1, 2)

network.connected(0, 2)     # True
network.query_path(0, 2)     # 5 + 3 + 8
network.cut(0, 1)
network.connected(0, 2)      # False
```

## Tests

`pytest` (11 tests) plus an end-to-end demo: a shipping-network
connectivity-and-transit-cost scenario with routes linked and cut
over time, a dedicated re-rooting test (`query_path(v, u) ==
query_path(u, v)`, directly exercising the lazy-reversal flag),
and 20 random trials (50 mixed link/cut/update operations each)
matched against brute-force BFS connectivity and path-sum scans.

- `test_many_random_operations_match_brute_force_connectivity_and_path_sums`
  is the strongest available correctness check - confirming both
  `connected` and `query_path` agree with brute-force references
  across many random operation sequences, which is exactly what
  would catch splaying, access, or the lazy-reversal flag
  corrupting the represented forest.

## Known limitations

- Only path-sum is implemented as the splay tree's aggregate;
  other path statistics (max, count) would need the same
  `_push_up`/`_push_down` machinery with a different combine rule.
- `query_path` raises if the two nodes are not connected, rather
  than returning a sentinel value - callers must check
  `connected` first if that distinction matters to them.
