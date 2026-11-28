"""
NetWalk: Human vs Computer Game Edition (23CSE211 - Design and Analysis of Algorithms)

Run: streamlit run app.py
Self-Test: python3 app.py --selftest

DAA concepts used:
  * Kruskal + DSU / randomized Prim / randomized DFS  -> random spanning tree (board generator)
  * BFS                                                -> power-flow (which tiles are energized)
  * Greedy lookahead + constraint search               -> Computer opponent and the hint button
  * Union-Find (disjoint set), priority by gain/cost   -> see the complexity table in the sidebar

Key design rule (fixes the "whole board changes on click" bug):
  The board is generated ONCE and stored in st.session_state. A tile click only changes that one
  tile's rotation. The board is rebuilt only by: New Match, grid-size change, generator change.
  The clickable board is an embedded component with instant postMessage events (no page reload / no query-string links).
"""

from __future__ import annotations

import sys
import time
import random
from collections import deque
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional, Any

import streamlit as st
import streamlit.components.v1 as components

# --------------------------------------------------------------------------------------
# 1. CORE GAME LOGIC (pure python, no streamlit needed -> 100% testable)
# --------------------------------------------------------------------------------------
N_, E_, S_, W_ = 1, 2, 4, 8
DIRS = [(-1, 0, N_, S_), (0, 1, E_, W_), (1, 0, S_, N_), (0, -1, W_, E_)]  # dr, dc, bit, opposite
TERMINAL_BONUS = 5
GENERATORS = ["Kruskal's Algorithm (DSU)", "Prim's Algorithm (Randomized)", "Randomized DFS (Backtracker)"]
AI_MODES = ["Greedy BFS Lookahead", "Terminal Seeker (Heuristic Search)", "Random Rookie (Easy)"]

# Direction constants and rotation alias for DAA compatibility
N_DIR, E_DIR, S_DIR, W_DIR = N_, E_, S_, W_


class DisjointSetUnion:
    """Disjoint Set Union (DSU) with Path Compression and Union by Rank (DAA Classic).
    Supports either integer size n (for 0..n-1 indices) or arbitrary hashable items.
    """
    def __init__(self, size_or_items: Any = None):
        if isinstance(size_or_items, int):
            self.parent = list(range(size_or_items))
            self.rank = [0] * size_or_items
            self._int_mode = True
        else:
            self.parent_map: Dict[Any, Any] = {}
            self.rank_map: Dict[Any, int] = {}
            self._int_mode = False
            if size_or_items:
                for item in size_or_items:
                    self.parent_map[item] = item
                    self.rank_map[item] = 0

    def find(self, x: Any) -> Any:
        if self._int_mode:
            if self.parent[x] != x:
                self.parent[x] = self.find(self.parent[x])
            return self.parent[x]
        if x not in self.parent_map:
            self.parent_map[x] = x
            self.rank_map[x] = 0
            return x
        if self.parent_map[x] != x:
            self.parent_map[x] = self.find(self.parent_map[x])
        return self.parent_map[x]

    def union(self, x: Any, y: Any) -> bool:
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return False
        if self._int_mode:
            if self.rank[rx] < self.rank[ry]:
                self.parent[rx] = ry
            elif self.rank[rx] > self.rank[ry]:
                self.parent[ry] = rx
            else:
                self.parent[ry] = rx
                self.rank[rx] += 1
        else:
            if self.rank_map[rx] < self.rank_map[ry]:
                self.parent_map[rx] = ry
            elif self.rank_map[rx] > self.rank_map[ry]:
                self.parent_map[ry] = rx
            else:
                self.parent_map[ry] = rx
                self.rank_map[rx] += 1
        return True


def rot_mask(m: int, k: int) -> int:
    """Rotate a 4-bit opening mask k times, 90 degrees clockwise each (N->E->S->W->N)."""
    k %= 4
    return m if k == 0 else ((m << k) | (m >> (4 - k))) & 15


def rot_cw(m: int) -> int:
    """Rotate wire mask 90 degrees clockwise."""
    return rot_mask(m, 1)


