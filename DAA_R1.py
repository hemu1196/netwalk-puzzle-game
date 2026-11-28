"""
# ============================================================
# NETWALK – Human vs Computer GAME (DAA Project)
# Course: 23CSE211 - Design and Analysis of Algorithms
# Group No: 05
# Desktop Tkinter Graphical User Interface
# ============================================================
"""

import tkinter as tk
from tkinter import messagebox, ttk
import random
from collections import deque
import copy
import sys
import os

# Add repo root to path for core imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from core.constants import DIRS, OPPOSITE, ROTATE_CW, ROTATE_CCW
    from core.graph import NetGraph, Tile
    from core.generators import generate_spanning_tree, GenerationAlgorithm
    from core.algorithms import compute_power_flow, get_network_statistics
    from core.ai_agents import GreedyDegreeAgent, GreedyBFSReachAgent, BacktrackingOptimalAgent
    from core.game_engine import NetwalkGame, GameDifficulty
    CORE_AVAILABLE = True
except ImportError:
    CORE_AVAILABLE = False


# GRAPH CONSTANTS (FALLBACK)
# ============================================================
DIRS = {'N': (-1, 0), 'E': (0, 1), 'S': (1, 0), 'W': (0, -1)}
OPPOSITE = {'N': 'S', 'E': 'W', 'S': 'N', 'W': 'E'}
ROTATE_MAP = {'N': 'E', 'E': 'S', 'S': 'W', 'W': 'N'}

def rotate_set(connections):
    return {ROTATE_MAP[d] for d in connections}


# TILE CLASS (GRAPH VERTEX)
# ============================================================
class PuzzleTile:
    def __init__(self, connections=None, is_power=False):
        self.connections = connections if connections else set()
        self.is_power = is_power

    def rotate_clockwise(self):
        self.connections = rotate_set(self.connections)


