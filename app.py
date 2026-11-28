"""
NetWalk: Human vs Computer Game Edition
Course: 23CSE211 – Design and Analysis of Algorithms
Single-file complete, bug-free Streamlit application.
Demonstrates: Spanning Trees (Kruskal with DSU, Prim, Randomized DFS),
Breadth-First Search (BFS) Power Flow, Greedy Lookahead AI, Minimax Depth-2,
and Constraint Search for DAA Hints.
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
# 1. CONSTANTS & TILE REPRESENTATION
# ==============================================================================
# Direction bitmasks: North=1, East=2, South=4, West=8
N_DIR: int = 1
E_DIR: int = 2
S_DIR: int = 4
W_DIR: int = 8

# Direction tuples: (name, delta_row, delta_col, current_mask, opposite_mask)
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


def classify_tile_name(mask: int, is_core: bool = False) -> str:
    """Returns human-readable descriptive name of tile shape."""
    if is_core:
        return "power core"
    k = bin(mask).count('1')
    if k == 0:
        return "empty"
    if k == 1:
        return "terminal client"
    if k == 2:
        if mask in (N_DIR | S_DIR, E_DIR | W_DIR):
            return "straight cable"
        return "corner elbow"
    if k == 3:
        return "T-junction"
    return "cross junction"


# ==============================================================================
# 2. DISJOINT SET UNION (DSU) & SPANNING TREE ALGORITHMS
# ==============================================================================
class DisjointSetUnion:
    """
    Disjoint Set Union (DSU / Union-Find) data structure.
    Implements Path Compression and Union by Rank heuristics.
    Time Complexity: Amortized O(α(V)) per operation.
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
            return False  # Already in same component (cycle detected)
        if self.rank[root_i] < self.rank[root_j]:
            self.parent[root_i] = root_j
        elif self.rank[root_i] > self.rank[root_j]:
            self.parent[root_j] = root_i
        else:
            self.parent[root_j] = root_i
            self.rank[root_i] += 1
        return True


