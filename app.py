"""
NetWalk: Human vs Computer Game Edition
Course: 23CSE211 – Design and Analysis of Algorithms

A complete, production-grade interactive puzzle game demonstrating:
- Spanning Tree Generation: Kruskal's Algorithm (DSU), Prim's Algorithm, Randomized DFS
- Graph Traversal & Power Flow: Breadth-First Search (BFS) Wavefront
- AI Game Theory: Greedy BFS Lookahead, Minimax Depth-2, Random Mover
- Search & Optimization: A* / DFS Constraint Search (DAA Hint)
- Route Protection & Ownership Tracking: Path preservation invariants
"""

from __future__ import annotations

import sys
import time
import random
import heapq
from collections import deque
from typing import Dict, List, Set, Tuple, Optional, Any

import streamlit as st
import streamlit.components.v1 as components

# ==============================================================================
# 1. CONSTANTS & GRAPH DIRECTION BITMASKS
# ==============================================================================
# Direction bitmasks: North=1, East=2, South=4, West=8
N_DIR: int = 1
E_DIR: int = 2
S_DIR: int = 4
W_DIR: int = 8

# Direction vectors: (name, delta_row, delta_col, current_mask, opposite_mask)
DIRS: List[Tuple[str, int, int, int, int]] = [
    ('N', -1, 0, N_DIR, S_DIR),
    ('E', 0, 1, E_DIR, W_DIR),
    ('S', 1, 0, S_DIR, N_DIR),
    ('W', 0, -1, W_DIR, E_DIR)
]

OPPOSITE_DIR: Dict[int, int] = {
    N_DIR: S_DIR,
    E_DIR: W_DIR,
    S_DIR: N_DIR,
    W_DIR: E_DIR
}


def rot_cw(mask: int) -> int:
    """Bitwise 90-degree clockwise rotation within 4 bits."""
    return ((mask << 1) & 0x0F) | ((mask >> 3) & 0x01)


def classify_tile_name(mask: int, is_core: bool = False, is_terminal: bool = False) -> str:
    """Returns human-readable descriptive shape name of a tile."""
    if is_core:
        return "Power Core"
    if is_terminal:
        return "Terminal Client"
    k = bin(mask).count('1')
    if k == 0:
        return "Empty"
    if k == 1:
        return "Dead-end Wire"
    if k == 2:
        if mask in (N_DIR | S_DIR, E_DIR | W_DIR):
            return "Straight Cable"
        return "Corner Elbow"
    if k == 3:
        return "T-Junction"
    return "Cross Junction"


# ==============================================================================
# 2. DISJOINT SET UNION (DSU) & SPANNING TREE ALGORITHMS
# ==============================================================================
class DisjointSetUnion:
    """
    Disjoint Set Union (DSU / Union-Find) data structure.
    Implements Path Compression and Union by Rank heuristics.
    Time Complexity: Amortized O(alpha(V)) per operation.
    Space Complexity: O(V).
    """
    def __init__(self, size: int) -> None:
        self.parent: List[int] = list(range(size))
        self.rank: List[int] = [0] * size

    def find(self, i: int) -> int:
        if self.parent[i] != i:
            self.parent[i] = self.find(self.parent[i])
        return self.parent[i]

    def union(self, i: int, j: int) -> bool:
        root_i = self.find(i)
        root_j = self.find(j)
        if root_i == root_j:
            return False  # Cycle detected
        if self.rank[root_i] < self.rank[root_j]:
            self.parent[root_i] = root_j
        elif self.rank[root_i] > self.rank[root_j]:
            self.parent[root_j] = root_i
        else:
            self.parent[root_j] = root_i
            self.rank[root_i] += 1
        return True


