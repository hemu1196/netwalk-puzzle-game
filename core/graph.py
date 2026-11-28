"""
Graph Data Structures & Disjoint Set Union (DSU) for Netwalk.
Represents the grid as an undirected graph G = (V, E).
"""

import copy
from typing import Set, Tuple, List, Dict, Optional
from .constants import DIRS, OPPOSITE, ROTATE_CW, ROTATE_CCW, classify_tile_shape


class DisjointSetUnion:
    """
    Disjoint Set Union (DSU) / Union-Find data structure.
    Implements:
    - Path compression: O(alpha(V)) amortized find
    - Union by rank: Keeps trees balanced
    Essential DAA concept used in Kruskal's Spanning Tree Algorithm and Cycle Detection.
    """
    def __init__(self, elements):
        self.parent = {x: x for x in elements}
        self.rank = {x: 0 for x in elements}
        self.num_sets = len(elements)

    def find(self, i):
        # Path compression heuristic
        if self.parent[i] != i:
            self.parent[i] = self.find(self.parent[i])
        return self.parent[i]

    def union(self, i, j) -> bool:
        """
        Unites the set containing i and the set containing j.
        Returns True if they were in different sets, False if already in the same set (cycle).
        """
        root_i = self.find(i)
        root_j = self.find(j)
        if root_i == root_j:
            return False  # Already connected -> cycle detected!

        # Union by rank heuristic
        if self.rank[root_i] < self.rank[root_j]:
            self.parent[root_i] = root_j
        elif self.rank[root_i] > self.rank[root_j]:
            self.parent[root_j] = root_i
        else:
            self.parent[root_j] = root_i
            self.rank[root_i] += 1

        self.num_sets -= 1
        return True

    def is_connected(self, i, j) -> bool:
        return self.find(i) == self.find(j)


class Tile:
    """
    Represents a vertex in the Netwalk graph.
    Connections represent outgoing half-edges (N, E, S, W).
    """
    def __init__(self, r: int, c: int, connections: Optional[Set[str]] = None, is_power: bool = False):
        self.r = r
        self.c = c
        self.connections: Set[str] = set(connections) if connections else set()
        self.is_power: bool = is_power
        self.locked: bool = False

    def rotate_cw(self):
        """Rotates connections 90 degrees clockwise."""
        if not self.is_power and not self.locked:
            self.connections = {ROTATE_CW[d] for d in self.connections}

    def rotate_ccw(self):
        """Rotates connections 90 degrees counter-clockwise."""
        if not self.is_power and not self.locked:
            self.connections = {ROTATE_CCW[d] for d in self.connections}

    @property
    def degree(self) -> int:
        """Graph degree of the vertex."""
        return len(self.connections)

    @property
    def shape_info(self) -> Tuple[str, int]:
        return classify_tile_shape(self.connections)

    def clone(self) -> 'Tile':
        t = Tile(self.r, self.c, set(self.connections), self.is_power)
        t.locked = self.locked
        return t

    def __repr__(self):
        conns = "".join(sorted(self.connections))
        power_str = "⚡" if self.is_power else ""
        return f"Tile({self.r},{self.c},[{conns}]{power_str})"


class NetGraph:
    """
    Represents the full N x N Netwalk Grid as an Adjacency Graph.
    """
    def __init__(self, size: int):
        self.size = size
        self.power_r = size // 2
        self.power_c = size // 2
        self.grid: List[List[Tile]] = [
            [Tile(r, c, is_power=(r == self.power_r and c == self.power_c))
             for c in range(size)]
            for r in range(size)
        ]

    def get_tile(self, r: int, c: int) -> Optional[Tile]:
        if 0 <= r < self.size and 0 <= c < self.size:
            return self.grid[r][c]
        return None

    def get_neighbors(self, r: int, c: int) -> List[Tuple[str, int, int]]:
        """Returns list of valid adjacent coordinates: (dir, nr, nc)."""
        valid = []
        for d, (dr, dc) in DIRS.items():
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.size and 0 <= nc < self.size:
                valid.append((d, nr, nc))
        return valid

    def has_edge(self, r1: int, c1: int, r2: int, c2: int) -> bool:
        """Checks if a valid two-way connected electrical edge exists between (r1,c1) and (r2,c2)."""
        t1 = self.get_tile(r1, c1)
        t2 = self.get_tile(r2, c2)
        if not t1 or not t2:
            return False

        dr, dc = r2 - r1, c2 - c1
        # Find direction from t1 to t2
        direction = None
        for d, (vdr, vdc) in DIRS.items():
            if dr == vdr and dc == vdc:
                direction = d
                break

        if not direction:
            return False

        return (direction in t1.connections) and (OPPOSITE[direction] in t2.connections)

    def get_active_adjacency_list(self) -> Dict[Tuple[int, int], List[Tuple[int, int]]]:
        """
        Builds the current active adjacency list where edges are properly matched.
        Used for BFS/DFS power propagation and cycle detection.
        """
        adj: Dict[Tuple[int, int], List[Tuple[int, int]]] = {
            (r, c): [] for r in range(self.size) for c in range(self.size)
        }
        for r in range(self.size):
            for c in range(self.size):
                tile = self.grid[r][c]
                for d in tile.connections:
                    dr, dc = DIRS[d]
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < self.size and 0 <= nc < self.size:
                        neighbor = self.grid[nr][nc]
                        if OPPOSITE[d] in neighbor.connections:
                            adj[(r, c)].append((nr, nc))
        return adj

    def clone(self) -> 'NetGraph':
        new_graph = NetGraph(self.size)
        for r in range(self.size):
            for c in range(self.size):
                new_graph.grid[r][c] = self.grid[r][c].clone()
        return new_graph
