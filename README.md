# 🧩 NETWALK – Human vs Computer Puzzle Game (DSA & DAA Edition)

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg?logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-FF4B4B.svg?logo=streamlit&logoColor=white)](https://streamlit.io)
[![Course](https://img.shields.io/badge/Course-23CSE211%20DAA-0284c7.svg)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An interactive, algorithmically rigorous puzzle game built to demonstrate core principles of **Design and Analysis of Algorithms (DAA)**: **Graph Theory**, **Spanning Tree Generation (DFS, Kruskal's, Prim's)**, **Breadth-First Search (BFS) Power Flow Simulation**, and **Intelligent AI Opponent Strategies (Greedy Degree, BFS Lookahead, and Constraint Satisfaction Backtracking)**.

Available both as a modern cyber-themed **Streamlit Web Application** with glowing vector SVG cables and as a **Desktop Tkinter GUI**.

---

## 📌 Table of Contents
1. [Theoretical Graph Foundation](#-theoretical-graph-foundation)
2. [Key DAA Algorithms Implemented](#-key-daa-algorithms-implemented)
3. [Algorithmic Complexity Master Table](#-algorithmic-complexity-master-table)
4. [Game Modes & Features](#-game-modes--features)
5. [Architecture & Directory Structure](#-architecture--directory-structure)
6. [Getting Started & Installation](#-getting-started--installation)
7. [Running the Applications](#-running-the-applications)
8. [Testing & Verification](#-testing--verification)
9. [Academic Credits](#-academic-credits)

---

## 🔬 Theoretical Graph Foundation

Netwalk is modeled as an undirected, connected graph $G = (V, E)$:

- **Vertices ($V$)**: Each tile in the $N \times N$ matrix represents a vertex $v_{i,j} \in V$. Thus, $|V| = N^2$.
- **Edges ($E$)**: Half-edges emanate in directions $D \in \{\text{North}, \text{East}, \text{South}, \text{West}\}$. An active bidirectional electric edge exists between adjacent vertices $u = (r_1, c_1)$ and $v = (r_2, c_2)$ if and only if:
  $$d \in u.\text{connections} \quad \land \quad \text{OPPOSITE}(d) \in v.\text{connections}$$
- **Power Core**: The vertex at the coordinate center $(cx, cy) = (\lfloor N/2 \rfloor, \lfloor N/2 \rfloor)$ serves as the power source generator.
- **Spanning Tree Invariant**: In any valid solved state, $G$ must form a **Spanning Tree** containing all $|V| = N^2$ vertices with exactly $|E| = |V| - 1 = N^2 - 1$ edges and **zero cycles**.

---

## 🧠 Key DAA Algorithms Implemented

### 1. Spanning Tree Generators
- **Randomized Depth-First Search (Recursive Backtracker)**: Explores grid neighbors using a LIFO stack. Generates deep, winding spanning paths with minimal branching. Time Complexity: $O(V + E)$.
- **Kruskal's Algorithm with Disjoint Set Union (DSU)**: Assigns random weights to all candidate edges. Edges are greedily inspected in non-decreasing order of weight; cycles are prevented using **Disjoint Set Union (Union-Find)** with *Union by Rank* and *Path Compression* heuristics. Time Complexity: $O(E \log E)$.
- **Prim's Algorithm with Priority Queue**: Maintains a frontier min-heap of cut-edges separating visited from unvisited vertices, growing the spanning tree radially outwards from the central power source. Time Complexity: $O(E \log V)$.

### 2. Power Flow Propagation & Wavefront (BFS)
- Evaluates the flow of electric current using **Breadth-First Search (BFS)** initialized at the power source.
- Tracks wavefront hop distances from distance $d = 0$ up to the graph diameter.
- Time Complexity: $O(V + E)$.

### 3. Cycle Detection (DFS)
- Traverses active connected edges using **Depth-First Search (DFS)** with parent tracking to detect cyclic feedback loops.
- Time Complexity: $O(V + E)$.

### 4. Computer AI Opponents (DAA Paradigms)
- **Greedy Degree Agent**: Sorts unaligned tiles by vertex degree descending and rotates the highest-degree tile. Time Complexity: $O(V \log V)$.
- **Greedy BFS Lookahead Agent**: Evaluates candidate 1-rotation moves across the active frontier by simulating BFS power flow, greedily selecting the move that produces the highest instantaneous increase in energized nodes ($\Delta \text{Powered}$). Time Complexity: $O(V \cdot (V + E)) = O(N^4)$.
- **Backtracking / CSP Optimal Solver**: Leverages topological invariants and boundary constraints to calculate the exact orientation needed to align with the valid spanning tree.

---

## 📊 Algorithmic Complexity Master Table

| Algorithm | Paradigm | Best Case | Average Case | Worst Case | Space Complexity |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Randomized DFS (Spanning Tree)** | Backtracking / Traversal | $\Omega(V)$ | $\Theta(V + E)$ | $O(V + E)$ | $O(V)$ |
| **Kruskal's Algorithm + DSU** | Greedy + Disjoint Sets | $\Omega(E \log E)$ | $\Theta(E \log E)$ | $O(E \log E)$ | $O(V + E)$ |
| **Prim's Algorithm + Min-Heap** | Greedy + Priority Queue | $\Omega(E)$ | $\Theta(E \log V)$ | $O(E \log V)$ | $O(V + E)$ |
| **Breadth-First Search (BFS)** | Queue Level-Order | $\Omega(1)$ | $\Theta(V + E)$ | $O(V + E)$ | $O(V)$ |
| **Cycle Detection (DFS)** | Graph Traversal | $\Omega(1)$ | $\Theta(V + E)$ | $O(V + E)$ | $O(V)$ |
| **Greedy Degree AI** | Local Heuristic Sorting | $\Omega(V)$ | $\Theta(V \log V)$ | $O(V \log V)$ | $O(V)$ |
| **Greedy BFS Lookahead AI** | 1-Step Lookahead Search | $\Omega(V)$ | $\Theta(V(V+E))$ | $O(V(V+E))$ | $O(V)$ |
| **Backtracking / CSP Solver** | Constraint Satisfaction | $\Omega(1)$ | $\Theta(V)$ | $O(4^V)$ | $O(V)$ |

---

## 🎮 Game Modes & Features

- **Human vs Computer (Turn-Based Match)**:
  - Players take alternating turns rotating tiles.
  - Earn points for newly energized tiles (+100 pts per node, +500 pts victory bonus).
  - Live AI thinking indicator and decision rationale log.
- **Human vs Computer (Parallel Race)**:
  - Two parallel boards initialized with identical scrambles.
  - Race side-by-side against the AI algorithm.
- **Solo & DAA Analytics Lab**:
  - Interactive BFS hop-distance heat-map.
  - Empirical execution time benchmark suite comparing DFS, Kruskal's, and Prim's across grid sizes ($3\times3$ to $11\times11$).
  - Constraint-based hint system.
- **High-End UI Visuals**:
  - High-definition SVG vector cables with glowing neon electric pulse effects.
  - Web Audio API retro synthesizer audio feedback for rotations and victory.

---

## 🏗️ Architecture & Directory Structure

```
netwalk-puzzle-game-main/
├── app.py                      # Streamlit Web Application (High-end Cyber UI)
├── DAA_R1.py                   # Desktop Tkinter GUI (Preserved & Enhanced)
├── core/                       # Core DAA Graph & Game Engine
│   ├── __init__.py
│   ├── constants.py            # Direction vectors, rotation mappings, pipe shapes
│   ├── graph.py                # Tile, NetGraph, DisjointSetUnion (DSU)
│   ├── generators.py           # DFS, Kruskal's (DSU), and Prim's MST generators
│   ├── algorithms.py           # BFS power flow, DFS cycle detection, metrics
│   ├── ai_agents.py            # Greedy Degree, BFS Lookahead, Backtracking solvers
│   └── game_engine.py          # Match controller, turns, scores, state transitions
├── ui/                         # Streamlit UI Rendering Engine
│   ├── __init__.py
│   ├── components.py           # Vector SVG cable renderer, CSS styling, audio synths
│   └── daa_dashboard.py        # Complexity tables, BFS visualizer, benchmark charts
├── tests/                      # Automated Unit Test Suite
│   └── test_netwalk.py         # Full test coverage for graph algorithms & AI
├── requirements.txt            # Python dependencies (Streamlit, Pandas)
└── README.md                   # Comprehensive academic documentation
```

---

## 🚀 Getting Started & Installation

### Prerequisites
- Python 3.9 or higher

### Installation
Clone or navigate to your local directory:
```bash
cd ~/Downloads/netwalk-puzzle-game-main
```

Install requirements:
```bash
pip install -r requirements.txt
```

---

## ▶️ Running the Applications

### Option A: Launch Streamlit Web Application (Recommended)
```bash
streamlit run app.py
```
*Opens automatically at `http://localhost:8501`.*

### Option B: Launch Desktop Tkinter Application
```bash
python DAA_R1.py
```

---

## 🧪 Testing & Verification

Run the automated DAA unit test suite:
```bash
python -m unittest discover -s tests
```

---

## 👥 Academic Credits
- **Course**: 23CSE211 - Design and Analysis of Algorithms
- **Group**: Group No: 05
- **Project**: NETWALK – Human vs Computer Interactive Network Puzzle Game
