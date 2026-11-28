"""
Spanning Tree Generation Algorithms for Netwalk Puzzle.
Demonstrates core DAA Spanning Tree algorithms:
1. Randomized DFS (Recursive Backtracker) - O(V + E)
2. Kruskal's Algorithm with DSU - O(E log E)
3. Prim's Algorithm with Priority Queue - O(E log V)
"""

import random
import heapq
from enum import Enum
from typing import List, Tuple, Set
from .constants import DIRS, OPPOSITE
from .graph import NetGraph, DisjointSetUnion


class GenerationAlgorithm(str, Enum):
    DFS = "Randomized DFS (Backtracker)"
    KRUSKAL = "Kruskal's Algorithm (DSU)"
    PRIM = "Prim's Algorithm (Priority Queue)"


def generate_spanning_tree(graph: NetGraph, algorithm: GenerationAlgorithm = GenerationAlgorithm.DFS) -> NetGraph:
    """
    Constructs a connected spanning tree on graph.grid.
    Clears all existing connections and guarantees:
    - Every tile is reachable from the central power source
    - Total edges |E| = |V| - 1 = N^2 - 1
    - Exactly 0 cycles in the solved configuration
    """
    n = graph.size
    for row in graph.grid:
        for tile in row:
            tile.connections.clear()

    if algorithm == GenerationAlgorithm.KRUSKAL:
        _generate_kruskal(graph)
    elif algorithm == GenerationAlgorithm.PRIM:
        _generate_prim(graph)
    else:
        _generate_dfs(graph)

    return graph


def _generate_dfs(graph: NetGraph):
    """
    Randomized DFS (Recursive Backtracker).
    Time Complexity: O(V + E) where V = N^2, E <= 2*N*(N-1)
    Space Complexity: O(V) for visited set & stack
    """
    n = graph.size
    visited: Set[Tuple[int, int]] = set()
    cx, cy = graph.power_r, graph.power_c
    visited.add((cx, cy))
    stack = [(cx, cy)]

    while stack:
        r, c = stack[-1]
        unvisited_neighbors = []
        for d, nr, nc in graph.get_neighbors(r, c):
            if (nr, nc) not in visited:
                unvisited_neighbors.append((d, nr, nc))

        if not unvisited_neighbors:
            stack.pop()
        else:
            d, nr, nc = random.choice(unvisited_neighbors)
            graph.grid[r][c].connections.add(d)
            graph.grid[nr][nc].connections.add(OPPOSITE[d])
            visited.add((nr, nc))
            stack.append((nr, nc))


def _generate_kruskal(graph: NetGraph):
    """
    Kruskal's Spanning Tree Algorithm using Disjoint Set Union (DSU).
    Time Complexity: O(E log E) to sort edges + O(E * alpha(V)) for DSU operations.
    Space Complexity: O(V + E) for DSU parent/rank tables and edge list.
    """
    n = graph.size
    all_vertices = [(r, c) for r in range(n) for c in range(n)]
    dsu = DisjointSetUnion(all_vertices)

    # Collect all possible grid edges
    edges: List[Tuple[float, Tuple[int, int], Tuple[int, int], str]] = []
    for r in range(n):
        for c in range(n):
            # Check East and South to avoid duplicate undirected edges
            if c + 1 < n:
                edges.append((random.random(), (r, c), (r, c + 1), 'E'))
            if r + 1 < n:
                edges.append((random.random(), (r, c), (r + 1, c), 'S'))

    # Sort edges by random weight (Greedy selection)
    edges.sort(key=lambda x: x[0])

    edges_added = 0
    total_needed = n * n - 1

    for weight, u, v, direction in edges:
        if dsu.union(u, v):
            ur, uc = u
            vr, vc = v
            graph.grid[ur][uc].connections.add(direction)
            graph.grid[vr][vc].connections.add(OPPOSITE[direction])
            edges_added += 1
            if edges_added == total_needed:
                break


def _generate_prim(graph: NetGraph):
    """
    Prim's Algorithm using a Min-Heap (Priority Queue).
    Grows the tree radially outward from the central power source.
    Time Complexity: O(E log V)
    Space Complexity: O(V + E) for priority queue and visited tracker.
    """
    n = graph.size
    visited: Set[Tuple[int, int]] = set()
    cx, cy = graph.power_r, graph.power_c
    visited.add((cx, cy))

    # Priority queue stores: (weight, (from_r, from_c), (to_r, to_c), direction)
    pq = []

    for d, nr, nc in graph.get_neighbors(cx, cy):
        heapq.heappush(pq, (random.random(), (cx, cy), (nr, nc), d))

    while pq and len(visited) < n * n:
        weight, (fr, fc), (tr, tc), direction = heapq.heappop(pq)
        if (tr, tc) in visited:
            continue

        visited.add((tr, tc))
        graph.grid[fr][fc].connections.add(direction)
        graph.grid[tr][tc].connections.add(OPPOSITE[direction])

        for d, nr, nc in graph.get_neighbors(tr, tc):
            if (nr, nc) not in visited:
                heapq.heappush(pq, (random.random(), (tr, tc), (nr, nc), d))