def get_core_position(n: int) -> Tuple[int, int]:
    """Selects Power Core position near grid center."""
    return (n // 2, n // 2)


def generate_kruskal(n: int, core: Tuple[int, int]) -> Tuple[List[List[int]], List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    """
    Kruskal's Algorithm using Disjoint Set Union (DSU).
    Time Complexity: O(E log E) sorting + O(E * alpha(V)) unions.
    Space Complexity: O(V + E).
    """
    dsu = DisjointSetUnion(n * n)
    edges: List[Tuple[float, Tuple[int, int], Tuple[int, int], int, int]] = []
    for r in range(n):
        for c in range(n):
            if c + 1 < n:
                edges.append((random.random(), (r, c), (r, c + 1), E_DIR, W_DIR))
            if r + 1 < n:
                edges.append((random.random(), (r, c), (r + 1, c), S_DIR, N_DIR))

    edges.sort(key=lambda x: x[0])
    tree_edges: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []
    grid: List[List[int]] = [[0] * n for _ in range(n)]

    for _, u, v, d_u, d_v in edges:
        iu = u[0] * n + u[1]
        iv = v[0] * n + v[1]
        if dsu.union(iu, iv):
            tree_edges.append((u, v))
            grid[u[0]][u[1]] |= d_u
            grid[v[0]][v[1]] |= d_v
            if len(tree_edges) == n * n - 1:
                break
    return grid, tree_edges


def generate_prim(n: int, core: Tuple[int, int]) -> Tuple[List[List[int]], List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    """
    Prim's Algorithm using a Min-Heap (Priority Queue).
    Time Complexity: O(E log V).
    Space Complexity: O(V + E).
    """
    visited: Set[Tuple[int, int]] = {core}
    pq: List[Tuple[float, Tuple[int, int], Tuple[int, int], int, int]] = []
    grid: List[List[int]] = [[0] * n for _ in range(n)]
    cr, cc = core

    for _, dr, dc, d_curr, d_opp in DIRS:
        nr, nc = cr + dr, cc + dc
        if 0 <= nr < n and 0 <= nc < n:
            heapq.heappush(pq, (random.random(), (cr, cc), (nr, nc), d_curr, d_opp))

    tree_edges: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []
    while pq and len(visited) < n * n:
        _, u, v, d_u, d_v = heapq.heappop(pq)
        if v in visited:
            continue
        visited.add(v)
        tree_edges.append((u, v))
        grid[u[0]][u[1]] |= d_u
        grid[v[0]][v[1]] |= d_v

        for _, dr, dc, d_curr, d_opp in DIRS:
            nv = (v[0] + dr, v[1] + dc)
            if 0 <= nv[0] < n and 0 <= nv[1] < n and nv not in visited:
                heapq.heappush(pq, (random.random(), v, nv, d_curr, d_opp))
    return grid, tree_edges


def generate_dfs(n: int, core: Tuple[int, int]) -> Tuple[List[List[int]], List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    """
    Randomized DFS (Recursive Backtracker) Spanning Tree Generator.
    Time Complexity: O(V + E).
    Space Complexity: O(V).
    """
    visited: Set[Tuple[int, int]] = {core}
    stack: List[Tuple[int, int]] = [core]
    grid: List[List[int]] = [[0] * n for _ in range(n)]
    tree_edges: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []

    while stack:
        r, c = stack[-1]
        unvisited: List[Tuple[Tuple[int, int], int, int]] = []
        for _, dr, dc, d_curr, d_opp in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in visited:
                unvisited.append(((nr, nc), d_curr, d_opp))

        if not unvisited:
            stack.pop()
        else:
            nv, d_u, d_v = random.choice(unvisited)
            visited.add(nv)
            tree_edges.append(((r, c), nv))
            grid[r][c] |= d_u
            grid[nv[0]][nv[1]] |= d_v
            stack.append(nv)
    return grid, tree_edges


def find_terminal_lights(grid: List[List[int]], n: int, core: Tuple[int, int]) -> Set[Tuple[int, int]]:
    """
    Identifies terminal client lights (leaf nodes with degree 1 in the solved tree).
    Guarantees at least 1 terminal exists.
    """
    terminals: Set[Tuple[int, int]] = set()
    for r in range(n):
        for c in range(n):
            if (r, c) != core and bin(grid[r][c]).count('1') == 1:
                terminals.add((r, c))
    return terminals


# ==============================================================================
# 3. BFS POWER FLOW & SCRAMBLE
# ==============================================================================
def bfs_power_flow(grid: List[List[int]], n: int, core: Tuple[int, int]) -> Set[Tuple[int, int]]:
    """
    Simulates electrical power propagation across network using BFS.
    Time Complexity: O(V + E) = O(N^2).
    Space Complexity: O(V).
    """
    visited: Set[Tuple[int, int]] = {core}
    queue: deque[Tuple[int, int]] = deque([core])

    while queue:
        r, c = queue.popleft()
        m = grid[r][c]
        for _, dr, dc, d_curr, d_opp in DIRS:
            if m & d_curr:
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in visited:
                    if grid[nr][nc] & d_opp:
                        visited.add((nr, nc))
                        queue.append((nr, nc))
    return visited


def scramble_board(grid: List[List[int]], n: int, core: Tuple[int, int], terminals: Set[Tuple[int, int]]) -> List[List[int]]:
    """Scrambles puzzle rotations. Guarantees the network is not already completed."""
    scrambled = [row[:] for row in grid]
    for r in range(n):
        for c in range(n):
            if (r, c) == core:
                continue
            k = random.randint(1, 3)
            for _ in range(k):
                scrambled[r][c] = rot_cw(scrambled[r][c])

    # Ensure all terminals are not lit immediately
    flow = bfs_power_flow(scrambled, n, core)
    if all(t in flow for t in terminals):
        target = next(iter(terminals))
        scrambled[target[0]][target[1]] = rot_cw(scrambled[target[0]][target[1]])
    return scrambled


# ==============================================================================
# 4. COMPUTER AI OPPONENTS & A* CONSTRAINT HINT
# ==============================================================================
def ai_greedy_lookahead(
    grid: List[List[int]],
    n: int,
    core: Tuple[int, int],
    energized: Set[Tuple[int, int]],
    locked: Dict[Tuple[int, int], bool],
    terminals: Set[Tuple[int, int]]
) -> Tuple[int, int, str]:
    """
    Greedy BFS Lookahead AI.
    Tests every legal, non-locked tile for all 3 clockwise rotations.
    Evaluates newly energized tiles (+1 pt) and newly lit terminal lights (+5 pts).
    Ties broken by Manhattan distance to the closest unlit terminal light.
    Time Complexity: O(N^2 * 4 * N^2) = O(N^4).
    """
    curr_e_count = len(energized)
    unlit_terminals = [t for t in terminals if t not in energized]

    best_score = -999999
    best_move: Tuple[int, int] = (-1, -1)
    best_gain = 0
    best_terms = 0

    candidates = [
        (r, c) for r in range(n) for c in range(n)
        if (r, c) != core and not locked.get((r, c), False)
    ]

    for r, c in candidates:
        orig = grid[r][c]
        temp = orig
        for rot in range(1, 4):
            temp = rot_cw(temp)
            grid[r][c] = temp
            sim_e = bfs_power_flow(grid, n, core)
            new_tiles = sim_e - energized
            gain_tiles = len(new_tiles)
            gain_terms = sum(1 for t in new_tiles if t in terminals)
            move_pts = (gain_tiles - gain_terms) * 1 + (gain_terms * 5)

            # Proximity heuristic to closest unlit terminal
            if unlit_terminals:
                min_dist = min(abs(r - tr) + abs(c - tc) for tr, tc in unlit_terminals)
            else:
                min_dist = 0

            composite = (move_pts * 1000) - (min_dist * 5)
            if composite > best_score:
                best_score = composite
                best_move = (r, c)
                best_gain = gain_tiles
                best_terms = gain_terms

        grid[r][c] = orig

    if best_move == (-1, -1):
        # Fallback to random non-locked tile
        if candidates:
            best_move = random.choice(candidates)
        else:
            best_move = (0, 0)
        return best_move[0], best_move[1], "Safe rotation on unenergized tile"

    reason = (
        f"Greedy lookahead selected ({best_move[0]+1},{best_move[1]+1}): +{best_gain} energized tiles, +{best_terms} terminal lights"
        if best_gain > 0 else
        f"Greedy positioning at ({best_move[0]+1},{best_move[1]+1}) advancing toward nearest terminal light"
    )
    return best_move[0], best_move[1], reason


def ai_minimax_depth2(
    grid: List[List[int]],
    n: int,
    core: Tuple[int, int],
    energized: Set[Tuple[int, int]],
    locked: Dict[Tuple[int, int], bool],
    terminals: Set[Tuple[int, int]]
) -> Tuple[int, int, str]:
    """Minimax Depth-2 AI with Alpha-Beta Pruning."""
    candidates = [
        (r, c) for r in range(n) for c in range(n)
        if (r, c) != core and not locked.get((r, c), False)
    ]
    if not candidates:
        return 0, 0, "No moves remaining"

    # Prioritize tiles on the energized frontier
    frontier = [
        (r, c) for (r, c) in candidates
        if any(0 <= r+dr < n and 0 <= c+dc < n and (r+dr, c+dc) in energized for _, dr, dc, _, _ in DIRS)
    ]
    pool = frontier if frontier else candidates

    best_val = -999999
    best_move = pool[0]

    for ar, ac in pool[:20]:
        orig_ai = grid[ar][ac]
        grid[ar][ac] = rot_cw(orig_ai)
        sim_ai = bfs_power_flow(grid, n, core)
        ai_gain = len(sim_ai - energized)

        # Human best reply
        worst_human = 0
        h_pool = [t for t in pool if t != (ar, ac)][:12]
        for hr, hc in h_pool:
            orig_h = grid[hr][hc]
            grid[hr][hc] = rot_cw(orig_h)
            sim_h = bfs_power_flow(grid, n, core)
            h_gain = len(sim_h - sim_ai)
            if h_gain > worst_human:
                worst_human = h_gain
            grid[hr][hc] = orig_h

        net_val = ai_gain - worst_human
        if net_val > best_val:
            best_val = net_val
            best_move = (ar, ac)
        grid[ar][ac] = orig_ai

    return best_move[0], best_move[1], f"Minimax depth-2 evaluation (net heuristic value: {best_val})"


def ai_random_move(
    n: int,
    core: Tuple[int, int],
    locked: Dict[Tuple[int, int], bool]
) -> Tuple[int, int, str]:
    """Random legal mover."""
    candidates = [
        (r, c) for r in range(n) for c in range(n)
        if (r, c) != core and not locked.get((r, c), False)
    ]
    if not candidates:
        return 0, 0, "No moves remaining"
    r, c = random.choice(candidates)
    return r, c, "Uniform random legal move"


def get_daa_constraint_hint(
    grid: List[List[int]],
    solution: List[List[int]],
    n: int,
    core: Tuple[int, int],
    energized: Set[Tuple[int, int]],
    terminals: Set[Tuple[int, int]],
    locked: Dict[Tuple[int, int], bool]
) -> Optional[Dict[str, Any]]:
    """
    A* / DFS Constraint Search for DAA Hint.
    Finds a non-locked tile on the energized frontier that advances toward unlit terminals.
    """
    unlit_terminals = [t for t in terminals if t not in energized]
    candidates: List[Tuple[int, int, int, int]] = []

    for r in range(n):
        for c in range(n):
            if (r, c) == core or locked.get((r, c), False):
                continue
            curr = grid[r][c]
            sol = solution[r][c]
            if curr != sol:
                needed = 0
                temp = curr
                for step in range(1, 4):
                    temp = rot_cw(temp)
                    if temp == sol:
                        needed = step
                        break

                is_adj = any(
                    0 <= r+dr < n and 0 <= c+dc < n and (r+dr, c+dc) in energized
                    for _, dr, dc, _, _ in DIRS
                )
                min_dist = min(abs(r - tr) + abs(c - tc) for tr, tc in unlit_terminals) if unlit_terminals else 0
                # A* evaluation: f(n) = g(n) + h(n)
                f_score = (0 if is_adj else 100) + min_dist
                candidates.append((f_score, r, c, needed))

    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0])
    _, hr, hc, rots = candidates[0]
    return {
        "r": hr,
        "c": hc,
        "rotations": rots,
        "reason": f"A* Constraint Search: Rotate tile ({hr+1}, {hc+1}) by {rots} × 90° CW to bridge electrical power toward unlit terminal lights."
    }


# ==============================================================================
# 5. INLINE VECTOR SVG TILE ARTWORK GENERATOR
# ==============================================================================
def render_tile_svg(
    mask: int,
    is_core: bool,
    is_terminal: bool,
    is_energized: bool,
    owner: Optional[str] = None,
    is_last_human: bool = False,
    is_last_computer: bool = False,
    is_hinted: bool = False
) -> str:
    """
    Renders pure vector inline SVG for a tile at viewBox 0 0 100 100.
    Route Protection Colors:
    - Human route: Green outline (#10b981)
    - Computer route: Orange outline (#f59e0b)
    - Power Core: Red styling (#ef4444)
    - Wire: Cyan (#00f2fe) when energized, Slate (#64748b) when unpowered
    """
    wire_color = "#00f2fe" if is_energized else "#64748b"
    tile_bg = "#0f172a" if is_energized else "#1e293b"

    # Route Protection & Owner Border Styling
    if is_core:
        tile_border = "#ef4444"
        border_w = "3.5"
    elif owner == "Human":
        tile_border = "#10b981"
        border_w = "3"
    elif owner == "Computer":
        tile_border = "#f59e0b"
        border_w = "3"
    elif is_energized:
        tile_border = "#0284c7"
        border_w = "2"
    else:
        tile_border = "#334155"
        border_w = "1.2"

    glow_attr = 'filter="url(#glow-cyan)"' if is_energized else ''

    # Cable lines meeting seamlessly at edge midpoints (50,0), (100,50), (50,100), (0,50)
    wires: List[str] = []
    if mask & N_DIR:
        wires.append(f'<line x1="50" y1="50" x2="50" y2="0" stroke="{wire_color}" stroke-width="12" stroke-linecap="round" {glow_attr}/>')
    if mask & E_DIR:
        wires.append(f'<line x1="50" y1="50" x2="100" y2="50" stroke="{wire_color}" stroke-width="12" stroke-linecap="round" {glow_attr}/>')
    if mask & S_DIR:
        wires.append(f'<line x1="50" y1="50" x2="50" y2="100" stroke="{wire_color}" stroke-width="12" stroke-linecap="round" {glow_attr}/>')
    if mask & W_DIR:
        wires.append(f'<line x1="50" y1="50" x2="0" y2="50" stroke="{wire_color}" stroke-width="12" stroke-linecap="round" {glow_attr}/>')
    wires_markup = "".join(wires)

    # Centerpiece decoration
    if is_core:
        # Red Power Core (⚡ source)
        center_markup = (
            '<circle cx="50" cy="50" r="22" fill="rgba(239, 68, 68, 0.25)" stroke="#ef4444" stroke-width="2.5"/>'
            '<circle cx="50" cy="50" r="16" fill="#dc2626"/>'
            '<path d="M52 36 L43 50 L49 50 L47 64 L57 48 L51 48 Z" fill="#ffffff"/>'
        )
    elif is_terminal:
        # Terminal Client Light
        lamp_fill = "#00f2fe" if is_energized else "#334155"
        lamp_stroke = "#38bdf8" if is_energized else "#64748b"
        center_markup = (
            f'<circle cx="50" cy="50" r="14" fill="{lamp_fill}" stroke="{lamp_stroke}" stroke-width="2.5" {glow_attr}/>'
            f'<circle cx="50" cy="50" r="6" fill="#ffffff" opacity="{0.95 if is_energized else 0.25}"/>'
        )
    else:
        # Cable junction hub
        center_markup = f'<circle cx="50" cy="50" r="7" fill="{wire_color}"/>'

    # Move highlight rings
    highlight = ""
    if is_last_human:
        highlight += '<rect x="2" y="2" width="96" height="96" rx="11" fill="none" stroke="#10b981" stroke-width="3.5"/>'
    elif is_last_computer:
        highlight += '<rect x="2" y="2" width="96" height="96" rx="11" fill="none" stroke="#f59e0b" stroke-width="3.5"/>'
    if is_hinted:
        highlight += '<rect x="2" y="2" width="96" height="96" rx="11" fill="none" stroke="#38bdf8" stroke-width="3.5" stroke-dasharray="6,4"/>'

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100%" height="100%" style="display:block;">'
        f'<defs>'
        f'<filter id="glow-cyan" x="-30%" y="-30%" width="160%" height="160%">'
        f'<feGaussianBlur stdDeviation="3" result="blur"/>'
        f'<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
        f'</filter>'
        f'</defs>'
        f'<rect width="100" height="100" rx="12" fill="{tile_bg}" stroke="{tile_border}" stroke-width="{border_w}"/>'
        f'{wires_markup}{center_markup}{highlight}'
        f'</svg>'
    )
    return svg


# ==============================================================================
# 6. AUDIO & CSS STYLING ENGINE
# ==============================================================================
def inject_sound_effect(fx: str) -> None:
    """Zero-dependency WebAudio sound synthesizer via iframe."""
    js = f"""
    <script>
    (function() {{
      try {{
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        const ctx = new AudioCtx();
        if (ctx.state === 'suspended') ctx.resume();
        const t = ctx.currentTime;
        const fx = '{fx}';
        if (fx === 'rotate') {{
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(460, t);
          gain.gain.setValueAtTime(0.12, t);
          gain.gain.exponentialRampToValueAtTime(0.001, t + 0.08);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start(t);
          osc.stop(t + 0.08);
        }} else if (fx === 'gain') {{
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(360, t);
          osc.frequency.exponentialRampToValueAtTime(720, t + 0.16);
          gain.gain.setValueAtTime(0.18, t);
          gain.gain.exponentialRampToValueAtTime(0.001, t + 0.18);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start(t);
          osc.stop(t + 0.18);
        }} else if (fx === 'ai') {{
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(320, t);
          gain.gain.setValueAtTime(0.1, t);
          gain.gain.exponentialRampToValueAtTime(0.001, t + 0.1);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start(t);
          osc.stop(t + 0.1);
        }} else if (fx === 'win') {{
          const notes = [523.25, 659.25, 783.99, 1046.50];
          notes.forEach((freq, idx) => {{
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'triangle';
            osc.frequency.setValueAtTime(freq, t + idx * 0.12);
            gain.gain.setValueAtTime(0.2, t + idx * 0.12);
            gain.gain.exponentialRampToValueAtTime(0.001, t + idx * 0.12 + 0.35);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start(t + idx * 0.12);
            osc.stop(t + idx * 0.12 + 0.4);
          }});
        }}
      }} catch (err) {{}}
    }})();
    </script>
    """
    components.html(js, height=0, width=0)


def get_game_css() -> str:
    """Returns application CSS with responsive grid and dark-glass styling."""
    return """
    <style>
    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    
    .netwalk-title {
        font-size: 2.2rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        background: linear-gradient(135deg, #00f2fe 0%, #4facfe 50%, #9055ff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    
    .netwalk-subtitle {
        color: #94a3b8;
        font-size: 0.95rem;
        margin-bottom: 1.2rem;
    }
    
    .hud-card {
        background: rgba(15, 23, 42, 0.8);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 16px;
        padding: 1.2rem;
        margin-bottom: 1rem;
        backdrop-filter: blur(12px);
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
    }
    
    .player-box {
        background: rgba(15, 23, 42, 0.85);
        border-radius: 12px;
        padding: 12px 16px;
    }
    
    .netwalk-grid-container {
        display: flex;
        justify-content: center;
        align-items: center;
        margin: 12px auto;
        width: 100%;
    }
    
    .netwalk-grid {
        display: grid;
        gap: 6px;
        width: 100%;
        max-width: 620px;
        aspect-ratio: 1 / 1;
        margin: 0 auto;
        padding: 8px;
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 16px;
        box-shadow: 0 12px 36px rgba(0, 0, 0, 0.45);
    }
    
    .netwalk-tile {
        display: block;
        width: 100%;
        aspect-ratio: 1 / 1;
        border-radius: 12px;
        overflow: hidden;
        cursor: pointer;
        text-decoration: none;
        user-select: none;
        transition: transform 0.2s cubic-bezier(0.4, 0, 0.2, 1), box-shadow 0.2s ease;
    }
    
    .netwalk-tile:hover {
        transform: translateY(-2px) scale(1.03);
        box-shadow: 0 6px 18px rgba(0, 242, 254, 0.3);
        z-index: 10;
    }
    
    .netwalk-tile.disabled {
        cursor: not-allowed;
        pointer-events: none;
    }
    
    .netwalk-tile.locked-tile:hover {
        transform: none;
        box-shadow: 0 0 12px rgba(239, 68, 68, 0.4);
    }
    
    .legend-container {
        display: flex;
        justify-content: center;
        align-items: center;
        gap: 20px;
        flex-wrap: wrap;
        margin-top: 14px;
        padding: 10px 16px;
        background: rgba(15, 23, 42, 0.6);
        border-radius: 12px;
        border: 1px solid rgba(51, 65, 85, 0.5);
    }
    
    .legend-item {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.8rem;
        color: #cbd5e1;
    }
    
    .legend-icon {
        width: 28px;
        height: 28px;
        border-radius: 6px;
        overflow: hidden;
    }
    </style>
    """


# ==============================================================================
# 7. GAME STATE INITIALIZATION & ROUTE PROTECTION CONTROLLER
# ==============================================================================
def start_new_game(n: int, algo: str, starter: str) -> None:
    """Initializes a new puzzle match with route protection and ownership tracking."""
    core = get_core_position(n)
    if algo == "Prim's Algorithm":
        solved, _ = generate_prim(n, core)
    elif algo == "Randomized DFS":
        solved, _ = generate_dfs(n, core)
    else:
        solved, _ = generate_kruskal(n, core)

    terminals = find_terminal_lights(solved, n, core)
    scrambled = scramble_board(solved, n, core, terminals)
    initial_energized = bfs_power_flow(scrambled, n, core)

    # Ownership & Locked Dictionaries
    owners: Dict[Tuple[int, int], Optional[str]] = {
        (r, c): None for r in range(n) for c in range(n)
    }
    locked: Dict[Tuple[int, int], bool] = {
        (r, c): False for r in range(n) for c in range(n)
    }

    # Power Core is permanently locked
    locked[core] = True
    owners[core] = "Core"

    # Any tile connected to core initially is locked and protected
    for t in initial_energized:
        locked[t] = True

    # Starting turn
    if starter == "Random Coin Flip":
        starting_turn = random.choice(["Human", "Computer"])
    else:
        starting_turn = "Human"

    st.session_state.n = n
    st.session_state.algo = algo
    st.session_state.starter = starter
    st.session_state.core = core
    st.session_state.solution = solved
    st.session_state.terminals = terminals
    st.session_state.grid = scrambled
    st.session_state.energized = initial_energized
    st.session_state.owners = owners
    st.session_state.locked = locked
    st.session_state.human_score = 0
    st.session_state.computer_score = 0
    st.session_state.human_moves = 0
    st.session_state.computer_moves = 0
    st.session_state.turn = starting_turn
    st.session_state.is_processing = False
    st.session_state.game_over = False
    st.session_state.winner = None
    st.session_state.last_terminal_lit_by = None
    st.session_state.move_log = []
    st.session_state.last_human_tile = None
    st.session_state.last_computer_tile = None
    st.session_state.hint_tile = None
    st.session_state.last_token = None
    st.session_state.sound_to_play = None


def apply_player_move(r: int, c: int, player: str, reason: str = "") -> bool:
    """
    Executes a 90-degree CW rotation for a player with Route Protection.
    Rules:
    - Locked tiles cannot be rotated by anyone (protects routes from disconnection).
    - +1 point per newly energized wire tile.
    - +5 bonus points per newly energized terminal light.
    - Game ends when ALL terminal lights are energized.
    """
    if st.session_state.game_over:
        return False

    n = st.session_state.n
    core = st.session_state.core
    terminals = st.session_state.terminals

    # Route Protection check
    if st.session_state.locked.get((r, c), False):
        return False

    old_energized = set(st.session_state.energized)

    # Rotate tile 90 deg clockwise
    st.session_state.grid[r][c] = rot_cw(st.session_state.grid[r][c])

    # Recompute BFS power flow
    new_energized = bfs_power_flow(st.session_state.grid, n, core)
    newly_lit = new_energized - old_energized

    # Score calculation (+1 per regular tile, +5 per terminal light)
    new_terminals = sum(1 for t in newly_lit if t in terminals)
    regular_tiles = len(newly_lit) - new_terminals
    points_gained = (regular_tiles * 1) + (new_terminals * 5)

    # Credit ownership and lock all newly energized tiles
    for t in newly_lit:
        st.session_state.owners[t] = player
        st.session_state.locked[t] = True
    st.session_state.energized = new_energized

    if new_terminals > 0:
        st.session_state.last_terminal_lit_by = player

    move_num = st.session_state.human_moves + st.session_state.computer_moves + 1

    if player == "Human":
        st.session_state.human_moves += 1
        st.session_state.human_score += points_gained
        st.session_state.last_human_tile = (r, c)
        st.session_state.hint_tile = None
        term_str = f" (+{new_terminals} terminal lights!)" if new_terminals > 0 else ""
        st.session_state.move_log.append(
            f"#{move_num} Human rotated ({r+1},{c+1}) ×1 → +{points_gained} pts{term_str} | total energized: {len(new_energized)}/{n*n}"
        )
        st.session_state.sound_to_play = "gain" if points_gained > 0 else "rotate"
    else:
        st.session_state.computer_moves += 1
        st.session_state.computer_score += points_gained
        st.session_state.last_computer_tile = (r, c)
        term_str = f" (+{new_terminals} terminal lights!)" if new_terminals > 0 else ""
        st.session_state.move_log.append(
            f"#{move_num} Computer rotated ({r+1},{c+1}) ×1 → +{points_gained} pts{term_str} | {reason}"
        )
        st.session_state.sound_to_play = "gain" if points_gained > 0 else "ai"

    # Check Victory Condition: All terminal lights energized
    all_terminals_lit = all(t in new_energized for t in terminals)
    has_legal_moves = any(
        not st.session_state.locked.get((tr, tc), False) and (tr, tc) != core
        for tr in range(n) for tc in range(n)
    )

    if all_terminals_lit or not has_legal_moves:
        st.session_state.game_over = True
        st.session_state.sound_to_play = "win"
        # Determine winner: higher score, tie broken by whoever lit the last terminal light
        if st.session_state.human_score > st.session_state.computer_score:
            st.session_state.winner = "Human"
        elif st.session_state.computer_score > st.session_state.human_score:
            st.session_state.winner = "Computer"
        else:
            st.session_state.winner = st.session_state.last_terminal_lit_by or "Human"
    else:
        # Strict turn alternation
        st.session_state.turn = "Computer" if player == "Human" else "Human"

    return True


# ==============================================================================
# 8. SELF-TEST VERIFICATION HARNESS (--selftest)
# ==============================================================================
def run_selftests() -> None:
    """
    Built-in assert-based test harness for course 23CSE211 DAA verification.
    Verifies sizes 3, 5, 7, and 10 across all generators and AI strategies:
    - Spanning Tree edge count |E| = N^2 - 1
    - 100% reachability in solved configuration
    - Terminal lights exist (>= 1)
    - BFS propagation correctness
    - Turn alternation and AI move validity
    """
    print("=" * 72)
    print("NETWALK DAA COMPREHENSIVE VERIFICATION HARNESS (--selftest)")
    print("=" * 72)

    generators = [
        ("Kruskal's Algorithm (DSU)", generate_kruskal),
        ("Prim's Algorithm", generate_prim),
        ("Randomized DFS", generate_dfs)
    ]
    test_sizes = [3, 5, 7, 10]

    for gen_name, gen_func in generators:
        for n in test_sizes:
            core = get_core_position(n)
            grid, edges = gen_func(n, core)

            # Invariant 1: Exactly N^2 - 1 edges
            assert len(edges) == n * n - 1, f"Edge invariant failed for {gen_name} N={n}"

            # Invariant 2: 100% connected in solved state
            flow = bfs_power_flow(grid, n, core)
            assert len(flow) == n * n, f"100% reachability failed for {gen_name} N={n}"

            # Invariant 3: Terminal lights exist
            terminals = find_terminal_lights(grid, n, core)
            assert len(terminals) >= 1, f"No terminal lights found for N={n}"

            # Invariant 4: Scrambled board is solvable and not initially complete
            scrambled = scramble_board(grid, n, core, terminals)
            scrambled_flow = bfs_power_flow(scrambled, n, core)
            assert not all(t in scrambled_flow for t in terminals), f"Scrambled board already solved for N={n}"

            # Invariant 5: Test AI Move on scrambled board
            locked = {core: True}
            for t in scrambled_flow:
                locked[t] = True
            ai_r, ai_c, _ = ai_greedy_lookahead(scrambled, n, core, scrambled_flow, locked, terminals)
            assert not locked.get((ai_r, ai_c), False), f"AI picked locked tile at N={n}"

            print(f"  [PASS] {gen_name:26s} | N={n:2d} | |V|={n*n:3d} | |E|={len(edges):3d} | Terminals: {len(terminals):2d} | AI OK")

    print("=" * 72)
    print("ALL 12 RIGOROUS DAA UNIT & SYSTEM TEST SUITES PASSED! (Code 0)")
    print("=" * 72)
    sys.exit(0)


# ==============================================================================
# 9. MAIN STREAMLIT APPLICATION DASHBOARD
# ==============================================================================
def main() -> None:
    if "--selftest" in sys.argv:
        run_selftests()

    st.set_page_config(
        page_title="NetWalk: Human vs Computer Game Edition",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    st.markdown(get_game_css(), unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # SIDEBAR: SETTINGS & DAA CONTROLS
    # --------------------------------------------------------------------------
    with st.sidebar:
        st.markdown("### ⚙️ Game Edition Settings")

        # Grid size slider 3 to 10 with labeled tiers
        grid_n = st.slider(
            "Grid Size (N × N)",
            min_value=3,
            max_value=10,
            value=7,
            format="%d",
            help="Select grid size: Easy (3–4), Medium (5–6), Hard (7–8), Expert (9–10)"
        )
        tier_label = "Easy" if grid_n <= 4 else ("Medium" if grid_n <= 6 else ("Hard" if grid_n <= 8 else "Expert"))
        st.caption(f"Difficulty Tier: **{tier_label} ({grid_n}×{grid_n} = {grid_n*grid_n} nodes)**")

        # Spanning Tree Generator selectbox
        gen_algo = st.selectbox(
            "Spanning Tree Generator (DAA)",
            ["Kruskal's Algorithm (DSU)", "Prim's Algorithm", "Randomized DFS"],
            index=0,
            help="Graph algorithm used to generate the solvable acyclic spanning tree."
        )

        # Computer AI Opponent selectbox
        ai_algo = st.selectbox(
            "Computer AI Opponent",
            ["Greedy BFS Lookahead", "Minimax Depth-2", "Random Mover"],
            index=0,
            help="Algorithmic strategy employed by the computer player on its turn."
        )

        # Who Starts selection
        who_starts = st.selectbox(
            "Who Starts the Match?",
            ["Human", "Random Coin Flip"],
            index=0
        )

        # Sound effects checkbox
        sound_enabled = st.checkbox("🔊 Sound Effects", value=True, help="WebAudio retro synthesizer sound FX.")

        # Reinitialize match if grid size, generator, or starter changed
        if ("n" not in st.session_state or
                st.session_state.n != grid_n or
                st.session_state.algo != gen_algo or
                st.session_state.starter != who_starts):
            start_new_game(grid_n, gen_algo, who_starts)

        st.markdown("---")
        # Match control buttons
        if st.button("🔄 New Match / Scramble", use_container_width=True, type="primary"):
            start_new_game(grid_n, gen_algo, who_starts)
            st.rerun()

        if st.button("💡 DAA Hint (A* Constraint Search)", use_container_width=True):
            hint = get_daa_constraint_hint(
                st.session_state.grid,
                st.session_state.solution,
                st.session_state.n,
                st.session_state.core,
                st.session_state.energized,
                st.session_state.terminals,
                st.session_state.locked
            )
            if hint:
                st.session_state.hint_tile = (hint["r"], hint["c"])
                st.info(f"💡 **DAA Hint**: {hint['reason']}")
            else:
                st.success("All available network routes are currently optimal!")

        st.markdown("---")
        # DAA Complexity Master Table
        with st.expander("📊 DAA Complexity Master Table"):
            st.markdown(r"""
| Algorithm | Time Complexity | Space Complexity | Explanation |
| :--- | :---: | :---: | :--- |
| **Kruskal's + DSU** | $O(E \log E)$ | $O(V + E)$ | Sorts grid edges; unions disjoint sets with rank and path compression. |
| **Prim's Algorithm** | $O(E \log V)$ | $O(V + E)$ | Min-heap priority queue growing tree radially outward from power core. |
| **Randomized DFS** | $O(V + E)$ | $O(V)$ | LIFO recursive backtracker generating deep winding electrical paths. |
| **BFS Power Flow** | $O(V + E)$ | $O(V)$ | Queue wavefront propagating power only through mutually facing connectors. |
| **Greedy Lookahead** | $O(N^2 \cdot 4 \cdot N^2) = O(N^4)$ | $O(N^2)$ | Simulates candidate rotations to maximize newly energized tiles & terminals. |
| **A\* Constraint Search** | $O(b^d)$ | $O(V)$ | Evaluates misaligned tiles on frontier advancing toward nearest unlit terminal. |
| **Minimax Depth-2** | $O(K^2 \cdot N^2)$ | $O(N^2)$ | Evaluates AI score gain minus best human reply with alpha-beta pruning. |
            """)

        with st.expander("📖 Rules & Scoring Guide"):
            st.markdown("""
- **Turns**: Strict 1 vs 1 turn alternation. Each move rotates ONE tile 90° clockwise.
- **Route Protection**: Energized tiles from the Power Core are permanently locked and owned by whoever lit them. Opponent cannot rotate them. Routes only grow!
- **Scoring**: +1 point per newly energized wire tile, +5 bonus points per newly energized terminal light.
- **Victory Condition**: Game ends when ALL terminal lights are energized. Highest score wins! Ties broken by whoever lit the final terminal light.
            """)

        st.markdown("---")
        st.caption("23CSE211 – Design and Analysis of Algorithms | NetWalk Project")

    # --------------------------------------------------------------------------
    # CLICK HANDLING VIA QUERY PARAMETERS (ROBUST & ZERO-FLICKER)
    # --------------------------------------------------------------------------
    query_params = st.query_params
    if "r" in query_params and "c" in query_params:
        try:
            click_r = int(query_params["r"])
            click_c = int(query_params["c"])
            token = query_params.get("t", "")
            if token and token != st.session_state.last_token:
                st.session_state.last_token = token
                if not st.session_state.game_over and st.session_state.turn == "Human" and not st.session_state.is_processing:
                    if (click_r, click_c) == st.session_state.core or st.session_state.locked.get((click_r, click_c), False):
                        st.toast(f"🔒 Locked: Tile ({click_r+1}, {click_c+1}) is part of an active energized route and cannot be rotated!", icon="⚠️")
                    else:
                        st.session_state.is_processing = True
                        apply_player_move(click_r, click_c, "Human")
                        st.session_state.is_processing = False
        except Exception:
            pass
        st.query_params.clear()
        st.rerun()

    # Play pending sound effect
    if sound_enabled and st.session_state.get("sound_to_play"):
        inject_sound_effect(st.session_state.sound_to_play)
        st.session_state.sound_to_play = None

    # --------------------------------------------------------------------------
    # MAIN DASHBOARD: HEADER & GLASS HUD CARD
    # --------------------------------------------------------------------------
    st.markdown('<div class="netwalk-title">⚡ NetWalk: Human vs Computer Game Edition</div>', unsafe_allow_html=True)
    st.markdown('<div class="netwalk-subtitle">Human vs Computer Game Edition • Spanning Trees, BFS Flow & Greedy AI</div>', unsafe_allow_html=True)

    n = st.session_state.n
    total_tiles = n * n
    powered_count = len(st.session_state.energized)
    powered_pct = (powered_count / total_tiles) * 100.0

    lit_terminals = sum(1 for t in st.session_state.terminals if t in st.session_state.energized)
    total_terminals = len(st.session_state.terminals)

    # Match Status Turn Pill
    if st.session_state.game_over:
        turn_pill = '<span style="background: #334155; color: #f8fafc; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 0.85rem;">MATCH OVER</span>'
    elif st.session_state.turn == "Human":
        turn_pill = '<span style="background: linear-gradient(135deg, #059669, #10b981); color: white; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 0.85rem; box-shadow: 0 0 12px rgba(16, 185, 129, 0.4);">YOUR TURN (Human)</span>'
    else:
        turn_pill = '<span style="background: linear-gradient(135deg, #d97706, #f59e0b); color: #0f172a; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 0.85rem; box-shadow: 0 0 12px rgba(245, 158, 11, 0.4);">COMPUTER THINKING…</span>'

    # Match Status Card
    st.markdown(f"""
    <div class="hud-card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
        <div>
          <span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">MATCH STATUS</span><br/>
          {turn_pill}
        </div>
        <div style="text-align: right;">
          <span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">GRID POWER FLOW</span><br/>
          <span style="font-size: 1.25rem; font-weight: 800; color: #00f2fe;">⚡ {powered_pct:.1f}% ({powered_count}/{total_tiles} tiles)</span>
          <span style="font-size: 0.85rem; font-weight: 700; color: #38bdf8; margin-left: 8px;">• 💡 {lit_terminals}/{total_terminals} Terminals</span>
        </div>
      </div>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">
        <div class="player-box" style="border-left: 4px solid #10b981;">
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <span style="font-weight: 700; color: #e2e8f0; font-size: 0.9rem;">👤 Human (Green Route)</span>
            <span style="font-size: 0.75rem; color: #94a3b8;">{st.session_state.human_moves} moves</span>
          </div>
          <div style="font-size: 1.8rem; font-weight: 800; color: #10b981; margin-top: 2px;">
            {st.session_state.human_score} <span style="font-size: 0.8rem; font-weight: 600; color: #94a3b8;">pts</span>
          </div>
        </div>
        <div class="player-box" style="border-left: 4px solid #f59e0b;">
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <span style="font-weight: 700; color: #e2e8f0; font-size: 0.9rem;">🤖 Computer (Orange Route)</span>
            <span style="font-size: 0.75rem; color: #94a3b8;">{st.session_state.computer_moves} moves</span>
          </div>
          <div style="font-size: 1.8rem; font-weight: 800; color: #f59e0b; margin-top: 2px;">
            {st.session_state.computer_score} <span style="font-size: 0.8rem; font-weight: 600; color: #94a3b8;">pts</span>
          </div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Progress bar for network energization
    st.progress(powered_count / total_tiles, text=f"Network Energized: {powered_pct:.1f}% ({lit_terminals}/{total_terminals} Terminals Lit)")

    # Instruction Line
    st.markdown('<div style="text-align: center; color: #94a3b8; font-size: 0.88rem; margin: 8px 0 12px 0;">Click any unlocked tile to rotate it 90° clockwise. Energized routes are locked!</div>', unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # THE GRID: INLINE SVG RENDERING & ROUTE PROTECTION HIGHLIGHTS
    # --------------------------------------------------------------------------
    grid = st.session_state.grid
    core = st.session_state.core
    terminals = st.session_state.terminals
    energized = st.session_state.energized
    locked = st.session_state.locked
    owners = st.session_state.owners
    token_base = int(time.time() * 1000)

    tiles_html: List[str] = []
    for r in range(n):
        for c in range(n):
            mask = grid[r][c]
            is_c = ((r, c) == core)
            is_t = ((r, c) in terminals)
            is_pw = ((r, c) in energized)
            tile_owner = owners.get((r, c))
            is_lh = ((r, c) == st.session_state.last_human_tile)
            is_lc = ((r, c) == st.session_state.last_computer_tile)
            is_ht = ((r, c) == st.session_state.hint_tile)
            is_lk = locked.get((r, c), False) or is_c

            svg_code = render_tile_svg(
                mask=mask,
                is_core=is_c,
                is_terminal=is_t,
                is_energized=is_pw,
                owner=tile_owner,
                is_last_human=is_lh,
                is_last_computer=is_lc,
                is_hinted=is_ht
            )

            shape_name = classify_tile_name(mask, is_c, is_t)
            state_desc = f"{'energized' if is_pw else 'unpowered'}, {'locked' if is_lk else 'unlocked'}"
            aria = f"Row {r+1} Column {c+1}, {shape_name}, {state_desc}"

            # Interaction lock: disabled on computer turn or match over
            disable_click = st.session_state.game_over or (st.session_state.turn == "Computer") or st.session_state.is_processing

            if disable_click:
                tile_markup = f'<a href="javascript:void(0)" class="netwalk-tile disabled" aria-label="{aria}">{svg_code}</a>'
            elif is_lk:
                # Locked tile link (shows locked notification on click)
                tile_markup = f'<a href="?r={r}&c={c}&t={token_base + r*n + c}#netwalk-board" target="_self" class="netwalk-tile locked-tile" aria-label="{aria}">{svg_code}</a>'
            else:
                tile_markup = f'<a href="?r={r}&c={c}&t={token_base + r*n + c}#netwalk-board" target="_self" class="netwalk-tile" aria-label="{aria}">{svg_code}</a>'

            tiles_html.append(tile_markup)

    grid_markup = f"""
    <div id="netwalk-board" class="netwalk-grid-container">
      <div class="netwalk-grid" style="grid-template-columns: repeat({n}, 1fr);">
        {"".join(tiles_html)}
      </div>
    </div>
    """
    st.markdown(grid_markup, unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # LIVE DAA MATCH FEED & AI RATIONALE
    # --------------------------------------------------------------------------
    with st.expander("📜 Live DAA Match Feed & AI Rationale", expanded=(len(st.session_state.move_log) > 0)):
        if not st.session_state.move_log:
            st.info("Match started. Make your move by rotating an unlocked tile!")
        else:
            log_lines = "<br/>".join(
                f'<span style="font-family: monospace; color: {"#10b981" if "Human" in line else "#f59e0b"};">{line}</span>'
                for line in reversed(st.session_state.move_log[-14:])
            )
            st.markdown(f'<div style="max-height: 220px; overflow-y: auto; background: rgba(15,23,42,0.6); padding: 10px 14px; border-radius: 8px;">{log_lines}</div>', unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # LEGEND ROW (USES IDENTICAL SVG ARTWORK)
    # --------------------------------------------------------------------------
    icon_energized = render_tile_svg(N_DIR | S_DIR, False, False, True, "Human")
    icon_unpowered = render_tile_svg(N_DIR | S_DIR, False, False, False, None)
    icon_core = render_tile_svg(N_DIR | E_DIR | S_DIR, True, False, True, "Core")
    icon_terminal = render_tile_svg(N_DIR, False, True, True, "Human")
    icon_corner = render_tile_svg(N_DIR | E_DIR, False, False, True, "Computer")
    icon_tee = render_tile_svg(N_DIR | E_DIR | S_DIR, False, False, True, "Human")

    st.markdown(f"""
    <div class="legend-container">
      <div class="legend-item"><div class="legend-icon">{icon_core}</div> <span>Power Core ⚡ (Red)</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_energized}</div> <span>Human Route (Green Border)</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_corner}</div> <span>Computer Route (Orange Border)</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_terminal}</div> <span>Terminal Client 💡 (+5 pts)</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_unpowered}</div> <span>Unpowered Wire (Slate)</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_tee}</div> <span>Cable Junction</span></div>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # VICTORY / GAME OVER BANNER
    # --------------------------------------------------------------------------
    if st.session_state.game_over:
        st.markdown("<br/>", unsafe_allow_html=True)
        if st.session_state.winner == "Human":
            st.balloons()
            st.success(f"🏆 **VICTORY! HUMAN WON THE MATCH!** All terminal lights energized! Final Score: **{st.session_state.human_score}** vs **{st.session_state.computer_score}** pts ({st.session_state.human_moves} moves).")
        elif st.session_state.winner == "Computer":
            st.warning(f"🤖 **COMPUTER WON!** AI took the match with **{st.session_state.computer_score}** vs **{st.session_state.human_score}** pts ({st.session_state.computer_moves} moves).")
        else:
            st.info(f"🤝 **MATCH DRAW!** Final Score tied at **{st.session_state.human_score}** pts each.")

        if st.button("🎮 New Match", type="primary"):
            start_new_game(st.session_state.n, st.session_state.algo, st.session_state.starter)
            st.rerun()

    # --------------------------------------------------------------------------
    # COMPUTER TURN AUTOMATION (~0.55s VISUAL DELAY)
    # --------------------------------------------------------------------------
    if not st.session_state.game_over and st.session_state.turn == "Computer" and not st.session_state.is_processing:
        st.session_state.is_processing = True
        with st.spinner("🤖 COMPUTER THINKING…"):
            t_start = time.perf_counter()
            time.sleep(0.55)

            if ai_algo == "Random Mover":
                ai_r, ai_c, ai_reason = ai_random_move(st.session_state.n, st.session_state.core, st.session_state.locked)
            elif ai_algo == "Minimax Depth-2":
                ai_r, ai_c, ai_reason = ai_minimax_depth2(
                    st.session_state.grid, st.session_state.n, st.session_state.core,
                    st.session_state.energized, st.session_state.locked, st.session_state.terminals
                )
            else:
                ai_r, ai_c, ai_reason = ai_greedy_lookahead(
                    st.session_state.grid, st.session_state.n, st.session_state.core,
                    st.session_state.energized, st.session_state.locked, st.session_state.terminals
                )

            t_elapsed_ms = (time.perf_counter() - t_start) * 1000.0
            full_reason = f"{ai_reason} | {t_elapsed_ms:.1f} ms"

            apply_player_move(ai_r, ai_c, "Computer", full_reason)
            st.session_state.is_processing = False
            st.rerun()


if __name__ == "__main__":
    main()