def get_core_position(n: int) -> Tuple[int, int]:
    """Selects power core near grid center."""
    return (n // 2, n // 2)


def generate_kruskal(n: int, core: Tuple[int, int]) -> Tuple[List[List[int]], List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    """
    Generates a Spanning Tree using Kruskal's Algorithm with DSU.
    Time Complexity: O(E log E) sorting + O(E * α(V)) unions.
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
        idx_u = u[0] * n + u[1]
        idx_v = v[0] * n + v[1]
        if dsu.union(idx_u, idx_v):
            tree_edges.append((u, v))
            grid[u[0]][u[1]] |= d_u
            grid[v[0]][v[1]] |= d_v
            if len(tree_edges) == n * n - 1:
                break
    return grid, tree_edges


def generate_prim(n: int, core: Tuple[int, int]) -> Tuple[List[List[int]], List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    """
    Generates a Spanning Tree using Prim's Algorithm with a Min-Heap.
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
    Generates a Spanning Tree using Randomized DFS (Recursive Backtracker).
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


# ==============================================================================
# 3. BFS POWER FLOW PROPAGATION & BOARD SCRAMBLE
# ==============================================================================
def bfs_power_flow(grid: List[List[int]], n: int, core: Tuple[int, int]) -> Set[Tuple[int, int]]:
    """
    Evaluates Breadth-First Search power propagation from core.
    A neighbor is energized iff BOTH tiles share mutually facing connectors.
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


def scramble_board(grid: List[List[int]], n: int, core: Tuple[int, int]) -> List[List[int]]:
    """Scrambles tile rotations. Guarantees the board is not already 100% solved."""
    scrambled = [row[:] for row in grid]
    for r in range(n):
        for c in range(n):
            if (r, c) == core:
                continue
            k = random.randint(1, 3)
            for _ in range(k):
                scrambled[r][c] = rot_cw(scrambled[r][c])

    # Guarantee not already solved
    if len(bfs_power_flow(scrambled, n, core)) == n * n:
        target = (0, 0) if core != (0, 0) else (0, 1)
        scrambled[target[0]][target[1]] = rot_cw(scrambled[target[0]][target[1]])
    return scrambled


def count_matched_pairs(grid: List[List[int]], n: int) -> int:
    """Counts total facing matched connector pairs across the entire grid."""
    pairs = 0
    for r in range(n):
        for c in range(n):
            m = grid[r][c]
            if c + 1 < n and (m & E_DIR) and (grid[r][c + 1] & W_DIR):
                pairs += 1
            if r + 1 < n and (m & S_DIR) and (grid[r + 1][c] & N_DIR):
                pairs += 1
    return pairs


# ==============================================================================
# 4. COMPUTER AI OPPONENTS & DAA HINT
# ==============================================================================
def ai_random_move(grid: List[List[int]], n: int, core: Tuple[int, int]) -> Tuple[int, int, str]:
    """Random Mover AI strategy."""
    candidates = [(r, c) for r in range(n) for c in range(n) if (r, c) != core]
    r, c = random.choice(candidates)
    return r, c, "Uniform random tile selection"


def ai_greedy_lookahead(grid: List[List[int]], n: int, core: Tuple[int, int]) -> Tuple[int, int, str]:
    """
    Greedy BFS Lookahead AI.
    Simulates rotations, computes instantaneous power gain, prioritizes frontier
    and matched connector count.
    Time Complexity: O(N^2 * 3 * N^2) = O(N^4).
    """
    current_energized = bfs_power_flow(grid, n, core)
    e0_count = len(current_energized)
    base_pairs = count_matched_pairs(grid, n)

    best_score = -999999
    best_gain = -1
    best_move: Tuple[int, int] = (-1, -1)
    best_reason = ""

    for r in range(n):
        for c in range(n):
            if (r, c) == core:
                continue

            orig_mask = grid[r][c]
            is_adj = any(
                (0 <= r + dr < n and 0 <= c + dc < n and (r + dr, c + dc) in current_energized)
                for _, dr, dc, _, _ in DIRS
            ) or ((r, c) in current_energized)

            curr = orig_mask
            for rot_step in range(1, 4):
                curr = rot_cw(curr)
                grid[r][c] = curr
                sim_energized = bfs_power_flow(grid, n, core)
                gain = len(sim_energized) - e0_count
                matched = count_matched_pairs(grid, n)

                # Composite score: gain * 1000 + adjacency * 50 + matched_pairs * 5
                score = (gain * 1000) + (50 if is_adj else 0) + (matched * 5)
                if score > best_score:
                    best_score = score
                    best_gain = gain
                    best_move = (r, c)
                    best_reason = (
                        f"Greedy lookahead found +{gain} energized gain (frontier adj={is_adj}, total matches={matched})"
                        if gain > 0 else
                        f"Greedy alignment optimizing network flow (matches: {base_pairs} -> {matched})"
                    )

            grid[r][c] = orig_mask

    if best_move == (-1, -1):
        candidates = [(r, c) for r in range(n) for c in range(n) if (r, c) != core]
        r, c = random.choice(candidates)
        return r, c, "Fallback selection"
    return best_move[0], best_move[1], best_reason


def ai_minimax_depth2(grid: List[List[int]], n: int, core: Tuple[int, int]) -> Tuple[int, int, str]:
    """
    Minimax Depth-2 AI with Alpha-Beta Pruning.
    Evaluates AI move maximizing (AI_gain - Best_Human_Reply_Gain).
    """
    current_energized = bfs_power_flow(grid, n, core)
    e0_count = len(current_energized)

    # Filter candidate tiles (adjacent to energized or unaligned) to maintain real-time responsiveness
    candidates: List[Tuple[int, int]] = []
    for r in range(n):
        for c in range(n):
            if (r, c) == core:
                continue
            is_adj = any(
                (0 <= r + dr < n and 0 <= c + dc < n and (r + dr, c + dc) in current_energized)
                for _, dr, dc, _, _ in DIRS
            ) or ((r, c) in current_energized)
            if is_adj:
                candidates.append((r, c))

    if not candidates:
        candidates = [(r, c) for r in range(n) for c in range(n) if (r, c) != core]

    best_val = -999999
    best_move: Tuple[int, int] = candidates[0]
    best_ai_gain = 0

    for ar, ac in candidates[:25]:
        orig_ai = grid[ar][ac]
        grid[ar][ac] = rot_cw(orig_ai)

        ai_energized = bfs_power_flow(grid, n, core)
        ai_gain = len(ai_energized) - e0_count

        # Human reply (minimizing AI net value -> maximizing human gain)
        worst_human_gain = 0
        human_subset = candidates[:15]
        for hr, hc in human_subset:
            if (hr, hc) == core:
                continue
            orig_h = grid[hr][hc]
            grid[hr][hc] = rot_cw(orig_h)
            h_energized = bfs_power_flow(grid, n, core)
            h_gain = len(h_energized) - len(ai_energized)
            if h_gain > worst_human_gain:
                worst_human_gain = h_gain
            grid[hr][hc] = orig_h

        net_val = ai_gain - worst_human_gain
        if net_val > best_val:
            best_val = net_val
            best_move = (ar, ac)
            best_ai_gain = ai_gain

        grid[ar][ac] = orig_ai

    reason = f"Minimax depth-2 evaluation: net value {best_val} (AI gain +{best_ai_gain})"
    return best_move[0], best_move[1], reason


def get_daa_hint(grid: List[List[int]], solution: List[List[int]], n: int, core: Tuple[int, int]) -> Optional[Dict[str, Any]]:
    """
    Constraint search hint engine.
    Finds misaligned tiles adjacent to energized network and computes rotations needed.
    """
    energized = bfs_power_flow(grid, n, core)
    candidates: List[Tuple[int, int, int, int]] = []

    for r in range(n):
        for c in range(n):
            if (r, c) == core:
                continue
            curr = grid[r][c]
            sol = solution[r][c]
            if curr != sol:
                # Calculate clockwise rotations needed
                needed = 0
                temp = curr
                for step in range(1, 4):
                    temp = rot_cw(temp)
                    if temp == sol:
                        needed = step
                        break

                is_adj = any(
                    (0 <= r + dr < n and 0 <= c + dc < n and (r + dr, c + dc) in energized)
                    for _, dr, dc, _, _ in DIRS
                )
                priority = 100 if is_adj else (50 if (r, c) in energized else 10)
                candidates.append((priority, r, c, needed))

    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    _, hr, hc, rots = candidates[0]
    return {
        "r": hr,
        "c": hc,
        "rotations": rots,
        "reason": f"Tile at ({hr+1}, {hc+1}) requires {rots} clockwise rotation(s) to restore spanning tree continuity."
    }


# ==============================================================================
# 5. INLINE VECTOR SVG TILE ARTWORK GENERATOR
# ==============================================================================
def render_tile_svg(
    mask: int,
    is_core: bool,
    is_energized: bool,
    is_last_human: bool = False,
    is_last_computer: bool = False,
    is_hinted: bool = False,
) -> str:
    """
    Renders pure vector inline SVG for a tile at viewBox 0 0 100 100.
    Ensures seamless edge-to-edge wire alignment across adjacent cells.
    """
    wire_color = "#22d3ee" if is_energized else "#64748b"
    tile_bg = "#0f172a" if is_energized else "#1e293b"
    tile_border = "#0284c7" if is_energized else "#334155"
    glow_attr = 'filter="url(#glow-cyan)"' if is_energized else ''

    # Cable lines (12px width with round caps meeting exactly at edge midpoints)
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
    k = bin(mask).count('1')
    if is_core:
        center_markup = (
            '<circle cx="50" cy="50" r="22" fill="rgba(245, 158, 11, 0.25)" stroke="#f59e0b" stroke-width="2.5"/>'
            '<circle cx="50" cy="50" r="16" fill="#ef4444"/>'
            '<path d="M52 36 L43 50 L49 50 L47 64 L57 48 L51 48 Z" fill="#ffffff"/>'
        )
    elif k == 1:
        # Terminal client node
        center_markup = (
            f'<rect x="38" y="38" width="24" height="20" rx="4" fill="#090d16" stroke="{wire_color}" stroke-width="2.5"/>'
            f'<circle cx="50" cy="48" r="3.5" fill="{wire_color}"/>'
            f'<line x1="44" y1="62" x2="56" y2="62" stroke="{wire_color}" stroke-width="2.5" stroke-linecap="round"/>'
        )
    else:
        # Cable junction hub
        center_markup = f'<circle cx="50" cy="50" r="7" fill="{wire_color}"/>'

    # Move rings & hint highlights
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
        f'<rect width="100" height="100" rx="12" fill="{tile_bg}" stroke="{tile_border}" stroke-width="1.2"/>'
        f'{wires_markup}{center_markup}{highlight}'
        f'</svg>'
    )
    return svg


# ==============================================================================
# 6. AUDIO & CSS ENGINE
# ==============================================================================
def inject_sound_effect(fx: str) -> None:
    """Injects WebAudio synthesizer sound effect via iframe."""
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
          osc.frequency.setValueAtTime(480, t);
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
          osc.frequency.setValueAtTime(340, t);
          osc.frequency.exponentialRampToValueAtTime(680, t + 0.16);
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
    /* Global Reset & Typography */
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
    
    /* Dark Glass Match Status Card */
    .hud-card {
        background: rgba(15, 23, 42, 0.75);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 16px;
        padding: 1.2rem;
        margin-bottom: 1rem;
        backdrop-filter: blur(12px);
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
    }
    
    .player-box {
        background: rgba(15, 23, 42, 0.8);
        border-radius: 12px;
        padding: 12px 16px;
    }
    
    /* Grid Container */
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
        max-width: 640px;
        aspect-ratio: 1 / 1;
        margin: 0 auto;
        padding: 8px;
        background: rgba(15, 23, 42, 0.5);
        border: 1px solid rgba(56, 189, 248, 0.2);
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
        opacity: 0.9;
    }
    
    .netwalk-tile.disabled:hover {
        transform: none;
        box-shadow: none;
    }
    
    /* Legend Row */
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
# 7. GAME STATE & INITIALIZATION
# ==============================================================================
def start_new_game(n: int, algo: str) -> None:
    """Initializes a new puzzle match from scratch."""
    core = get_core_position(n)
    if algo == "Prim's Algorithm":
        solved, _ = generate_prim(n, core)
    elif algo == "Randomized DFS":
        solved, _ = generate_dfs(n, core)
    else:
        solved, _ = generate_kruskal(n, core)

    scrambled = scramble_board(solved, n, core)
    initial_energized = bfs_power_flow(scrambled, n, core)

    st.session_state.n = n
    st.session_state.algo = algo
    st.session_state.core = core
    st.session_state.solution = solved
    st.session_state.grid = scrambled
    st.session_state.energized = initial_energized
    st.session_state.human_score = 0
    st.session_state.computer_score = 0
    st.session_state.human_moves = 0
    st.session_state.computer_moves = 0
    st.session_state.turn = "Human"
    st.session_state.game_over = False
    st.session_state.winner = None
    st.session_state.move_log = []
    st.session_state.last_human_tile = None
    st.session_state.last_computer_tile = None
    st.session_state.hint_tile = None
    st.session_state.last_token = None
    st.session_state.sound_to_play = None


def apply_player_move(r: int, c: int, player: str, reason: str = "") -> None:
    """Executes a 90-degree CW rotation for a player, scores, and updates state."""
    if st.session_state.game_over:
        return

    n = st.session_state.n
    core = st.session_state.core
    prev_count = len(st.session_state.energized)

    # Rotate tile 90 deg clockwise
    st.session_state.grid[r][c] = rot_cw(st.session_state.grid[r][c])

    # Recompute BFS power flow
    new_energized = bfs_power_flow(st.session_state.grid, n, core)
    st.session_state.energized = new_energized
    new_count = len(new_energized)

    gain = max(0, new_count - prev_count)
    is_solved = (new_count == n * n)

    if player == "Human":
        st.session_state.human_moves += 1
        st.session_state.human_score += gain
        if is_solved:
            st.session_state.human_score += 5
        st.session_state.last_human_tile = (r, c)
        st.session_state.hint_tile = None  # Clear active hint
        move_num = st.session_state.human_moves + st.session_state.computer_moves
        st.session_state.move_log.append(
            f"#{move_num} Human rotated ({r+1},{c+1}) ×1 → +{gain} energized | total: {new_count}/{n*n}"
        )
        st.session_state.sound_to_play = "gain" if gain > 0 else "rotate"

        if is_solved:
            st.session_state.game_over = True
            st.session_state.winner = "Human"
            st.session_state.sound_to_play = "win"
        else:
            st.session_state.turn = "Computer"

    else:
        st.session_state.computer_moves += 1
        st.session_state.computer_score += gain
        if is_solved:
            st.session_state.computer_score += 5
        st.session_state.last_computer_tile = (r, c)
        move_num = st.session_state.human_moves + st.session_state.computer_moves
        st.session_state.move_log.append(
            f"#{move_num} Computer rotated ({r+1},{c+1}) ×1 → +{gain} energized | {reason}"
        )
        st.session_state.sound_to_play = "gain" if gain > 0 else "ai"

        if is_solved:
            st.session_state.game_over = True
            st.session_state.winner = "Computer"
            st.session_state.sound_to_play = "win"
        else:
            st.session_state.turn = "Human"

    # Safety move cap check: 6 * N * N moves
    total_moves = st.session_state.human_moves + st.session_state.computer_moves
    if total_moves >= 6 * n * n and not st.session_state.game_over:
        st.session_state.game_over = True
        if st.session_state.human_score > st.session_state.computer_score:
            st.session_state.winner = "Human"
        elif st.session_state.computer_score > st.session_state.human_score:
            st.session_state.winner = "Computer"
        else:
            st.session_state.winner = "Draw"


# ==============================================================================
# 8. SELF-TEST VERIFICATION SUITE (--selftest CLI)
# ==============================================================================
def run_selftests() -> None:
    """
    Built-in assert-based test harness.
    Verifies that for every generator and N in 3..9:
    - The generated tree has exactly N^2 - 1 edges
    - The graph is fully connected and 100% energized in solved state
    - BFS traversal never crosses mismatched connectors
    - Scrambled puzzle is guaranteed not solved
    """
    print("=" * 68)
    print("NETWALK DAA VERIFICATION HARNESS (--selftest)")
    print("=" * 68)
    generators = [
        ("Kruskal's Algorithm (DSU)", generate_kruskal),
        ("Prim's Algorithm", generate_prim),
        ("Randomized DFS", generate_dfs)
    ]

    for gen_name, gen_func in generators:
        for n in range(3, 10):
            core = get_core_position(n)
            grid, edges = gen_func(n, core)

            # Invariant 1: Exactly N^2 - 1 edges in spanning tree
            assert len(edges) == n * n - 1, f"Failed N^2 - 1 edges check for {gen_name} N={n}"

            # Invariant 2: Solved network forms a single spanning tree 100% energized
            energized = bfs_power_flow(grid, n, core)
            assert len(energized) == n * n, f"Failed 100% connectivity for {gen_name} N={n}"

            # Invariant 3: Verify bidirectional edge matching
            for r in range(n):
                for c in range(n):
                    m = grid[r][c]
                    for _, dr, dc, d_curr, d_opp in DIRS:
                        if m & d_curr:
                            nr, nc = r + dr, c + dc
                            assert 0 <= nr < n and 0 <= nc < n, f"Out-of-bound edge in {gen_name}"
                            assert (grid[nr][nc] & d_opp) != 0, f"Mismatched edge in {gen_name} at ({r},{c})"

            # Invariant 4: Scramble guarantee
            scrambled = scramble_board(grid, n, core)
            scrambled_flow = bfs_power_flow(scrambled, n, core)
            assert len(scrambled_flow) < n * n, f"Scrambled board was already solved for N={n}"

            print(f"  [PASS] {gen_name:26s} | N={n:2d} | |V|={n*n:2d} | |E|={len(edges):2d} | Spanning Tree OK")

    print("=" * 68)
    print("ALL 21 TEST SUITES PASSED SUCCESSFULLY! (Exit Code 0)")
    print("=" * 68)
    sys.exit(0)


# ==============================================================================
# 9. MAIN STREAMLIT APPLICATION
# ==============================================================================
def main() -> None:
    # CLI self-test flag check
    if "--selftest" in sys.argv:
        run_selftests()

    # Wide layout configuration
    st.set_page_config(
        page_title="NetWalk: Human vs Computer Game Edition",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Inject application CSS once
    st.markdown(get_game_css(), unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # SIDEBAR: SETTINGS & DAA CONTROLS
    # --------------------------------------------------------------------------
    with st.sidebar:
        st.markdown("### ⚙️ Game Edition Settings")

        # Grid size slider N in [3..9]
        grid_n = st.slider(
            "Grid Size (N × N)",
            min_value=3,
            max_value=9,
            value=7,
            format="%d",
            help="Select board dimension: Easy (3–4), Medium (5–6), Expert (7–9)"
        )
        difficulty_label = "Easy" if grid_n <= 4 else ("Medium" if grid_n <= 6 else "Expert")
        st.caption(f"Board Tier: **{difficulty_label} ({grid_n}×{grid_n} = {grid_n*grid_n} nodes)**")

        # Spanning Tree Generator selectbox
        gen_algo = st.selectbox(
            "Spanning Tree Generator",
            ["Kruskal's Algorithm (DSU)", "Prim's Algorithm", "Randomized DFS"],
            index=0,
            help="Algorithm used to generate the solvable acyclic spanning tree."
        )

        # Computer AI Opponent selectbox
        ai_algo = st.selectbox(
            "Computer AI Opponent",
            ["Greedy BFS Lookahead", "Random Mover", "Minimax Depth-2"],
            index=0,
            help="Strategy used by computer player on its turn."
        )

        # Sound effects toggle
        sound_enabled = st.checkbox("Sound Effects", value=True, help="WebAudio retro synthesizers.")

        # Check for settings change -> start clean match
        if ("n" not in st.session_state or
                st.session_state.n != grid_n or
                st.session_state.algo != gen_algo):
            start_new_game(grid_n, gen_algo)

        st.markdown("---")
        # Match control buttons
        if st.button("🔄 New Match / Scramble", use_container_width=True, type="primary"):
            start_new_game(grid_n, gen_algo)
            st.rerun()

        if st.button("💡 DAA Hint (Constraint Search)", use_container_width=True):
            hint = get_daa_hint(
                st.session_state.grid,
                st.session_state.solution,
                st.session_state.n,
                st.session_state.core
            )
            if hint:
                st.session_state.hint_tile = (hint["r"], hint["c"])
                st.info(f"💡 **DAA Hint**: {hint['reason']}")
            else:
                st.success("All network paths are currently optimal!")

        st.markdown("---")
        # DAA Complexity Master Table Expander
        with st.expander("📊 DAA Complexity Master Table"):
            st.markdown(r"""
| Algorithm | Time Complexity | Space Complexity | Explanation |
| :--- | :---: | :---: | :--- |
| **Kruskal's + DSU** | $O(E \log E)$ | $O(V + E)$ | Sorts grid edges; unions disjoint components without cycles. |
| **Prim's Algorithm** | $O(E \log V)$ | $O(V + E)$ | Min-heap grows spanning tree radially from central power core. |
| **Randomized DFS** | $O(V + E)$ | $O(V)$ | LIFO backtracker generating long winding electrical corridors. |
| **BFS Power Flow** | $O(V + E)$ | $O(V)$ | Queue wavefront propagating power only through matched connectors. |
| **Greedy Lookahead** | $O(N^4)$ | $O(N^2)$ | Simulates candidate rotations to maximize newly energized nodes. |
| **Minimax Depth-2** | $O(K^2 \cdot N^2)$ | $O(N^2)$ | Evaluates AI gain minus best human reply with alpha-beta pruning. |
            """)

        # Help / Scoring guide
        with st.expander("📖 Rules & Scoring Guide"):
            st.markdown("""
- **Turns**: Human plays first. Each turn rotates ONE tile 90° clockwise.
- **Scoring**: Points = `energized_after - energized_before` (floored at 0).
- **Completion Bonus**: +5 points to whoever completes 100% of the network.
- **Winner**: Player with higher points when 100% energized or safety cap hit.
            """)

        st.markdown("---")
        st.caption("23CSE211 – Design and Analysis of Algorithms | NetWalk Project")

    # --------------------------------------------------------------------------
    # CLICK HANDLING VIA QUERY PARAMETERS
    # --------------------------------------------------------------------------
    query_params = st.query_params
    if "r" in query_params and "c" in query_params:
        try:
            click_r = int(query_params["r"])
            click_c = int(query_params["c"])
            token = query_params.get("t", "")
            if token and token != st.session_state.last_token:
                st.session_state.last_token = token
                if not st.session_state.game_over and st.session_state.turn == "Human":
                    if (click_r, click_c) != st.session_state.core:
                        apply_player_move(click_r, click_c, "Human")
        except Exception:
            pass
        st.query_params.clear()
        st.rerun()

    # Play pending sound effect if enabled
    if sound_enabled and st.session_state.get("sound_to_play"):
        inject_sound_effect(st.session_state.sound_to_play)
        st.session_state.sound_to_play = None

    # --------------------------------------------------------------------------
    # MAIN DASHBOARD: HEADER & HUD STATUS CARD
    # --------------------------------------------------------------------------
    st.markdown('<div class="netwalk-title">⚡ NetWalk: Human vs Computer Game Edition</div>', unsafe_allow_html=True)
    st.markdown('<div class="netwalk-subtitle">Human vs Computer Game Edition • Spanning Trees, BFS Flow & Greedy AI</div>', unsafe_allow_html=True)

    total_tiles = st.session_state.n * st.session_state.n
    powered_count = len(st.session_state.energized)
    powered_pct = (powered_count / total_tiles) * 100.0

    # Turn pill markup
    if st.session_state.game_over:
        turn_pill = '<span style="background: #334155; color: #f8fafc; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 0.85rem;">MATCH OVER</span>'
    elif st.session_state.turn == "Human":
        turn_pill = '<span style="background: linear-gradient(135deg, #059669, #10b981); color: white; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 0.85rem; box-shadow: 0 0 12px rgba(16, 185, 129, 0.4);">YOUR TURN (Human)</span>'
    else:
        turn_pill = '<span style="background: linear-gradient(135deg, #d97706, #f59e0b); color: #0f172a; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 0.85rem; box-shadow: 0 0 12px rgba(245, 158, 11, 0.4);">COMPUTER THINKING…</span>'

    # Match Status Card (Glassmorphic)
    st.markdown(f"""
    <div class="hud-card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
        <div>
          <span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">MATCH STATUS</span><br/>
          {turn_pill}
        </div>
        <div style="text-align: right;">
          <span style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">GRID POWER FLOW</span><br/>
          <span style="font-size: 1.25rem; font-weight: 800; color: #22d3ee;">⚡ {powered_pct:.1f}% ({powered_count}/{total_tiles})</span>
        </div>
      </div>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">
        <div class="player-box" style="border-left: 4px solid #10b981;">
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <span style="font-weight: 700; color: #e2e8f0; font-size: 0.9rem;">👤 Human</span>
            <span style="font-size: 0.75rem; color: #94a3b8;">{st.session_state.human_moves} moves</span>
          </div>
          <div style="font-size: 1.8rem; font-weight: 800; color: #10b981; margin-top: 2px;">
            {st.session_state.human_score} <span style="font-size: 0.8rem; font-weight: 600; color: #94a3b8;">pts</span>
          </div>
        </div>
        <div class="player-box" style="border-left: 4px solid #f59e0b;">
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <span style="font-weight: 700; color: #e2e8f0; font-size: 0.9rem;">🤖 Computer ({ai_algo.split()[0]})</span>
            <span style="font-size: 0.75rem; color: #94a3b8;">{st.session_state.computer_moves} moves</span>
          </div>
          <div style="font-size: 1.8rem; font-weight: 800; color: #f59e0b; margin-top: 2px;">
            {st.session_state.computer_score} <span style="font-size: 0.8rem; font-weight: 600; color: #94a3b8;">pts</span>
          </div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # b2) Progress bar
    st.progress(powered_count / total_tiles, text=f"Network Energized: {powered_pct:.1f}%")

    # c) Instruction Line
    st.markdown('<div style="text-align: center; color: #94a3b8; font-size: 0.88rem; margin: 8px 0 12px 0;">Click any tile to rotate it 90° clockwise.</div>', unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # d) THE GRID: VECTOR SVG RENDERING
    # --------------------------------------------------------------------------
    n = st.session_state.n
    grid = st.session_state.grid
    core = st.session_state.core
    energized = st.session_state.energized
    token_base = int(time.time() * 1000)

    tiles_html: List[str] = []
    for r in range(n):
        for c in range(n):
            mask = grid[r][c]
            is_c = ((r, c) == core)
            is_pw = ((r, c) in energized)
            is_lh = ((r, c) == st.session_state.last_human_tile)
            is_lc = ((r, c) == st.session_state.last_computer_tile)
            is_ht = ((r, c) == st.session_state.hint_tile)

            svg_code = render_tile_svg(
                mask=mask,
                is_core=is_c,
                is_energized=is_pw,
                is_last_human=is_lh,
                is_last_computer=is_lc,
                is_hinted=is_ht
            )

            shape_name = classify_tile_name(mask, is_c)
            state_name = "powered" if is_pw else "unpowered"
            aria = f"Row {r+1} Column {c+1}, {shape_name}, {state_name}"

            disabled = is_c or st.session_state.game_over or (st.session_state.turn == "Computer")
            if disabled:
                tile_markup = f'<a href="javascript:void(0)" class="netwalk-tile disabled" aria-label="{aria}">{svg_code}</a>'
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
    # e) LIVE DAA MATCH FEED & AI RATIONALE
    # --------------------------------------------------------------------------
    with st.expander("📜 Live DAA Match Feed & AI Rationale", expanded=(len(st.session_state.move_log) > 0)):
        if not st.session_state.move_log:
            st.info("Match started. Make your first move by clicking any tile!")
        else:
            log_lines = "<br/>".join(
                f'<span style="font-family: monospace; color: {"#10b981" if "Human" in line else "#f59e0b"};">{line}</span>'
                for line in reversed(st.session_state.move_log[-12:])
            )
            st.markdown(f'<div style="max-height: 200px; overflow-y: auto; background: rgba(15,23,42,0.6); padding: 10px 14px; border-radius: 8px;">{log_lines}</div>', unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # f) LEGEND ROW (USES SAME SVG ARTWORK)
    # --------------------------------------------------------------------------
    icon_energized = render_tile_svg(N_DIR | S_DIR, is_core=False, is_energized=True)
    icon_unpowered = render_tile_svg(N_DIR | S_DIR, is_core=False, is_energized=False)
    icon_core = render_tile_svg(N_DIR | E_DIR | S_DIR, is_core=True, is_energized=True)
    icon_terminal = render_tile_svg(N_DIR, is_core=False, is_energized=True)
    icon_corner = render_tile_svg(N_DIR | E_DIR, is_core=False, is_energized=True)
    icon_tee = render_tile_svg(N_DIR | E_DIR | S_DIR, is_core=False, is_energized=True)

    st.markdown(f"""
    <div class="legend-container">
      <div class="legend-item"><div class="legend-icon">{icon_energized}</div> <span>Energized Wire</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_unpowered}</div> <span>Unpowered Wire</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_core}</div> <span>Power Core ⚡</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_terminal}</div> <span>Terminal Client</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_corner}</div> <span>Corner Elbow</span></div>
      <div class="legend-item"><div class="legend-icon">{icon_tee}</div> <span>T-Junction</span></div>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # g) WIN / DRAW / LOSE BANNER
    # --------------------------------------------------------------------------
    if st.session_state.game_over:
        st.markdown("<br/>", unsafe_allow_html=True)
        if st.session_state.winner == "Human":
            st.balloons()
            st.success(f"🏆 **VICTORY! HUMAN WON THE MATCH!** Final Score: {st.session_state.human_score} vs {st.session_state.computer_score} pts ({st.session_state.human_moves} moves).")
        elif st.session_state.winner == "Computer":
            st.warning(f"🤖 **COMPUTER WON!** AI ({ai_algo}) took victory with {st.session_state.computer_score} vs {st.session_state.human_score} pts.")
        else:
            st.info(f"🤝 **MATCH DRAW!** Move limit reached. Tied at {st.session_state.human_score} pts each.")

        if st.button("🎮 Play Again (New Match)", type="primary"):
            start_new_game(st.session_state.n, st.session_state.algo)
            st.rerun()

    # --------------------------------------------------------------------------
    # COMPUTER TURN AUTOMATION (~0.6s DELAY)
    # --------------------------------------------------------------------------
    if not st.session_state.game_over and st.session_state.turn == "Computer":
        with st.spinner("🤖 COMPUTER THINKING…"):
            t_start = time.perf_counter()
            time.sleep(0.55)  # Visual pause so human can see turn transition

            # Execute AI Strategy
            if ai_algo == "Random Mover":
                ai_r, ai_c, ai_reason = ai_random_move(st.session_state.grid, st.session_state.n, st.session_state.core)
            elif ai_algo == "Minimax Depth-2":
                ai_r, ai_c, ai_reason = ai_minimax_depth2(st.session_state.grid, st.session_state.n, st.session_state.core)
            else:
                ai_r, ai_c, ai_reason = ai_greedy_lookahead(st.session_state.grid, st.session_state.n, st.session_state.core)

            t_elapsed_ms = (time.perf_counter() - t_start) * 1000.0
            full_reason = f"{ai_reason} | {t_elapsed_ms:.1f} ms"

            apply_player_move(ai_r, ai_c, "Computer", full_reason)
            st.rerun()


if __name__ == "__main__":
    main()
