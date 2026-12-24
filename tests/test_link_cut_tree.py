import random

import pytest

from link_cut_tree import AlreadyConnectedError, LinkCutTree, NotAnEdgeError


def _brute_force_connected(edges, u, v):
    adjacency: dict[int, set[int]] = {}
    for a, b in edges:
        adjacency.setdefault(a, set()).add(b)
        adjacency.setdefault(b, set()).add(a)
    if u == v:
        return True
    visited = {u}
    stack = [u]
    while stack:
        current = stack.pop()
        for neighbor in adjacency.get(current, ()):
            if neighbor == v:
                return True
            if neighbor not in visited:
                visited.add(neighbor)
                stack.append(neighbor)
    return False


def _brute_force_path(edges, u, v):
    adjacency: dict[int, set[int]] = {}
    for a, b in edges:
        adjacency.setdefault(a, set()).add(b)
        adjacency.setdefault(b, set()).add(a)
    parent = {u: None}
    stack = [u]
    while stack:
        current = stack.pop()
        if current == v:
            break
        for neighbor in adjacency.get(current, ()):
            if neighbor not in parent:
                parent[neighbor] = current
                stack.append(neighbor)
    path = []
    current = v
    while current is not None:
        path.append(current)
        current = parent[current]
    return path


class TestLinkCutTree:
    def test_isolated_nodes_are_not_connected(self):
        tree = LinkCutTree([1, 2, 3])
        assert tree.connected(0, 0)
        assert not tree.connected(0, 1)

    def test_link_connects_two_nodes(self):
        tree = LinkCutTree([1, 2])
        tree.link(0, 1)
        assert tree.connected(0, 1)

    def test_linking_already_connected_nodes_raises(self):
        tree = LinkCutTree([1, 2, 3])
        tree.link(0, 1)
        tree.link(1, 2)
        with pytest.raises(AlreadyConnectedError):
            tree.link(0, 2)

    def test_cut_disconnects_two_nodes(self):
        tree = LinkCutTree([1, 2, 3])
        tree.link(0, 1)
        tree.link(1, 2)
        tree.cut(1, 2)
        assert tree.connected(0, 1)
        assert not tree.connected(0, 2)

    def test_cutting_a_nonexistent_edge_raises(self):
        tree = LinkCutTree([1, 2])
        with pytest.raises(NotAnEdgeError):
            tree.cut(0, 1)

    def test_path_query_sums_every_node_on_the_path(self):
        tree = LinkCutTree([10, 20, 30, 40])
        tree.link(0, 1)
        tree.link(1, 2)
        tree.link(2, 3)
        assert tree.query_path(0, 3) == 10 + 20 + 30 + 40

    def test_querying_a_path_between_unconnected_nodes_raises(self):
        tree = LinkCutTree([1, 2, 3])
        with pytest.raises(NotAnEdgeError):
            tree.query_path(0, 2)

    def test_update_changes_a_single_node_and_is_reflected_in_queries(self):
        tree = LinkCutTree([1, 1, 1])
        tree.link(0, 1)
        tree.link(1, 2)
        tree.update(1, 100)
        assert tree.query_path(0, 2) == 102

    def test_relinking_after_a_cut_works(self):
        tree = LinkCutTree([1, 2, 3])
        tree.link(0, 1)
        tree.cut(0, 1)
        tree.link(0, 2)
        assert tree.connected(0, 2)
        assert not tree.connected(0, 1)

    def test_re_rooting_does_not_corrupt_later_queries(self):
        """Making u the root of its tree (via make_root inside
        link/query_path) must not leave stale parent/child or
        flip state that corrupts a later query - this directly
        exercises the lazy-reversal flag."""
        tree = LinkCutTree([1, 2, 3, 4])
        tree.link(0, 1)
        tree.link(1, 2)
        tree.link(2, 3)
        assert tree.query_path(3, 0) == tree.query_path(0, 3)
        assert tree.query_path(1, 2) == 2 + 3


class TestRandomStressAgainstBruteForce:
    def test_many_random_operations_match_brute_force_connectivity_and_path_sums(self):
        """The core correctness property: connected() and
        query_path() must match brute-force BFS reference scans,
        across many random sequences of link/cut/update
        operations - this is the strongest available check that
        splaying, access, and the lazy-reversal flag never corrupt
        the represented forest."""
        rng = random.Random(1)
        for _ in range(20):
            size = rng.randint(2, 15)
            values = [rng.randint(-20, 20) for _ in range(size)]
            tree = LinkCutTree(list(values))
            edges: set[tuple[int, int]] = set()

            for _ in range(50):
                a = rng.randint(0, size - 1)
                b = rng.randint(0, size - 1)
                if a == b:
                    continue

                roll = rng.random()
                if roll < 0.45:
                    already_connected = _brute_force_connected(edges, a, b)
                    if already_connected:
                        with pytest.raises(AlreadyConnectedError):
                            tree.link(a, b)
                    else:
                        tree.link(a, b)
                        edges.add((a, b))
                elif roll < 0.9:
                    is_edge = (a, b) in edges or (b, a) in edges
                    if is_edge:
                        tree.cut(a, b)
                        edges.discard((a, b))
                        edges.discard((b, a))
                    else:
                        with pytest.raises(NotAnEdgeError):
                            tree.cut(a, b)
                else:
                    new_value = rng.randint(-20, 20)
                    tree.update(a, new_value)
                    values[a] = new_value

            for a in range(size):
                for b in range(size):
                    expected_connected = _brute_force_connected(edges, a, b)
                    assert tree.connected(a, b) == expected_connected
                    if expected_connected:
                        path = _brute_force_path(edges, a, b)
                        assert tree.query_path(a, b) == sum(values[node] for node in path)
