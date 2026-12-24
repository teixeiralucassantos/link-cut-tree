"""A link-cut tree - built from scratch - representing a dynamic
forest with `link`, `cut`, `connected`, and O(log n) amortized
path-sum queries, backed by a splay tree per "preferred path".

A link-cut tree decomposes each tree in the forest into disjoint
**preferred paths**; each path is kept as a splay tree ordered by
depth (so an in-order walk of the splay tree gives the path
top-to-bottom), linked to the rest of the structure by a single
**path-parent** pointer from the path's topmost node to its parent
in the represented tree - a pointer that is *not* one of the splay
tree's own child pointers, which is what tells `_is_splay_root`
where one preferred path ends and the next begins.

The one operation everything else builds on is **`_access`**: it
walks from a node up to the root of its represented tree,
switching the preferred path to run through that node at every
step, leaving the node as the root of a splay tree whose in-order
walk is exactly the path from the forest's root down to it. Path
queries reuse `_access` by first calling **`_make_root`** (which
re-roots the whole represented tree at `u` using a lazy
subtree-reversal flag, `_flip`) and then `_access(v)` - after
that, `v`'s splay tree *is* the path from `u` to `v`, so its
aggregate sum is already sitting at `v`.
"""

from __future__ import annotations

__all__ = ["LinkCutTree", "AlreadyConnectedError", "NotAnEdgeError"]


class AlreadyConnectedError(Exception):
    """Raised by `link` when the two nodes are already in the
    same tree - linking them would create a cycle."""


class NotAnEdgeError(Exception):
    """Raised by `cut` when the given pair is not a tree edge."""


class _Node:
    __slots__ = ("left", "right", "parent", "value", "sum", "flipped")

    def __init__(self, value: int) -> None:
        self.left: "_Node | None" = None
        self.right: "_Node | None" = None
        self.parent: "_Node | None" = None
        self.value = value
        self.sum = value
        self.flipped = False


class LinkCutTree:
    """A dynamic forest of `n` nodes (0-indexed), each holding a
    value, supporting `link`, `cut`, `connected`, path-sum
    queries, and single-node value updates."""

    def __init__(self, values: list[int]) -> None:
        self._nodes = [_Node(value) for value in values]

    def _is_splay_root(self, node: _Node) -> bool:
        parent = node.parent
        return parent is None or (parent.left is not node and parent.right is not node)

    def _push_up(self, node: _Node) -> None:
        total = node.value
        if node.left is not None:
            total += node.left.sum
        if node.right is not None:
            total += node.right.sum
        node.sum = total

    def _push_down(self, node: _Node) -> None:
        if node.flipped:
            node.left, node.right = node.right, node.left
            if node.left is not None:
                node.left.flipped = not node.left.flipped
            if node.right is not None:
                node.right.flipped = not node.right.flipped
            node.flipped = False

    def _rotate(self, node: _Node) -> None:
        parent = node.parent
        grandparent = parent.parent
        was_splay_root = self._is_splay_root(parent)

        if parent.left is node:
            parent.left = node.right
            if node.right is not None:
                node.right.parent = parent
            node.right = parent
        else:
            parent.right = node.left
            if node.left is not None:
                node.left.parent = parent
            node.left = parent

        parent.parent = node
        node.parent = grandparent
        if not was_splay_root:
            if grandparent.left is parent:
                grandparent.left = node
            else:
                grandparent.right = node

        self._push_up(parent)
        self._push_up(node)

    def _splay(self, node: _Node) -> None:
        path = [node]
        walker = node
        while not self._is_splay_root(walker):
            walker = walker.parent
            path.append(walker)
        for ancestor in reversed(path):
            self._push_down(ancestor)

        while not self._is_splay_root(node):
            parent = node.parent
            grandparent = parent.parent
            if not self._is_splay_root(parent):
                if (grandparent.left is parent) == (parent.left is node):
                    self._rotate(parent)
                else:
                    self._rotate(node)
            self._rotate(node)

    def _access(self, node: _Node) -> None:
        self._splay(node)
        node.right = None
        self._push_up(node)

        current = node
        while current.parent is not None:
            ancestor = current.parent
            self._splay(ancestor)
            ancestor.right = current
            self._push_up(ancestor)
            self._splay(node)
            current = node

    def _make_root(self, node: _Node) -> None:
        self._access(node)
        node.flipped = not node.flipped

    def _find_root(self, node: _Node) -> _Node:
        self._access(node)
        current = node
        self._push_down(current)
        while current.left is not None:
            current = current.left
            self._push_down(current)
        self._splay(current)
        return current

    def connected(self, u: int, v: int) -> bool:
        if u == v:
            return True
        return self._find_root(self._nodes[u]) is self._find_root(self._nodes[v])

    def link(self, u: int, v: int) -> None:
        """Adds a tree edge between `u` and `v`, merging their
        trees. Raises `AlreadyConnectedError` if they are already
        connected."""
        node_u, node_v = self._nodes[u], self._nodes[v]
        self._make_root(node_u)
        if self._find_root(node_v) is node_u:
            raise AlreadyConnectedError(f"{u} and {v} are already connected")
        node_u.parent = node_v

    def cut(self, u: int, v: int) -> None:
        """Removes the tree edge between `u` and `v`. Raises
        `NotAnEdgeError` if there is no such edge."""
        node_u, node_v = self._nodes[u], self._nodes[v]
        self._make_root(node_u)
        self._access(node_v)

        if node_v.left is not node_u or node_u.right is not None:
            raise NotAnEdgeError(f"({u}, {v}) is not a tree edge")

        node_v.left.parent = None
        node_v.left = None
        self._push_up(node_v)

    def update(self, node: int, value: int) -> None:
        target = self._nodes[node]
        self._access(target)
        target.value = value
        self._push_up(target)

    def query_path(self, u: int, v: int) -> int:
        """Returns the sum of every node's value on the path
        from `u` to `v`. `u` and `v` must be connected."""
        node_u, node_v = self._nodes[u], self._nodes[v]
        if not self.connected(u, v):
            raise NotAnEdgeError(f"{u} and {v} are not connected")

        self._make_root(node_u)
        self._access(node_v)
        return node_v.sum
