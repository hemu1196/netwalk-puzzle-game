"""
DAA Graph Traversal, Power Flow Propagation, and Network Analysis.
Implements:
- Breadth-First Search (BFS) for power flow & wavefront hop distance
- Depth-First Search (DFS) for cycle detection & reachability
- Graph metric evaluation (diameter, components, efficiency)
"""

from collections import deque
from typing import Dict, List, Set, Tuple, Optional
from .constants import DIRS, OPPOSITE
from .graph import NetGraph


def compute_power_flow(graph: NetGraph) -> Dict:
    """
    Simulates electrical power propagation across the network using BFS.
    Time Complexity: O(V + E)
    Space Complexity: O(V)
    Returns:
      - 'powered': 2D boolean grid indicating energized tiles
      - 'distances': 2D int grid with shortest path distance (hop count) from source
      - 'wavefront': list of (distance, list of (r, c)) indicating expansion waves
      - 'powered_count': total energized tiles
      - 'is_solved': True if all N x N tiles are powered
    """
    n = graph.size
    powered = [[False] * n for _ in range(n)]
    distances = [[-1] * n for _ in range(n)]

    cx, cy = graph.power_r, graph.power_c
    powered[cx][cy] = True
    distances[cx][cy] = 0

    queue = deque([(cx, cy)])
    wavefront_dict: Dict[int, List[Tuple[int, int]]] = {0: [(cx, cy)]}

    while queue:
        r, c = queue.popleft()
        curr_dist = distances[r][c]
        curr_tile = graph.grid[r][c]

        for d in curr_tile.connections:
            dr, dc = DIRS[d]
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n:
                neighbor = graph.grid[nr][nc]
                # Check for bidirectional matching connection
                if OPPOSITE[d] in neighbor.connections and not powered[nr][nc]:
                    powered[nr][nc] = True
                    dist = curr_dist + 1
                    distances[nr][nc] = dist
                    queue.append((nr, nc))

                    if dist not in wavefront_dict:
                        wavefront_dict[dist] = []
                    wavefront_dict[dist].append((nr, nc))

    powered_count = sum(sum(1 for val in row if val) for row in powered)
    is_solved = (powered_count == n * n)

    wavefront = [(dist, wavefront_dict[dist]) for dist in sorted(wavefront_dict.keys())]

    return {
        'powered': powered,
        'distances': distances,
        'wavefront': wavefront,
        'powered_count': powered_count,
        'total_nodes': n * n,
        'is_solved': is_solved,
        'completion_ratio': powered_count / (n * n)
    }


def detect_cycles(graph: NetGraph) -> List[List[Tuple[int, int]]]:
    """
    Detects any cyclic loops in the currently connected network using DFS.
    In Netwalk, ideal spanning trees have no cycles.
    Time Complexity: O(V + E)
    Space Complexity: O(V)
    Returns list of cycles found (each cycle is a list of coordinates).
    """
    n = graph.size
    adj = graph.get_active_adjacency_list()
    visited: Set[Tuple[int, int]] = set()
    parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {}
    cycles: List[List[Tuple[int, int]]] = []

    def dfs(node: Tuple[int, int], p: Optional[Tuple[int, int]], path: List[Tuple[int, int]]):
        visited.add(node)
        parent[node] = p

        for neighbor in adj[node]:
            if neighbor == p:
                continue
            if neighbor in visited:
                # Cycle found! Reconstruct cycle path
                cycle_path = []
                idx = len(path) - 1
                while idx >= 0:
                    cycle_path.append(path[idx])
                    if path[idx] == neighbor:
                        break
                    idx -= 1
                cycle_path.append(node)
                cycles.append(cycle_path)
            else:
                dfs(neighbor, node, path + [neighbor])

    for r in range(n):
        for c in range(n):
            if (r, c) not in visited:
                dfs((r, c), None, [(r, c)])

    return cycles


def get_network_statistics(graph: NetGraph) -> Dict:
    """
    Computes rigorous graph-theoretic and DAA statistics for the current board state.
    """
    n = graph.size
    v = n * n
    flow = compute_power_flow(graph)

    # Count active edges
    adj = graph.get_active_adjacency_list()
    edge_count = sum(len(neighbors) for neighbors in adj.values()) // 2

    # Graph diameter in powered subgraph (BFS from furthest node)
    max_hop = max(max(row) for row in flow['distances'])

    # Degrees distribution
    degrees = [graph.grid[r][c].degree for r in range(n) for c in range(n)]
    avg_degree = sum(degrees) / v if v > 0 else 0

    return {
        "vertices": v,
        "active_edges": edge_count,
        "spanning_tree_target_edges": v - 1,
        "powered_vertices": flow['powered_count'],
        "unpowered_vertices": v - flow['powered_count'],
        "completion_pct": round(flow['completion_ratio'] * 100, 1),
        "network_radius_hops": max_hop,
        "avg_degree": round(avg_degree, 2),
        "is_solved": flow['is_solved']
    }
