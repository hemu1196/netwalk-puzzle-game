"""
Unit Test Suite for Netwalk: Human vs Computer Game Edition (DAA)
Tests:
- DSU (Path Compression & Union by Rank)
- Spanning Tree Generators (Kruskal, Prim, DFS) for N=3, 5, 7, 11
- BFS Power Flow & Terminal light detection
- Route Protection invariants
- AI Turn and Lookahead
"""

import unittest
from app import (
    DisjointSetUnion,
    generate_kruskal,
    generate_prim,
    generate_dfs,
    get_core_position,
    find_terminal_lights,
    bfs_power_flow,
    scramble_board,
    ai_greedy_lookahead,
    rot_cw,
    N_DIR, E_DIR, S_DIR, W_DIR
)


class TestNetwalkDAA(unittest.TestCase):

    def test_dsu_union_find(self):
        """Test Disjoint Set Union operations and cycle detection."""
        dsu = DisjointSetUnion(5)
        self.assertTrue(dsu.union(0, 1))
        self.assertTrue(dsu.union(2, 3))
        self.assertTrue(dsu.union(1, 2))
        self.assertEqual(dsu.find(0), dsu.find(3))
        # Already connected -> cycle detected
        self.assertFalse(dsu.union(0, 3))

    def test_generators_produce_exact_spanning_trees(self):
        """Test Kruskal, Prim, and DFS for sizes 3, 5, 7, 11."""
        for n in [3, 5, 7, 11]:
            core = get_core_position(n)
            for gen_name, gen_func in [
                ("Kruskal", generate_kruskal),
                ("Prim", generate_prim),
                ("DFS", generate_dfs)
            ]:
                with self.subTest(generator=gen_name, size=n):
                    grid, edges = gen_func(n, core)
                    # Spanning tree invariant: |E| = |V| - 1
                    self.assertEqual(len(edges), n * n - 1)
                    # Full connectivity from core
                    flow = bfs_power_flow(grid, n, core)
                    self.assertEqual(len(flow), n * n)
                    # Terminals exist
                    terminals = find_terminal_lights(grid, n, core)
                    self.assertGreaterEqual(len(terminals), 1)

    def test_route_protection_invariants(self):
        """Test that locked energized routes protect tiles from illegal moves."""
        n = 5
        core = get_core_position(n)
        grid, _ = generate_kruskal(n, core)
        terminals = find_terminal_lights(grid, n, core)
        scrambled = scramble_board(grid, n, core, terminals)
        flow = bfs_power_flow(scrambled, n, core)

        # Core and any energized tiles are locked
        locked = {core: True}
        for t in flow:
            locked[t] = True

        # Candidate tiles must not include locked tiles
        ai_r, ai_c, _ = ai_greedy_lookahead(scrambled, n, core, flow, locked, terminals)
        self.assertFalse(locked.get((ai_r, ai_c), False))


if __name__ == "__main__":
    unittest.main()