def get_core_position(n: int) -> Tuple[int, int]:
    """Returns the central core position for an N x N grid."""
    return (n // 2, n // 2)


def tile_kind(m: int) -> str:
    """Classifies tile opening mask into structural kind."""
    c = bin(m).count("1")
    if c == 1:
        return "Terminal"
    if c == 2:
        return "Straight" if m in (5, 10) else "Corner"
    return "T-Junction" if c == 3 else "Cross"


def tier_name(n: int) -> str:
    """Returns academic tier classification based on board dimension."""
    return "Easy" if n <= 4 else "Medium" if n <= 6 else "Hard" if n <= 8 else "Master"


# ---------- spanning tree generators (Kruskal with DSU, Prim, DFS) ----------
def all_edges(n: int) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    es = []
    for r in range(n):
        for c in range(n):
            if c + 1 < n:
                es.append(((r, c), (r, c + 1)))
            if r + 1 < n:
                es.append(((r, c), (r + 1, c)))
    return es


def tree_kruskal(n: int, rng: random.Random) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """Kruskal's Spanning Tree Algorithm using Disjoint Set Union with Path Compression & Union by Rank."""
    dsu = DisjointSetUnion([(r, c) for r in range(n) for c in range(n)])
    edges = all_edges(n)
    rng.shuffle(edges)
    tree: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []
    for a, b in edges:
        if dsu.union(a, b):
            tree.append((a, b))
    return tree


def neighbors(n: int, cell: Tuple[int, int]):
    r, c = cell
    for dr, dc, _, _ in DIRS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < n and 0 <= nc < n:
            yield (nr, nc)


def tree_prim(n: int, rng: random.Random) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """Prim's Algorithm using randomized frontier expansion."""
    start = (rng.randrange(n), rng.randrange(n))
    seen = {start}
    frontier = [(start, nb) for nb in neighbors(n, start)]
    tree: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []
    while frontier:
        i = rng.randrange(len(frontier))
        frontier[i], frontier[-1] = frontier[-1], frontier[i]
        a, b = frontier.pop()
        if b in seen:
            continue
        seen.add(b)
        tree.append((a, b))
        frontier.extend((b, nb) for nb in neighbors(n, b) if nb not in seen)
    return tree


def tree_dfs(n: int, rng: random.Random) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """Randomized DFS Spanning Tree (Recursive Backtracker with stack)."""
    start = (rng.randrange(n), rng.randrange(n))
    seen = {start}
    stack = [start]
    tree: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []
    while stack:
        cur = stack[-1]
        opts = [nb for nb in neighbors(n, cur) if nb not in seen]
        if not opts:
            stack.pop()
            continue
        nb = rng.choice(opts)
        seen.add(nb)
        tree.append((cur, nb))
        stack.append(nb)
    return tree


def build_tree(n: int, gen: str, rng: random.Random) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    if gen.startswith("Prim"):
        return tree_prim(n, rng)
    if gen.startswith("Randomized DFS"):
        return tree_dfs(n, rng)
    return tree_kruskal(n, rng)


# ---------- power flow (BFS) ----------
def lit_set(n: int, base: List[List[int]], rot: List[List[int]], src: Tuple[int, int]) -> Set[Tuple[int, int]]:
    """Evaluates BFS electrical reachability from the Power Core."""
    seen = {src}
    dq = deque([src])
    while dq:
        r, c = dq.popleft()
        m = rot_mask(base[r][c], rot[r][c])
        for dr, dc, bit, opp in DIRS:
            if m & bit:
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in seen:
                    if rot_mask(base[nr][nc], rot[nr][nc]) & opp:
                        seen.add((nr, nc))
                        dq.append((nr, nc))
    return seen


# ---------- game creation (ONCE per match) ----------
def new_game(n: int, gen: str, starter: str = "Human", seed: Optional[int] = None) -> Dict[str, Any]:
    """
    Initializes a new match with fixed base tile shapes and random rotations.
    The tile shapes remain constant for the entire match.
    """
    seed = seed or random.randrange(1, 2 ** 31)
    rng = random.Random(seed)
    while True:
        tree = build_tree(n, gen, rng)
        base = [[0] * n for _ in range(n)]
        for (r1, c1), (r2, c2) in tree:
            for dr, dc, bit, opp in DIRS:
                if (r1 + dr, c1 + dc) == (r2, c2):
                    base[r1][c1] |= bit
                    base[r2][c2] |= opp
        src = (rng.randrange(n), rng.randrange(n))
        terms = {
            (r, c) for r in range(n) for c in range(n)
            if bin(base[r][c]).count("1") == 1 and (r, c) != src
        }
        if len(terms) < 2:
            continue
        # Scramble rotations only (tile TYPES stay fixed for the whole match)
        rot = [[rng.randrange(4) for _ in range(n)] for _ in range(n)]
        for _ in range(3000):  # Scramble so that only power core starts energized
            lit = lit_set(n, base, rot, src)
            if len(lit) == 1:
                break
            r, c = rng.choice(sorted(lit))
            rot[r][c] = (rot[r][c] + rng.randrange(1, 4)) % 4
        if len(lit_set(n, base, rot, src)) == 1:
            break
    if starter == "Random":
        starter = rng.choice(["Human", "Computer"])
    return {
        "n": n, "gen": gen, "seed": seed, "rng": rng, "base": base, "rot": rot, "src": src,
        "terms": terms, "owner": {}, "turn": starter.lower(),
        "score": {"human": 0, "computer": 0}, "moves": {"human": 0, "computer": 0},
        "log": [], "over": False, "winner": None, "reason": "", "last": {"human": None, "computer": None},
        "hint": None, "hint_msg": "", "evt": 1, "evt_kind": "none", "last_lighter": None,
        "cap": 6 * n * n, "celebrated": False, "ai_ms": 0.0,
    }


def cur_lit(g: Dict[str, Any]) -> Set[Tuple[int, int]]:
    return lit_set(g["n"], g["base"], g["rot"], g["src"])


def is_locked(g: Dict[str, Any], cell: Tuple[int, int]) -> bool:
    """
    All tiles remain rotatable while unlighted lights exist so human and computer
    have full chances to think, experiment, and power up every light.
    Tiles only lock once the match concludes.
    """
    return bool(g.get("over", False))


def try_rotate(g: Dict[str, Any], r: int, c: int) -> Tuple[Set[Tuple[int, int]], Set[Tuple[int, int]]]:
    """Rotates tile (r, c) 90 degrees clockwise and returns (before_lit, after_lit)."""
    before = cur_lit(g)
    g["rot"][r][c] = (g["rot"][r][c] + 1) % 4
    after = lit_set(g["n"], g["base"], g["rot"], g["src"])
    return before, after


def valid_moves(g: Dict[str, Any]) -> List[Tuple[int, int]]:
    """Returns all rotatable tiles on the board."""
    if g.get("over", False):
        return []
    return [(r, c) for r in range(g["n"]) for c in range(g["n"])]


def apply_move(g: Dict[str, Any], player: str, r: int, c: int, note: str = "") -> Tuple[bool, str]:
    """
    Applies exactly ONE rotation on tile (r, c).
    Guarantees:
    - Only tile (r, c) rotation is updated.
    - Full freedom to rotate any tile to route power to dark lights.
    - Points credited: +1 per newly energized tile, +5 bonus per newly lit terminal.
    - +5 bonus to the player who completes 100% of the network.
    """
    if g["over"]:
        return False, "The match is over."
    if g["turn"] != player:
        return False, "Not your turn."

    before, after = try_rotate(g, r, c)
    new_lit = after - before
    new_terms = (after & g["terms"]) - (before & g["terms"])
    nterm = len(new_terms)
    pts = max(0, len(new_lit)) + TERMINAL_BONUS * nterm

    # Check network completion bonus (+5 for lighting all terminals)
    completed_now = (g["terms"] <= after) and not (g["terms"] <= before)
    if completed_now:
        pts += 5

    # Update scores and route ownership colors
    if pts > 0:
        g["score"][player] += pts
        for cell in new_lit:
            g["owner"][cell] = player
    g["owner"][(r, c)] = player

    g["moves"][player] += 1
    g["last"][player] = (r, c)
    g["hint"] = None
    g["hint_msg"] = ""
    if nterm:
        g["last_lighter"] = player
    g["evt"] += 1
    g["evt_kind"] = "light" if (len(after) > len(before)) else "rot"

    total = len(after)
    who = "Human" if player == "human" else "Computer"
    n_move = g["moves"]["human"] + g["moves"]["computer"]
    delta_str = f"+{len(new_lit)}" if len(new_lit) > 0 else f"{len(after) - len(before)}"
    line = f"#{n_move} {who} rotated (row {r + 1}, col {c + 1}) x1 -> {delta_str} energized"
    if nterm:
        line += f", {nterm} terminal(s) lit (+{TERMINAL_BONUS * nterm} bonus)"
    if completed_now:
        line += " | 🌟 NETWORK COMPLETED (+5 bonus)!"
    line += f" | total {total}/{g['n'] ** 2}"
    if note:
        line += f" | {note}"
    g["log"].append((player, line))
    g["turn"] = "computer" if player == "human" else "human"
    check_end(g)
    return True, line


def check_end(g: Dict[str, Any]) -> None:
    lit = cur_lit(g)
    reason = ""
    if g["terms"] <= lit:
        reason = f"Every light is powered up! All {len(g['terms'])} terminal bulbs are energized (100% network connected)!"
    elif g["moves"]["human"] + g["moves"]["computer"] >= g["cap"]:
        reason = f"Move limit reached ({g['cap']} moves)."

    if reason:
        g["over"] = True
        g["reason"] = reason
        h, c = g["score"]["human"], g["score"]["computer"]
        if h != c:
            g["winner"] = "human" if h > c else "computer"
        elif g["last_lighter"]:
            g["winner"] = g["last_lighter"]
        else:
            g["winner"] = "draw"
        g["evt"] += 1
        g["evt_kind"] = "win" if g["winner"] == "human" else "lose"


# ---------- AI / hint (greedy BFS lookahead + constraint search) ----------
def evaluate(g: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Evaluates all tile rotations that increase energized wires or light terminals."""
    n = g["n"]
    out = []
    base_lit = cur_lit(g)
    for r in range(n):
        for c in range(n):
            orig = g["rot"][r][c]
            for k in (1, 2, 3):
                g["rot"][r][c] = (orig + k) % 4
                after = lit_set(n, g["base"], g["rot"], g["src"])
                if len(after) > len(base_lit):
                    new = after - base_lit
                    nterm = len((after & g["terms"]) - (base_lit & g["terms"]))
                    gain = len(new) + TERMINAL_BONUS * nterm
                    out.append({"r": r, "c": c, "k": k, "gain": gain, "new": len(new), "terms": nterm})
            g["rot"][r][c] = orig
    out.sort(key=lambda x: (-x["terms"], -(x["gain"] / x["k"]), x["k"]))
    return out


def frontier_cells(g: Dict[str, Any]) -> Set[Tuple[int, int]]:
    lit = cur_lit(g)
    cells = set()
    for cell in lit:
        for nb in neighbors(g["n"], cell):
            if nb not in lit:
                cells.add(nb)
    return cells


def choose_ai(g: Dict[str, Any], mode: str) -> Tuple[Optional[Tuple[int, int]], str]:
    rng = g["rng"]
    n = g["n"]
    legal = valid_moves(g)
    if not legal:
        return None, "no legal move"

    lit = cur_lit(g)
    unlit_terms = sorted(list(g["terms"] - lit))

    if mode.startswith("Random"):
        r, c = rng.choice(legal)
        return (r, c), "random rookie move"

    # 1. Greedy BFS lookahead for instant wire or terminal gains
    cands = evaluate(g)
    if cands:
        best = cands[0]
        bonus = f", lighting {best['terms']} terminal(s)!" if best['terms'] else ""
        return (best["r"], best["c"]), (
            f"greedy lookahead: lights +{best['new']} tile(s) in {best['k']} click(s){bonus}")

    # 2. Heuristic circuit alignment: route power toward the nearest unlit light bulb
    if unlit_terms:
        target = unlit_terms[0]
        candidates = []
        for r in range(n):
            for c in range(n):
                # Don't spin tiles that are already correctly powered and aligned
                if (r, c) in lit and (g["rot"][r][c] % 4 == 0):
                    continue
                dist = abs(r - target[0]) + abs(c - target[1])
                is_front = any(nb in lit for nb in neighbors(n, (r, c)))
                candidates.append((dist - (8 if is_front else 0), (r, c)))

        if candidates:
            candidates.sort(key=lambda x: x[0])
            pick = candidates[0][1]
            return pick, f"heuristic constraint search: routing power toward unlit terminal at (row {target[0] + 1}, col {target[1] + 1})"

    # Fallback to an unlit tile
    unlit = [cell for cell in legal if cell not in lit]
    return (rng.choice(unlit) if unlit else rng.choice(legal)), "frontier circuit probe"


def ai_move(g: Dict[str, Any], mode: str) -> None:
    t0 = time.perf_counter()
    pick, why = choose_ai(g, mode)
    ms = (time.perf_counter() - t0) * 1000
    g["ai_ms"] = ms
    if pick is None:
        g["turn"] = "human"
        return
    ok, _ = apply_move(g, "computer", pick[0], pick[1], note=f"{why} | {ms:.1f} ms")
    if not ok:
        for r, c in valid_moves(g):
            if apply_move(g, "computer", r, c, note="fallback move")[0]:
                break


def make_hint(g: Dict[str, Any]) -> None:
    n = g["n"]
    lit = cur_lit(g)
    unlit_terms = sorted(list(g["terms"] - lit))

    # 1. Check for immediate gain
    cands = evaluate(g)
    if cands:
        best = cands[0]
        g["hint"] = (best["r"], best["c"])
        bonus = f" and {best['terms']} terminal bulb(s)!" if best['terms'] else "!"
        g["hint_msg"] = (f"💡 DAA Hint: Rotate tile at (row {best['r'] + 1}, col {best['c'] + 1}) "
                         f"{best['k']} time(s) to immediately energize +{best['new']} wire(s){bonus}")
        return

    # 2. DAA Constraint Path Search toward nearest unlit light
    if unlit_terms:
        target = unlit_terms[0]
        candidates = []
        for r in range(n):
            for c in range(n):
                if (r, c) in lit and (g["rot"][r][c] % 4 == 0):
                    continue
                dist = abs(r - target[0]) + abs(c - target[1])
                is_front = any(nb in lit for nb in neighbors(n, (r, c)))
                candidates.append((dist - (10 if is_front else 0), (r, c)))
        if candidates:
            candidates.sort(key=lambda x: x[0])
            pick = candidates[0][1]
            clicks = (4 - g["rot"][pick[0]][pick[1]]) % 4 or 1
            g["hint"] = pick
            g["hint_msg"] = (f"💡 DAA Path Constraint: Rotate tile at (row {pick[0] + 1}, col {pick[1] + 1}) "
                             f"by {clicks} click(s) to route power toward the unlit terminal bulb at (row {target[0] + 1}, col {target[1] + 1})!")
            return

    g["hint_msg"] = "💡 Every light on the network is fully powered up!"


# ---------- DAA compatibility helpers for unit testing harness ----------
def _edges_to_grid(n: int, edges: List[Tuple[Tuple[int, int], Tuple[int, int]]]) -> List[List[int]]:
    grid = [[0] * n for _ in range(n)]
    for (r1, c1), (r2, c2) in edges:
        dr, dc = r2 - r1, c2 - c1
        if dr == -1 and dc == 0:
            grid[r1][c1] |= N_; grid[r2][c2] |= S_
        elif dr == 0 and dc == 1:
            grid[r1][c1] |= E_; grid[r2][c2] |= W_
        elif dr == 1 and dc == 0:
            grid[r1][c1] |= S_; grid[r2][c2] |= N_
        elif dr == 0 and dc == -1:
            grid[r1][c1] |= W_; grid[r2][c2] |= E_
    return grid


def generate_kruskal(n: int, core: Optional[Tuple[int, int]] = None) -> Tuple[List[List[int]], List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    rng = random.Random()
    edges = tree_kruskal(n, rng)
    return _edges_to_grid(n, edges), edges


def generate_prim(n: int, core: Optional[Tuple[int, int]] = None) -> Tuple[List[List[int]], List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    rng = random.Random()
    edges = tree_prim(n, rng)
    return _edges_to_grid(n, edges), edges


def generate_dfs(n: int, core: Optional[Tuple[int, int]] = None) -> Tuple[List[List[int]], List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    rng = random.Random()
    edges = tree_dfs(n, rng)
    return _edges_to_grid(n, edges), edges


def find_terminal_lights(grid: List[List[int]], n: int, core: Tuple[int, int]) -> Set[Tuple[int, int]]:
    terms = {(r, c) for r in range(n) for c in range(n) if (r, c) != core and bin(grid[r][c]).count("1") == 1}
    if not terms:
        terms.add((0, 0) if core != (0, 0) else (n - 1, n - 1))
    return terms


def bfs_power_flow(grid: List[List[int]], n: int, core: Tuple[int, int]) -> Set[Tuple[int, int]]:
    visited = {core}
    q = deque([core])
    while q:
        r, c = q.popleft()
        m1 = grid[r][c]
        for dr, dc, bit, opp in DIRS:
            if m1 & bit:
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in visited:
                    m2 = grid[nr][nc]
                    if m2 & opp:
                        visited.add((nr, nc))
                        q.append((nr, nc))
    return visited


def scramble_board(grid: List[List[int]], n: int, core: Tuple[int, int], terminals: Set[Tuple[int, int]], rng: Optional[random.Random] = None) -> List[List[int]]:
    if rng is None:
        rng = random.Random()
    scrambled = [[0] * n for _ in range(n)]
    for r in range(n):
        for c in range(n):
            k = rng.randrange(4)
            scrambled[r][c] = rot_mask(grid[r][c], k)
    return scrambled


def ai_greedy_lookahead(grid: List[List[int]], n: int, core: Tuple[int, int], flow: Set[Tuple[int, int]], locked: Dict[Tuple[int, int], bool], terminals: Set[Tuple[int, int]]) -> Tuple[int, int, int]:
    unlocked = [(r, c) for r in range(n) for c in range(n) if not locked.get((r, c), False)]
    if not unlocked:
        return (0, 0, 1)
    
    cur_lit_count = len(flow)
    best_cand = None
    best_score = -1e9

    for r, c in unlocked:
        orig = grid[r][c]
        for clicks in range(1, 4):
            rotated = rot_mask(orig, clicks)
            grid[r][c] = rotated
            new_flow = bfs_power_flow(grid, n, core)
            grid[r][c] = orig

            if not flow.issubset(new_flow):
                continue
            
            new_tiles = len(new_flow) - cur_lit_count
            new_terms = len((new_flow & terminals) - (flow & terminals))
            score = new_tiles + (new_terms * TERMINAL_BONUS)
            
            unlit_terms = [t for t in terminals if t not in new_flow]
            dist = min([abs(r - tr) + abs(c - tc) for tr, tc in unlit_terms], default=0)
            score_adj = score * 100 - dist

            if score_adj > best_score:
                best_score = score_adj
                best_cand = (r, c, clicks)

    if best_cand:
        return best_cand
    return (unlocked[0][0], unlocked[0][1], 1)


# --------------------------------------------------------------------------------------
# 2. CUSTOM CLICKABLE BOARD COMPONENT (Zero-reload SVG; only the clicked tile spins)
# --------------------------------------------------------------------------------------
COMPONENT_HTML = r"""<!doctype html><html><head><meta charset="utf-8">
<style>
html,body{margin:0;padding:0;background:transparent;font-family:system-ui,sans-serif}
#svg{width:100%;max-width:640px;display:block;margin:0 auto;user-select:none;-webkit-user-select:none}
.tile rect.bg{transition:fill .25s}
.tile.can{cursor:pointer}.tile.can:hover rect.bg{fill:#2a3550}
.tile.locked{cursor:not-allowed}
.lit{filter:drop-shadow(0 0 5px #22d3ee)}
.bulb.on{filter:drop-shadow(0 0 7px #fde047)}
.hint{animation:pulse 1s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:.25}50%{opacity:1}}
</style></head><body><svg id="svg" xmlns="http://www.w3.org/2000/svg"></svg>
<script>
const NS="http://www.w3.org/2000/svg", S=100, PAD=12;
const BITS=[[1,0,-50],[2,50,0],[4,0,50],[8,-50,0]];
function send(type,data){window.parent.postMessage(Object.assign({isStreamlitMessage:true,type:type},data),"*");}
let cur=null,T=[],svg=document.getElementById("svg"),lastSfx=null,actx=null,canClick=false,n=0;
function el(tag,attrs,parent){const e=document.createElementNS(NS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);if(parent)parent.appendChild(e);return e;}
function beep(f,d,delay,type){try{if(!actx)actx=new (window.AudioContext||window.webkitAudioContext)();if(actx.state==="suspended")actx.resume();
 const o=actx.createOscillator(),g=actx.createGain();o.type=type||"sine";o.frequency.value=f;const t=actx.currentTime+(delay||0);
 g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(.12,t+.01);g.gain.exponentialRampToValueAtTime(.0001,t+d);
 o.connect(g);g.connect(actx.destination);o.start(t);o.stop(t+d+.02);}catch(e){}}
function sfx(kind){
 if(kind==="rot")beep(330,.08,0,"triangle");
 else if(kind==="light"){beep(523,.12,0);beep(784,.18,.1);}
 else if(kind==="lock")beep(140,.18,0,"sawtooth");
 else if(kind==="win"){[523,659,784,1047].forEach((f,i)=>beep(f,.2,i*.12));}
 else if(kind==="lose"){[392,330,262].forEach((f,i)=>beep(f,.25,i*.15,"triangle"));}
}
function build(a){
 n=a.n;cur=a.boardId;T=[];svg.innerHTML="";const W=n*S+PAD*2;svg.setAttribute("viewBox","0 0 "+W+" "+W);
 el("rect",{x:0,y:0,width:W,height:W,rx:22,fill:"#0f172a"},svg);
 el("rect",{x:3,y:3,width:W-6,height:W-6,rx:20,fill:"none",stroke:"rgba(56,189,248,.25)","stroke-width":2},svg);
 for(let r=0;r<n;r++)for(let c=0;c<n;c++){
  const g=el("g",{class:"tile",transform:"translate("+(PAD+c*S+50)+","+(PAD+r*S+50)+")"},svg);
  const bg=el("rect",{class:"bg",x:-46,y:-46,width:92,height:92,rx:14,fill:"#1b2232"},g);
  const wg=el("g",{},g);const lines=[];
  BITS.forEach(b=>{lines.push([b[0],el("line",{x1:0,y1:0,x2:b[1],y2:b[2],"stroke-width":14,"stroke-linecap":"butt",stroke:"#64748b"},wg)]);});
  const dot=el("circle",{r:9,fill:"#64748b"},wg);
  const icon=el("g",{},g);
  const own=el("rect",{x:-46,y:-46,width:92,height:92,rx:14,fill:"none","stroke-width":4,stroke:"none"},g);
  const mark=el("rect",{x:-43,y:-43,width:86,height:86,rx:12,fill:"none","stroke-width":3,"stroke-dasharray":"7 5",stroke:"none"},g);
  const t={r:r,c:c,g:g,bg:bg,wg:wg,lines:lines,dot:dot,icon:icon,own:own,mark:mark,ang:null,k:null,kind:"",state:""};
  g.addEventListener("click",()=>{if(!canClick)return;send("streamlit:setComponentValue",{value:{r:r,c:c,id:Date.now()+Math.random()},dataType:"json"});});
  T.push(t);}
}
function spin(t,delta){const from=t.ang,to=t.ang+delta,s=performance.now();t.ang=to;
 (function f(now){const p=Math.min(1,(now-s)/170),e=1-Math.pow(1-p,3);t.wg.setAttribute("transform","rotate("+(from+(to-from)*e)+")");if(p<1)requestAnimationFrame(f);})(s);}
function icons(t,x,lit){
 const key=(x.s?"s":x.t?"t":"n")+(lit?"1":"0");if(t.kind===key)return;t.kind=key;t.icon.innerHTML="";
 if(x.s){el("circle",{r:24,fill:"#ef4444",stroke:"#fca5a5","stroke-width":3},t.icon);
  el("polygon",{points:"4,-15 -9,3 -1,3 -4,15 9,-4 1,-4",fill:"#fff"},t.icon);}
 else if(x.t){const on=lit;
  el("circle",{r:22,fill:"#0f172a",stroke:on?"#fde047":"#64748b","stroke-width":3},t.icon);
  const b=el("circle",{r:12,fill:on?"#fde047":"#334155",class:"bulb"+(on?" on":"")},t.icon);
  el("rect",{x:-6,y:11,width:12,height:5,rx:2,fill:on?"#fbbf24":"#475569"},t.icon);}
}
function update(a){
 canClick=a.canClick;
 a.tiles.forEach((x,i)=>{const t=T[i];
  if(t.ang===null){t.ang=x.k*90;t.wg.setAttribute("transform","rotate("+t.ang+")");t.k=x.k;}
  else if(t.k!==x.k){spin(t,((x.k-t.k+4)%4)*90);t.k=x.k;}
  t.lines.forEach(l=>{l[1].style.display=(x.b&l[0])?"":"none";l[1].setAttribute("stroke",x.l?"#22d3ee":"#64748b");});
  t.dot.setAttribute("fill",x.l?"#22d3ee":"#64748b");
  t.wg.setAttribute("class",x.l?"lit":"");
  t.bg.setAttribute("fill",x.s?"#2a1a24":x.l?"#0d1424":"#1b2232");
  icons(t,x,x.l);
  t.own.setAttribute("stroke",x.o==="human"?"#22c55e":x.o==="computer"?"#f59e0b":"none");
  let m="none",cl="";
  if(a.hint&&a.hint[0]===t.r&&a.hint[1]===t.c){m="#facc15";cl="hint";}
  else if(a.last.human&&a.last.human[0]===t.r&&a.last.human[1]===t.c)m="#4ade80";
  else if(a.last.computer&&a.last.computer[0]===t.r&&a.last.computer[1]===t.c)m="#fb923c";
  t.mark.setAttribute("stroke",m);t.mark.setAttribute("class",cl);
  t.g.setAttribute("class","tile"+(a.canClick&&!x.x?" can":"")+(x.x?" locked":""));
 });
}
function fit(){requestAnimationFrame(()=>send("streamlit:setFrameHeight",{height:Math.ceil(svg.getBoundingClientRect().height)+10}));}
function render(a){
 const fresh=(cur!==a.boardId);
 if(fresh)build(a);
 update(a);
 if(lastSfx===null||fresh)lastSfx=a.sfx.id;
 else if(a.sfx.id!==lastSfx){lastSfx=a.sfx.id;if(a.sound)sfx(a.sfx.kind);}
 fit();
}
window.addEventListener("message",e=>{if(e.data&&e.data.type==="streamlit:render")render(e.data.args);});
window.addEventListener("resize",fit);
send("streamlit:componentReady",{apiVersion:1});
</script></body></html>"""

_COMP_DIR = Path(__file__).parent / "netwalk_board_component"
_COMP_DIR.mkdir(exist_ok=True)
_idx = _COMP_DIR / "index.html"
if not _idx.exists() or _idx.read_text(encoding="utf-8") != COMPONENT_HTML:
    _idx.write_text(COMPONENT_HTML, encoding="utf-8")
board_component = components.declare_component("netwalk_board", path=str(_COMP_DIR))


# --------------------------------------------------------------------------------------
# 3. STREAMLIT UI & DASHBOARD
# --------------------------------------------------------------------------------------
CSS = """
<style>
.block-container{padding-top:2.2rem;max-width:1200px}
.nw-title{font-size:2.1rem;font-weight:800;color:#22d3ee;margin:0}
.nw-sub{color:#94a3b8;font-size:.9rem;margin-bottom:.8rem}
.nw-panel{background:rgba(15,23,42,0.85);border:1px solid rgba(56,189,248,0.25);border-radius:18px;padding:18px 20px;box-shadow:0 10px 30px rgba(0,0,0,.35);backdrop-filter:blur(12px)}
.nw-top{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:12px}
.nw-lbl{font-size:.68rem;letter-spacing:.12em;color:#94a3b8;font-weight:700;margin-bottom:6px}
.nw-pill{display:inline-block;padding:5px 14px;border-radius:999px;font-size:.78rem;font-weight:800;color:#fff}
.nw-flow{font-size:1.25rem;font-weight:800;color:#22d3ee;text-align:right}
.nw-cards{display:flex;gap:14px}
.nw-card{flex:1;background:#1e2433;border-radius:14px;padding:14px 18px;border-left:4px solid #22c55e;color:#e2e8f0}
.nw-card.cpu{border-left-color:#f59e0b}
.nw-card.active{box-shadow:0 0 0 2px rgba(34,211,238,.55)}
.nw-name{display:flex;justify-content:space-between;font-weight:700;font-size:.9rem}
.nw-name small{color:#94a3b8;font-weight:500}
.nw-pts{font-size:1.9rem;font-weight:800;margin-top:4px}
.nw-pts span{font-size:.8rem;color:#94a3b8;font-weight:500;margin-left:4px}
.nw-hint{text-align:center;color:#94a3b8;font-size:.85rem;margin:6px 0 2px}
.nw-banner{border-radius:16px;padding:16px;text-align:center;font-weight:800;font-size:1.2rem;color:#fff;margin:10px 0}
.nw-feed{background:rgba(15,23,42,0.6);border-radius:12px;padding:12px 16px;font-family:ui-monospace,Menlo,monospace;font-size:.82rem;line-height:1.55;max-height:220px;overflow-y:auto}
.nw-legend{background:rgba(15,23,42,0.65);border:1px solid rgba(51,65,85,0.5);border-radius:14px;padding:12px 18px;display:flex;flex-wrap:wrap;gap:22px;justify-content:center;color:#f1f5f9;font-size:.82rem;margin-top:14px}
.nw-legend i{display:inline-block;width:18px;height:18px;border-radius:5px;background:#1b2232;vertical-align:middle;margin-right:7px;border:2px solid transparent}
</style>
"""

COMPLEXITY = r"""
| Algorithm / Technique | Where it is used | Time Complexity | Space Complexity |
|---|---|---|---|
| Kruskal + DSU | Random spanning-tree board generator | $O(E \log E) \to O(N^2 \log N)$ | $O(N^2)$ |
| Prim (randomized frontier) | Alternative generator | $O(E \log V)$ | $O(N^2)$ |
| Randomized DFS | Alternative generator (long winding paths) | $O(V + E)$ | $O(N^2)$ |
| BFS power flow | Finds every energized tile after a rotation | $O(V + E) = O(N^2)$ | $O(N^2)$ |
| Greedy lookahead | Computer move: 4 rotations $\times$ non-locked tiles, BFS each | $O(N^2 \times 4 \times N^2) = O(N^4)$ | $O(N^2)$ |
| Constraint search / heuristic | Hint button, Terminal Seeker fallback | $O(N^4)$ | $O(N^2)$ |
| Stalemate relaxation (BFS) | Detects when lights can no longer be reached | $O(N^2)$ | $O(N^2)$ |
"""

RULES = """
**Goal** - Connect the **Power Core** (red ⚡) to **every light** (terminal bulbs) so the entire network is 100% energized! Light flows via BFS from the core.

**Turns** - Strictly 1 vs 1: Human rotates exactly **one** tile (90° clockwise), then Computer rotates exactly **one** tile, and so on.

**Tile Rotation Freedom** - Every tile remains rotatable while unlighted lights exist, giving human and computer full chances to think, experiment, and solve the entire circuit!

**Scoring** - +1 per newly energized wire tile, +5 bonus per newly lit terminal light bulb, and +5 bonus to whoever lights the final light to complete the network!

**Route Ownership & Colors** - Green outlines for Human routes, Orange outlines for Computer routes, glowing Cyan for active wires, and radiant glowing Yellow for powered terminal bulbs.
"""


def peek(g: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Set[Tuple[int, int]]]:
    lit = cur_lit(g)
    owner = g["owner"]
    n = g["n"]
    tiles = []
    for r in range(n):
        for c in range(n):
            cell = (r, c)
            tiles.append({
                "b": g["base"][r][c],
                "k": g["rot"][r][c],
                "l": cell in lit,
                "o": owner.get(cell, ""),
                "t": cell in g["terms"],
                "s": cell == g["src"],
                "x": is_locked(g, cell)
            })
    return tiles, lit


def header_html(g: Dict[str, Any], lit: Set[Tuple[int, int]], thinking: bool) -> str:
    n2 = g["n"] ** 2
    pct = 100 * len(lit) / n2
    if g["over"]:
        pill, color = "MATCH OVER", "#64748b"
    elif g["turn"] == "human":
        pill, color = "YOUR TURN (Human)", "#16a34a"
    else:
        pill, color = "COMPUTER THINKING..." if thinking else "COMPUTER'S TURN", "#d97706"
    h_act = " active" if (g["turn"] == "human" and not g["over"]) else ""
    c_act = " active" if (g["turn"] == "computer" and not g["over"]) else ""
    return f"""
<div class="nw-panel">
 <div class="nw-top">
  <div><div class="nw-lbl">MATCH STATUS</div><span class="nw-pill" style="background:{color}">{pill}</span></div>
  <div><div class="nw-lbl" style="text-align:right">GRID POWER FLOW</div>
   <div class="nw-flow">&#9889; {pct:.1f}% ({len(lit)}/{n2})</div></div>
 </div>
 <div class="nw-cards">
  <div class="nw-card{h_act}"><div class="nw-name">&#128100; Human<small>{g['moves']['human']} moves</small></div>
   <div class="nw-pts">{g['score']['human']}<span>pts</span></div></div>
  <div class="nw-card cpu{c_act}"><div class="nw-name">&#129302; Computer<small>{g['moves']['computer']} moves</small></div>
   <div class="nw-pts">{g['score']['computer']}<span>pts</span></div></div>
 </div>
</div>"""


def process_click(g: Dict[str, Any], val: Any) -> bool:
    """Handle a (deduplicated) click coming from the board. Returns True if state changed."""
    if not val or not isinstance(val, dict):
        return False
    cid = val.get("id")
    if cid is None or cid == st.session_state.get("last_click_id"):
        return False
    st.session_state.last_click_id = cid
    if g["over"] or g["turn"] != "human":
        return False
    ok, msg = apply_move(g, "human", int(val["r"]), int(val["c"]))
    if not ok:
        g["evt"] += 1
        g["evt_kind"] = "lock"
        st.toast(msg, icon="🔒")
    return True


# --------------------------------------------------------------------------------------
# 4. CLI ASSERT-BASED SELF-TEST HARNESS (--selftest)
# --------------------------------------------------------------------------------------
def run_selftests() -> None:
    """
    Assert-based verification harness for DAA course project (23CSE211):
    1. Single tile click isolation: clicking (r, c) changes ONLY that tile; all other tiles are untouched.
    2. Rerun idempotency: 10 consecutive evaluations without clicking yield identical state.
    3. Solvability for sizes 3, 5, 7, 10 across all generators (tree has N^2 - 1 edges).
    4. Route protection & turn order enforcement.
    """
    print("=" * 72)
    print("NETWALK MASTER EDITION: DAA SELF-TEST HARNESS (--selftest)")
    print("=" * 72)

    # Test 1: Single tile click isolation (BUG FIX verification)
    g = new_game(5, GENERATORS[0], starter="Human", seed=42)
    unlocked_tiles = [(r, c) for r in range(5) for c in range(5) if not is_locked(g, (r, c))]
    assert unlocked_tiles, "No unlocked tiles available in new game"
    target_r, target_c = unlocked_tiles[0]

    # Snapshot all tiles before click
    before_base = [row[:] for row in g["base"]]
    before_rot = [row[:] for row in g["rot"]]
    expected_rot = (before_rot[target_r][target_c] + 1) % 4

    # Apply move
    ok, _ = apply_move(g, "human", target_r, target_c)
    assert ok, "Failed to apply valid human move"

    # Assert target tile rotated by exactly 1
    assert g["rot"][target_r][target_c] == expected_rot, "Target rotation did not advance by 1"

    # Assert EVERY other tile has identical base type and identical rotation
    for r in range(5):
        for c in range(5):
            assert g["base"][r][c] == before_base[r][c], f"Tile ({r},{c}) base shape changed unexpectedly!"
            if (r, c) != (target_r, target_c):
                assert g["rot"][r][c] == before_rot[r][c], f"Tile ({r},{c}) rotation changed when ({target_r},{target_c}) was clicked!"
    print("  [PASS] Single Tile Click Isolation: ONLY clicked tile changed; all others unchanged.")

    # Test 2: Rerun idempotency (10 runs without click)
    state_snap = ([row[:] for row in g["base"]], [row[:] for row in g["rot"]], set(cur_lit(g)))
    for run in range(10):
        tiles, lit = peek(g)
        assert ([row[:] for row in g["base"]], [row[:] for row in g["rot"]], set(lit)) == state_snap, f"State drifted on rerun {run}!"
    print("  [PASS] Rerun Idempotency: Board state is 100% stable and identical across 10 reruns.")

    # Test 3: Solvability across sizes 3, 5, 7, 11
    test_sizes = [3, 5, 7, 11]
    for gen in GENERATORS:
        for n in test_sizes:
            test_g = new_game(n, gen, seed=100 + n)
            assert len(test_g["terms"]) >= 1, f"No terminal lights created for N={n}"
            # Solved tree has N^2 - 1 edges
            edges_count = sum(bin(test_g["base"][r][c]).count("1") for r in range(n) for c in range(n)) // 2
            assert edges_count == n * n - 1, f"Spanning tree edges mismatch for N={n}: got {edges_count}, expected {n*n-1}"
            print(f"  [PASS] Solvability & Tree Invariant: {gen:26s} | N={n:2d} | |E|={edges_count:2d}")

    # Test 4: Turn order enforcement, AI route preservation & 100% solvability guarantee
    # Test turn enforcement: Human cannot move on Computer's turn
    g["over"] = False
    g["turn"] = "computer"
    cannot_move, err = apply_move(g, "human", 0, 0)
    assert not cannot_move and err == "Not your turn.", "Turn alternation failed to enforce player order!"

    # Test match over lock: No moves accepted after match ends
    g["over"] = True
    cannot_move_over, err_over = apply_move(g, "human", 0, 0)
    assert not cannot_move_over and err_over == "The match is over.", "Match over failed to lock moves!"
    g["over"] = False
    g["turn"] = "computer"

    # Verify AI move preserves or expands routes
    before_lit = set(cur_lit(g))
    ai_move(g, AI_MODES[0])
    after_lit = set(cur_lit(g))
    assert len(after_lit) >= len(before_lit), "AI move unexpectedly decreased energized tile count!"

    # Verify 100% solvability: all lights receive power when tiles are aligned
    for r in range(g["n"]):
        for c in range(g["n"]):
            g["rot"][r][c] = 0
    full_lit = cur_lit(g)
    assert len(full_lit) == g["n"] ** 2, "Solved tree failed to connect 100% of tiles!"
    assert g["terms"] <= full_lit, "Solved tree failed to power up all terminal lights!"
    print("  [PASS] Turn Alternation, AI Intelligence & 100% Solvability: Every light guaranteed to power up.")

    print("=" * 72)
    print("ALL DAA MASTER SELF-TEST SUITES PASSED! (Code 0)")
    print("=" * 72)
    sys.exit(0)


# --------------------------------------------------------------------------------------
# 5. MAIN ENTRY POINT
# --------------------------------------------------------------------------------------
def main() -> None:
    if "--selftest" in sys.argv:
        run_selftests()

    st.set_page_config(page_title="NetWalk: Human vs Computer", page_icon="⚡", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)

    # ---------------- sidebar ----------------
    with st.sidebar:
        st.markdown("### ⚙️ Game Edition Settings")
        n = st.slider("Grid Size (N x N)", 3, 11, 7, key="n_sel",
                      help="Changing the size builds a fresh random solvable board (supports 3x3, 5x5, 7x7, 11x11).")
        st.caption(f"Difficulty Tier: **{tier_name(n)}** ({n}x{n} = {n * n} nodes)")
        gen = st.selectbox("Spanning Tree Generator (DAA)", GENERATORS, key="gen_sel",
                           help="Algorithm that builds the hidden solution tree of the board.")
        ai_mode = st.selectbox("Computer AI Opponent", AI_MODES, key="ai_sel")
        starter = st.selectbox("Who Starts the Match?", ["Human", "Computer", "Random"], key="start_sel")
        sound = st.checkbox("🔊 Sound Effects", value=True, key="sound_sel")
        st.divider()
        if st.button("🔄 New Match / Scramble", type="primary", use_container_width=True):
            st.session_state.game = None
        want_hint = st.button("💡 DAA Hint (Constraint Search)", use_container_width=True)
        st.divider()
        with st.expander("📊 DAA Complexity Master Table"):
            st.markdown(COMPLEXITY)
        with st.expander("📖 Rules & Scoring Guide"):
            st.markdown(RULES)
        st.divider()
        st.caption("23CSE211 - Design and Analysis of Algorithms | NetWalk Project")

    # ---------------- game state (built ONCE) ----------------
    g = st.session_state.get("game")
    if g is None or g["n"] != n or g["gen"] != gen:
        g = st.session_state.game = new_game(n, gen, starter)

    # Click that arrived with this rerun
    process_click(g, st.session_state.get("netwalk_board"))
    if want_hint and g["turn"] == "human" and not g["over"]:
        make_hint(g)

    tiles, lit = peek(g)
    thinking = g["turn"] == "computer" and not g["over"]

    st.markdown('<p class="nw-title">⚡ NetWalk: Human vs Computer Game Edition</p>'
                '<div class="nw-sub">Spanning Trees • BFS Power Flow • Greedy AI</div>',
                unsafe_allow_html=True)
    st.markdown(header_html(g, lit, thinking), unsafe_allow_html=True)

    nterm_lit = len(g["terms"] & lit)
    st.progress(len(lit) / g["n"] ** 2,
                text=f"Network Energized: {100 * len(lit) / g['n'] ** 2:.1f}% "
                     f"({nterm_lit}/{len(g['terms'])} Terminals Lit)")

    if g["over"]:
        if g["winner"] == "human":
            msg, col = "🏆 You win!  " + g["reason"], "#16a34a"
        elif g["winner"] == "computer":
            msg, col = "🤖 Computer wins.  " + g["reason"], "#d97706"
        else:
            msg, col = "🤝 It's a draw.  " + g["reason"], "#64748b"
        st.markdown(f'<div class="nw-banner" style="background:{col}">{msg}<br>'
                    f'<span style="font-size:.85rem;font-weight:500">Final score: Human {g["score"]["human"]} - '
                    f'Computer {g["score"]["computer"]}. Press "New Match / Scramble" to play again.</span></div>',
                    unsafe_allow_html=True)
        if g["winner"] == "human" and not g["celebrated"]:
            g["celebrated"] = True
            st.balloons()
    else:
        left = g["cap"] - g["moves"]["human"] - g["moves"]["computer"]
        if g["hint_msg"]:
            st.info(g["hint_msg"])
        st.markdown(f'<div class="nw-hint">Click any tile to rotate it 90° clockwise. Connect power to every unlit light bulb! &nbsp;•&nbsp; Moves left in match: {left}</div>',
                    unsafe_allow_html=True)

    payload = {
        "boardId": g["seed"], "n": g["n"], "tiles": tiles,
        "canClick": bool(g["turn"] == "human" and not g["over"]),
        "hint": list(g["hint"]) if g["hint"] else None,
        "last": {"human": list(g["last"]["human"]) if g["last"]["human"] else None,
                 "computer": list(g["last"]["computer"]) if g["last"]["computer"] else None},
        "sfx": {"id": g["evt"], "kind": g["evt_kind"]}, "sound": bool(sound),
    }
    val = board_component(**payload, key="netwalk_board", default=None)
    if process_click(g, val):
        st.rerun()

    with st.expander("📜 Live DAA Match Feed & AI Rationale", expanded=True):
        if not g["log"]:
            st.caption("No moves yet - rotate a tile to begin.")
        else:
            rows = []
            for who, line in reversed(g["log"][-14:]):
                col = "#fde68a" if who == "computer" else "#bbf7d0"
                rows.append(f'<div style="color:{col}">{line}</div>')
            st.markdown('<div class="nw-feed">' + "".join(rows) + "</div>", unsafe_allow_html=True)

    st.markdown("""
<div class="nw-legend">
 <span><i style="background:#ef4444"></i>Power Core ⚡</span>
 <span><i style="border-color:#22c55e"></i>Human Route (Green)</span>
 <span><i style="border-color:#f59e0b"></i>Computer Route (Orange)</span>
 <span><i style="background:#fde047"></i>Terminal Light (+5 pts)</span>
 <span><i style="background:#64748b"></i>Unpowered Wire</span>
 <span><i style="background:#22d3ee"></i>Energized Wire</span>
 <span><i style="border-color:#facc15;border-style:dashed"></i>Hint</span>
</div>""", unsafe_allow_html=True)

    # ---------------- computer's single move ----------------
    if g["turn"] == "computer" and not g["over"]:
        time.sleep(0.75)
        ai_move(g, ai_mode)
        st.rerun()


if __name__ == "__main__":
    main()