# GAME LOGIC CLASS (DAA: DFS, BFS, GREEDY)
# ============================================================
class NetPuzzle:
    def __init__(self, size=5, generator_mode="DFS"):
        self.size = size
        self.generator_mode = generator_mode
        self.grid = [[PuzzleTile(is_power=(i == size//2 and j == size//2))
                      for j in range(size)] for i in range(size)]
        self.active = [[False]*size for _ in range(size)]
        self.distances = [[-1]*size for _ in range(size)]

        self._generate_solution()
        self.solution_state = [[copy.deepcopy(self.grid[i][j].connections)
                                for j in range(size)] for i in range(size)]
        self._shuffle_tiles()
        self._compute_active()

    def _generate_solution(self):
        """Generates valid spanning tree using DFS or Kruskal/Prim if core available."""
        if CORE_AVAILABLE and self.generator_mode in ["KRUSKAL", "PRIM"]:
            g = NetGraph(self.size)
            algo = GenerationAlgorithm.KRUSKAL if self.generator_mode == "KRUSKAL" else GenerationAlgorithm.PRIM
            generate_spanning_tree(g, algo)
            for r in range(self.size):
                for c in range(self.size):
                    self.grid[r][c].connections = set(g.grid[r][c].connections)
            return

        # DFS Backtracker Spanning Tree Generation
        n = self.size
        for row in self.grid:
            for tile in row:
                tile.connections.clear()

        visited = [[False]*n for _ in range(n)]
        cx = cy = n // 2
        visited[cx][cy] = True
        stack = [(cx, cy)]

        while stack:
            i, j = stack[-1]
            neighbors = []
            for d, (di, dj) in DIRS.items():
                ni, nj = i + di, j + dj
                if 0 <= ni < n and 0 <= nj < n and not visited[ni][nj]:
                    neighbors.append((d, ni, nj))

            if not neighbors:
                stack.pop()
            else:
                d, ni, nj = random.choice(neighbors)
                self.grid[i][j].connections.add(d)
                self.grid[ni][nj].connections.add(OPPOSITE[d])
                visited[ni][nj] = True
                stack.append((ni, nj))

    def _shuffle_tiles(self):
        for row in self.grid:
            for tile in row:
                if tile.is_power:
                    continue
                for _ in range(random.randint(1, 3)):
                    tile.rotate_clockwise()

    def _compute_active(self):
        """BFS Power Propagation O(V + E)"""
        n = self.size
        self.active = [[False]*n for _ in range(n)]
        self.distances = [[-1]*n for _ in range(n)]
        cx = cy = n // 2
        self.active[cx][cy] = True
        self.distances[cx][cy] = 0
        q = deque([(cx, cy)])

        while q:
            i, j = q.popleft()
            d_curr = self.distances[i][j]
            for d in self.grid[i][j].connections:
                ni, nj = i + DIRS[d][0], j + DIRS[d][1]
                if 0 <= ni < n and 0 <= nj < n:
                    if OPPOSITE[d] in self.grid[ni][nj].connections and not self.active[ni][nj]:
                        self.active[ni][nj] = True
                        self.distances[ni][nj] = d_curr + 1
                        q.append((ni, nj))

    def rotate_tile(self, i, j):
        if not self.grid[i][j].is_power:
            self.grid[i][j].rotate_clockwise()
            self._compute_active()

    def is_solved(self):
        return all(all(row) for row in self.active)

    def computer_move(self):
        """Computer uses Greedy Strategy prioritizing highest degree unaligned tiles."""
        tiles = []
        for i in range(self.size):
            for j in range(self.size):
                if not self.grid[i][j].is_power and self.grid[i][j].connections != self.solution_state[i][j]:
                    tiles.append((len(self.solution_state[i][j]), i, j))
        if not tiles:
            return
        tiles.sort(reverse=True)
        _, i, j = tiles[0]
        self.rotate_tile(i, j)


# UI - MAIN CONTROL
# ============================================================
class NetGameUI:
    def __init__(self, root):
        self.root = root
        self.cell = 70
        self.root.title("NETWALK – Human vs Computer (DAA)")
        self.root.configure(bg="#0f172a")

        self.current_frame = None
        self.show_menu()

    def clear_screen(self):
        if self.current_frame:
            self.current_frame.destroy()
        self.current_frame = tk.Frame(self.root, bg="#0f172a")
        self.current_frame.pack(fill="both", expand=True)

    def create_btn(self, parent, text, color, cmd):
        return tk.Button(
            parent, text=text, bg=color, fg="#0f172a",
            font=("Segoe UI", 12, "bold"), relief="flat",
            activebackground="#38bdf8", activeforeground="#0f172a",
            padx=20, pady=8, command=cmd, cursor="hand2"
        )

    def show_menu(self):
        self.clear_screen()

        # Title Header
        tk.Label(self.current_frame, text="N E T W A L K",
                 font=("Segoe UI", 44, "bold"), fg="#38bdf8", bg="#0f172a").pack(pady=(40, 5))

        tk.Label(self.current_frame, text="23CSE211 - Design and Analysis of Algorithms",
                 font=("Segoe UI", 13), fg="#94a3b8", bg="#0f172a").pack(pady=3)

        tk.Label(self.current_frame, text="Group No: 05 | Human vs Computer Match",
                 font=("Segoe UI", 11, "bold"), fg="#fbbf24", bg="#0f172a").pack(pady=4)

        # Config Panel
        params_frame = tk.Frame(self.current_frame, bg="#1e293b", pady=20, padx=30)
        params_frame.pack(pady=30)

        tk.Label(params_frame, text="Grid Size (N × N):",
                 font=("Segoe UI", 12, "bold"), fg="white", bg="#1e293b").grid(row=0, column=0, padx=10, pady=10)

        self.size_entry = tk.Entry(params_frame, width=6, font=("Segoe UI", 12, "bold"), justify="center")
        self.size_entry.insert(0, "5")
        self.size_entry.grid(row=0, column=1, padx=10, pady=10)

        tk.Label(params_frame, text="Spanning Tree Algo:",
                 font=("Segoe UI", 12, "bold"), fg="white", bg="#1e293b").grid(row=1, column=0, padx=10, pady=10)

        self.algo_var = tk.StringVar(value="KRUSKAL" if CORE_AVAILABLE else "DFS")
        algo_menu = ttk.Combobox(params_frame, textvariable=self.algo_var, values=["DFS", "KRUSKAL", "PRIM"], state="readonly", width=10)
        algo_menu.grid(row=1, column=1, padx=10, pady=10)

        # Buttons
        btn_frame = tk.Frame(self.current_frame, bg="#0f172a")
        btn_frame.pack(pady=20)

        self.create_btn(btn_frame, "PLAY GAME", "#00ffcc", self.on_play_click).pack(pady=8, fill="x")
        self.create_btn(btn_frame, "DAA COMPLEXITY", "#38bdf8", self.show_complexity).pack(pady=8, fill="x")
        self.create_btn(btn_frame, "RULES", "#fbbf24", self.show_rules).pack(pady=8, fill="x")

    def on_play_click(self):
        try:
            size = int(self.size_entry.get())
            if size < 3 or size > 15:
                messagebox.showerror("Error", "Grid size must be between 3 and 15")
                return
            self.size = size
            self.selected_algo = self.algo_var.get()
            self.cell = min(70, 600 // size)
            self.launch_game()
        except ValueError:
            messagebox.showerror("Error", "Invalid integer grid size")

    def launch_game(self):
        self.clear_screen()

        # Header Info Bar
        header = tk.Frame(self.current_frame, bg="#1e293b", pady=10, padx=20)
        header.pack(fill="x")

        tk.Button(header, text="← MENU", bg="#334155", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", command=self.show_menu).pack(side="left")

        tk.Label(header, text=f"NETWALK ({self.size}×{self.size}) - {self.selected_algo}",
                 font=("Segoe UI", 14, "bold"), fg="#38bdf8", bg="#1e293b").pack(side="left", padx=20)

        tk.Button(header, text="RESTART", bg="#10b981", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", command=self.launch_game).pack(side="right")

        # Canvas Area
        self.canvas_frame = tk.Frame(self.current_frame, bg="#0f172a")
        self.canvas_frame.pack(pady=15)

        self.canvas = tk.Canvas(
            self.canvas_frame,
            width=self.size * self.cell,
            height=self.size * self.cell,
            bg="#020617",
            highlightthickness=2,
            highlightbackground="#1e293b"
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.human_turn)

        # Status & Scores
        self.status_frame = tk.Frame(self.current_frame, bg="#0f172a")
        self.status_frame.pack(pady=10)

        self.status = tk.Label(self.status_frame, font=("Segoe UI", 14, "bold"),
                               fg="#38bdf8", bg="#0f172a", text="Turn: HUMAN")
        self.status.pack()

        # Game State
        self.game = NetPuzzle(self.size, generator_mode=self.selected_algo)
        self.turn = "Human"
        self.winner = None
        self.human_moves = 0
        self.computer_moves = 0
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        S = self.cell
        h = S // 2
        active_color = "#00f2fe"
        inactive_color = "#475569"

        for i in range(self.size):
            for j in range(self.size):
                x0, y0 = j * S, i * S
                x1, y1 = x0 + S, y0 + S

                # Tile cell
                self.canvas.create_rectangle(
                    x0 + 2, y0 + 2, x1 - 2, y1 - 2,
                    fill="#090d16", outline="#1e293b", width=1
                )

                tile = self.game.grid[i][j]
                cx, cy = x0 + h, y0 + h
                is_active = self.game.active[i][j]

                # Lines
                line_color = active_color if is_active else inactive_color
                for d in tile.connections:
                    if d == 'N': x2, y2 = cx, y0
                    elif d == 'S': x2, y2 = cx, y1
                    elif d == 'W': x2, y2 = x0, cy
                    else: x2, y2 = x1, cy

                    self.canvas.create_line(cx, cy, x2, y2, fill=line_color, width=5, capstyle=tk.ROUND)

                # Center Node
                if tile.is_power:
                    self.canvas.create_oval(cx - 10, cy - 10, cx + 10, cy + 10,
                                            fill="#ef4444", outline="#f59e0b", width=2)
                    self.canvas.create_text(cx, cy, text="⚡", fill="white", font=("Segoe UI", 10, "bold"))
                elif len(tile.connections) == 1:
                    color = active_color if is_active else "#2563eb"
                    self.canvas.create_rectangle(cx - 7, cy - 7, cx + 7, cy + 7,
                                                 fill=color, outline="")
                else:
                    color = active_color if is_active else inactive_color
                    self.canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5,
                                            fill=color, outline="")

        if self.game.is_solved():
            self.status.config(text=f"🎉 WINNER: {self.winner} (Solved in {self.human_moves + self.computer_moves} total turns!)", fg="#00ffcc")
        else:
            self.status.config(text=f"Turn: {self.turn.upper()} | Human Moves: {self.human_moves} | AI Moves: {self.computer_moves}", fg="#e5e7eb")

    def human_turn(self, event):
        if self.game.is_solved() or self.turn != "Human":
            return

        i, j = event.y // self.cell, event.x // self.cell
        if not (0 <= i < self.size and 0 <= j < self.size):
            return
        if self.game.grid[i][j].is_power:
            return

        self.game.rotate_tile(i, j)
        self.human_moves += 1

        if self.game.is_solved():
            self.winner = "HUMAN"
            self.draw()
            return

        self.turn = "Computer"
        self.draw()
        self.root.after(400, self.computer_turn)

    def computer_turn(self):
        if self.game.is_solved():
            return

        self.game.computer_move()
        self.computer_moves += 1

        if self.game.is_solved():
            self.winner = "COMPUTER"
            self.draw()
            return

        self.turn = "Human"
        self.draw()

    def show_complexity(self):
        text = """
============================================================
DAA COMPLEXITY ANALYSIS (Design & Analysis of Algorithms)
============================================================
1. Randomized DFS Spanning Tree:
   - Time: O(V + E) = O(N^2)
   - Space: O(V) stack & visited set
   
2. Kruskal's Algorithm + DSU:
   - Time: O(E log E) sorting + O(E * α(V)) union-find
   - Space: O(V + E)
   
3. Prim's Algorithm + Priority Queue:
   - Time: O(E log V)
   - Space: O(V + E)

4. BFS Power Propagation:
   - Time: O(V + E) queue wavefront traversal
   - Space: O(V) distance & queue tracking

5. Greedy Degree Computer Opponent:
   - Time: O(V log V) degree sorting
   - Space: O(V)
============================================================
        """
        messagebox.showinfo("DAA Algorithmic Complexity", text)

    def show_rules(self):
        rules = """
----- NETWALK – Rules & Regulations -----
1. Game board: N × N grid of vertices.
2. Center tile: Power source (cannot be rotated).
3. Connections: Directed toward N, E, S, W.
4. Rotation: Click to rotate tile 90° clockwise.
5. Matching: Power flows when opposite connections meet.
6. Propagation: Evaluated via BFS from the power core.
7. Turns: Human plays first, then Computer (Greedy AI).
8. Victory: First to achieve full graph reachability wins!
        """
        messagebox.showinfo("Rules", rules)


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("900x850")
    app = NetGameUI(root)
    root.mainloop()
