# NetWalk — Graph-Theory Puzzle Game (Human vs Computer)

An interactive NetWalk puzzle game built for **Design and Analysis of Algorithms (23CSE211)** demonstrating spanning-tree generation (DFS, Kruskal + DSU, Prim), BFS power-flow propagation, DFS cycle detection, and heuristic AI opponents.

**Links:** [Source Code](https://github.com/hemu1196/netwalk-puzzle-game) · [Streamlit URL *(verify public/wake status)*](https://netwalk-puzzle-game-88ztjtmeungsuvy6n4f9fc.streamlit.app/)

---

## Overview

Each $N \times N$ board is modeled as an undirected graph $G = (V, E)$ rooted at the central power core. A solved board forms a spanning tree containing all $|V| = N^2$ tiles with $|E| = N^2 - 1$ active edges and zero cycles. The project includes both a Streamlit web interface (custom interactive board component supporting 3×3, 5×5, 7×7, and 11×11 grids) and a desktop Tkinter GUI (`DAA_R1.py`).

## Implemented Algorithms

| Algorithm | Module | Time Complexity | Space Complexity | Role |
|---|---|---|---|---|
| Randomized DFS (Recursive Backtracker) | `core/generators.py` | `O(V + E)` | `O(V)` | Winding spanning-tree generator |
| Kruskal's Algorithm + DSU (Rank & Path Compression) | `core/generators.py`, `core/graph.py` | `O(E log E)` | `O(V + E)` | Acyclic MST generator |
| Prim's Algorithm (Min-Heap) | `core/generators.py` | `O(E log V)` | `O(V + E)` | Radial spanning-tree generator |
| Breadth-First Search (BFS) | `core/algorithms.py` | `O(V + E)` | `O(V)` | Power propagation & hop distance |
| Cycle Detection (DFS) | `core/algorithms.py` | `O(V + E)` | `O(V)` | Detects closed feedback loops |
| Greedy Degree AI | `core/ai_agents.py` | `O(V log V)` | `O(V)` | Rotates highest-degree misaligned tile |
| Greedy BFS Lookahead AI | `core/ai_agents.py` | `O(V(V + E))` | `O(V)` | Picks 1-move maximizing newly powered tiles |
| Constraint / Backtracking Solver | `core/ai_agents.py` | `O(4^V)` worst case | `O(V)` | Orientation alignment & hint support |

## Game Modes

- **Human vs Computer (Turn-Based):** Alternating turns with route protection ownership, terminal light scoring, and AI decision rationale.
- **Human vs Computer (Parallel Race):** Side-by-side boards initialized with identical scrambles.
- **Solo & DAA Analytics Lab:** BFS hop-distance heatmap, spanning-tree generator timing comparison, and constraint-based hint system.

## Screenshot

![NetWalk Streamlit game interface](docs/screenshots/netwalk-live.png)
*Live Streamlit interface showing the interactive cable board and analytics panel.*

## Project Structure

```text
netwalk-puzzle-game/
├── app.py                      # Streamlit web application
├── streamlit_app.py            # Streamlit Community Cloud entrypoint
├── DAA_R1.py                   # Desktop Tkinter GUI
├── core/                       # Graph model, DSU, generators, BFS/DFS, AI, engine
├── ui/                         # SVG cable components & DAA analytics dashboard
├── netwalk_board_component/    # Custom interactive board component
├── tests/test_netwalk.py       # Unit tests for graph logic & AI
└── requirements.txt
```

## Getting Started

```bash
git clone https://github.com/hemu1196/netwalk-puzzle-game.git
cd netwalk-puzzle-game
pip install -r requirements.txt
streamlit run app.py
```

For the desktop Tkinter version:
```bash
python3 DAA_R1.py
```

## Testing

Run pytest from the repository root with `PYTHONPATH=.` so Python resolves the `app` module:
```bash
PYTHONPATH=. pytest tests/test_netwalk.py -q
```
**Verified audit result (Dec 22, 2026):** `3 passed, 12 subtests passed in 0.26s`.  
*(Running bare `pytest` without `PYTHONPATH=.` raises `ModuleNotFoundError: No module named 'app'`.)*

## Known Limitations

- The hosted Streamlit Community Cloud URL returned HTTP `303` redirecting to Streamlit login during the December 2026 audit (sleeping or access-restricted).
- No `pytest.ini` / `pyproject.toml` is included to configure `pythonpath = .` automatically.
- No GitHub Actions CI workflow is currently configured.

## Author

**Hemachandra Pinjala** ([@hemu1196](https://github.com/hemu1196))

## License

No license file is currently included in this repository. *(A previous MIT badge was removed because no `LICENSE` file exists.)*
