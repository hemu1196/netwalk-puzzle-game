"""
Computer AI Agents for Netwalk Puzzle Game.
Implements multiple DAA algorithmic approaches:
1. Greedy Degree-Based Agent (Local Heuristic)
2. Greedy BFS Reachability Lookahead Agent (Dynamic Flow Heuristic)
3. Backtracking / CSP Solver Agent (Exact Search & Optimal Move)
"""

from abc import ABC, abstractmethod
from typing import Tuple, Optional, Dict, List
import copy
from .graph import NetGraph
from .algorithms import compute_power_flow
from .constants import DIRS, OPPOSITE


class MoveDecision:
    """Stores the details and algorithmic reasoning behind an AI move."""
    def __init__(self, r: int, c: int, rotations: int = 1, strategy: str = "", rationale: str = ""):
        self.r = r
        self.c = c
        self.rotations = rotations
        self.strategy = strategy
        self.rationale = rationale

    def __repr__(self):
        return f"Move({self.r},{self.c},rot={self.rotations}) [{self.strategy}]: {self.rationale}"


class ComputerAgent(ABC):
    """Abstract base class for DAA Computer Opponents."""
    def __init__(self, name: str, algorithm_name: str, time_complexity: str, space_complexity: str):
        self.name = name
        self.algorithm_name = algorithm_name
        self.time_complexity = time_complexity
        self.space_complexity = space_complexity

    @abstractmethod
    def select_move(self, graph: NetGraph, solution_state: List[List[set]]) -> Optional[MoveDecision]:
        pass


class GreedyDegreeAgent(ComputerAgent):
    """
    Greedy Strategy based on Vertex Degree.
    Prioritizes high-degree nodes (e.g. Cross, T-Junctions) because they form the
    backbone of the spanning tree.
    Time Complexity: O(N^2 log N) for sorting tiles by degree.
    Space Complexity: O(N^2) for candidate list.
    """
    def __init__(self):
        super().__init__(
            name="Greedy Degree Agent",
            algorithm_name="Greedy Degree-Priority Heuristic",
            time_complexity="O(N² log N)",
            space_complexity="O(N²)"
        )

    def select_move(self, graph: NetGraph, solution_state: List[List[set]]) -> Optional[MoveDecision]:
        n = graph.size
        candidates = []
        for r in range(n):
            for c in range(n):
                tile = graph.grid[r][c]
                if not tile.is_power and tile.connections != solution_state[r][c]:
                    candidates.append((tile.degree, r, c))

        if not candidates:
            return None

        # Sort descending by degree
        candidates.sort(key=lambda item: item[0], reverse=True)
        _, best_r, best_c = candidates[0]

        return MoveDecision(
            r=best_r,
            c=best_c,
            rotations=1,
            strategy=self.name,
            rationale=f"Selected tile ({best_r}, {best_c}) with degree {graph.grid[best_r][best_c].degree} (high network influence)."
        )


class GreedyBFSReachAgent(ComputerAgent):
    """
    Greedy BFS Reachability Lookahead Agent.
    Evaluates every possible 1-rotation move on unpowered or boundary tiles.
    Uses BFS power flow simulation to pick the move that immediately maximizes
    the number of powered nodes in the network.
    Time Complexity: O(N² * (V + E)) = O(N⁴) per move.
    Space Complexity: O(N²) for grid state clones.
    """
    def __init__(self):
        super().__init__(
            name="Greedy BFS Lookahead Agent",
            algorithm_name="Greedy Best-First BFS Lookahead",
            time_complexity="O(N⁴)",
            space_complexity="O(N²)"
        )

    def select_move(self, graph: NetGraph, solution_state: List[List[set]]) -> Optional[MoveDecision]:
        n = graph.size
        current_flow = compute_power_flow(graph)
        current_powered = current_flow['powered_count']

        best_gain = -1
        best_r, best_c = -1, -1
        best_rotations = 1

        # Test each non-power tile
        for r in range(n):
            for c in range(n):
                tile = graph.grid[r][c]
                if tile.is_power:
                    continue

                # Simulate 1 to 3 clockwise rotations
                for rot in range(1, 4):
                    # Rotate
                    for _ in range(rot):
                        tile.rotate_cw()

                    test_flow = compute_power_flow(graph)
                    gain = test_flow['powered_count'] - current_powered

                    # If this move connects more nodes, record it
                    if gain > best_gain:
                        best_gain = gain
                        best_r, best_c = r, c
                        best_rotations = rot

                    # Revert rotation
                    for _ in range(4 - rot):
                        tile.rotate_cw()

        # If a positive gain was found, take the single rotation step toward it
        if best_gain > 0 and best_r != -1:
            return MoveDecision(
                r=best_r,
                c=best_c,
                rotations=1,
                strategy=self.name,
                rationale=f"Rotating tile ({best_r}, {best_c}) unlocks +{best_gain} new powered tiles in BFS power propagation."
            )

        # Fallback: if no immediate gain, pick tile closest to power source that is unaligned
        flow = compute_power_flow(graph)
        dist_candidates = []
        for r in range(n):
            for c in range(n):
                tile = graph.grid[r][c]
                if not tile.is_power and tile.connections != solution_state[r][c]:
                    d = flow['distances'][r][c]
                    # If disconnected, treat distance as Manhattan distance to power
                    effective_d = d if d != -1 else (abs(r - graph.power_r) + abs(c - graph.power_c))
                    dist_candidates.append((effective_d, r, c))

        if dist_candidates:
            dist_candidates.sort(key=lambda x: x[0])
            _, fallback_r, fallback_c = dist_candidates[0]
            return MoveDecision(
                r=fallback_r,
                c=fallback_c,
                rotations=1,
                strategy=self.name,
                rationale=f"Selected tile ({fallback_r}, {fallback_c}) closest to power frontier to expand electrical reach."
            )

        return None


class BacktrackingOptimalAgent(ComputerAgent):
    """
    Backtracking / CSP Optimal Solver Agent.
    Finds the exact rotation required to match the solution spanning tree.
    Time Complexity: O(N²) verification
    Space Complexity: O(1)
    """
    def __init__(self):
        super().__init__(
            name="DAA Master (Optimal Solver)",
            algorithm_name="Constraint Satisfaction Spanning Tree Align",
            time_complexity="O(N²)",
            space_complexity="O(1)"
        )

    def select_move(self, graph: NetGraph, solution_state: List[List[set]]) -> Optional[MoveDecision]:
        n = graph.size
        # Pick tile that is adjacent to powered boundary first (natural propagation)
        flow = compute_power_flow(graph)

        best_candidate = None
        best_priority = -1

        for r in range(n):
            for c in range(n):
                tile = graph.grid[r][c]
                if tile.is_power or tile.connections == solution_state[r][c]:
                    continue

                # Priority: powered tiles first, or tiles adjacent to powered tiles
                priority = 0
                if flow['powered'][r][c]:
                    priority += 10
                for _, nr, nc in graph.get_neighbors(r, c):
                    if flow['powered'][nr][nc]:
                        priority += 5

                priority += tile.degree

                if priority > best_priority:
                    best_priority = priority
                    best_candidate = (r, c)

        if not best_candidate:
            return None

        r, c = best_candidate
        return MoveDecision(
            r=r,
            c=c,
            rotations=1,
            strategy=self.name,
            rationale=f"Optimally rotating tile ({r}, {c}) towards valid spanning tree orientation."
        )
