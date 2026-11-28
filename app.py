"""
NETWALK – Human vs Computer Puzzle Game (DAA Edition)
Interactive Streamlit Web Application demonstrating:
- Graph Theory (Vertices, Edges, Adjacency)
- Spanning Tree Generation (Randomized DFS, Kruskal's with DSU, Prim's)
- Power Flow Propagation (Breadth-First Search)
- Computer Opponent Strategies (Greedy Degree, Greedy BFS Lookahead, Backtracking/CSP)
"""

import streamlit as st
import time
from typing import Optional

from core.constants import DIRS, OPPOSITE
from core.graph import NetGraph
from core.generators import GenerationAlgorithm
from core.algorithms import compute_power_flow, get_network_statistics
from core.ai_agents import GreedyDegreeAgent, GreedyBFSReachAgent, BacktrackingOptimalAgent
from core.game_engine import NetwalkGame, GameMode, GameDifficulty
from ui.components import render_tile_svg, get_custom_css, render_scoreboard, render_audio_fx
from ui.daa_dashboard import render_daa_analytics_tab, render_complexity_table

# ============================================================
# PAGE CONFIGURATION
# ============================================================
st.set_page_config(
    page_title="NETWALK – Human vs Computer (DAA)",
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply Cyber/Modern Theme CSS
st.markdown(get_custom_css(), unsafe_allow_html=True)

# ============================================================
# SESSION STATE INITIALIZATION
# ============================================================
if "game" not in st.session_state:
    st.session_state.game = NetwalkGame(
        size=5,
        generator_algo=GenerationAlgorithm.KRUSKAL,
        difficulty=GameDifficulty.STANDARD
    )

if "game_mode" not in st.session_state:
    st.session_state.game_mode = GameMode.TURN_BASED

if "sound_fx" not in st.session_state:
    st.session_state.sound_fx = True

if "show_hops" not in st.session_state:
    st.session_state.show_hops = False

if "ai_race_game" not in st.session_state:
    st.session_state.ai_race_game = None

if "ai_race_running" not in st.session_state:
    st.session_state.ai_race_running = False

if "last_action_fx" not in st.session_state:
    st.session_state.last_action_fx = None

# Audio FX trigger
if st.session_state.sound_fx and st.session_state.last_action_fx:
    st.markdown(render_audio_fx(st.session_state.last_action_fx), unsafe_allow_html=True)
    st.session_state.last_action_fx = None

game = st.session_state.game

# ============================================================
# SIDEBAR CONTROLS & DAA SETTINGS
# ============================================================
with st.sidebar:
    st.markdown("## ⚙️ Game Settings & DAA")

    # Mode Selector
    mode_selection = st.selectbox(
        "🕹️ Game Mode",
        [m.value for m in GameMode],
        index=[m.value for m in GameMode].index(st.session_state.game_mode.value)
    )
    for m in GameMode:
        if m.value == mode_selection:
            if st.session_state.game_mode != m:
                st.session_state.game_mode = m
                if m == GameMode.PARALLEL_RACE:
                    st.session_state.ai_race_game = game.clone()
                st.rerun()

    # Grid Size
    grid_size_opt = st.select_slider(
        "📐 Grid Size (N × N)",
        options=[3, 5, 7, 9],
        value=game.size
    )

    # Spanning Tree Generation Algorithm
    algo_choice = st.selectbox(
        "🌳 Spanning Tree Generator (DAA)",
        [a.value for a in GenerationAlgorithm],
        index=[a.value for a in GenerationAlgorithm].index(game.generator_algo.value)
    )
    selected_algo = next(a for a in GenerationAlgorithm if a.value == algo_choice)

    # Computer Opponent Strategy
    agent_options = {
        "Greedy Degree Heuristic (O(N² log N))": GreedyDegreeAgent(),
        "Greedy BFS Lookahead (O(N⁴)) [Recommended]": GreedyBFSReachAgent(),
        "Backtracking / CSP Optimal (O(N²))": BacktrackingOptimalAgent()
    }
    selected_agent_name = st.selectbox(
        "🤖 Computer AI Strategy (DAA)",
        list(agent_options.keys()),
        index=1
    )
    selected_agent = agent_options[selected_agent_name]

    # Visual aids
    st.markdown("### 👁️ Visual Aids")
    st.session_state.show_hops = st.checkbox("Show BFS Hop Distances", value=st.session_state.show_hops)
    st.session_state.sound_fx = st.checkbox("Enable Cyber Sound Effects", value=st.session_state.sound_fx)

    st.markdown("---")
    # Action Buttons
    if st.button("🔄 New Puzzle / Scramble", use_container_width=True, type="primary"):
        st.session_state.game = NetwalkGame(
            size=grid_size_opt,
            generator_algo=selected_algo
        )
        st.session_state.game.set_ai_agent(selected_agent)
        if st.session_state.game_mode == GameMode.PARALLEL_RACE:
            st.session_state.ai_race_game = st.session_state.game.clone()
        st.session_state.last_action_fx = "surge"
        st.rerun()

    if st.button("💡 DAA Hint (Constraint Search)", use_container_width=True):
        hint = game.get_hint()
        if hint:
            st.info(f"💡 **Hint**: Rotate tile at **Row {hint['tile'][0] + 1}, Col {hint['tile'][1] + 1}**\n\n_{hint['reason']}_")
        else:
            st.success("Network is already optimal!")

    st.markdown("---")
    st.caption("⚡ 23CSE211 - Design and Analysis of Algorithms | Netwalk Project")

# Make sure game's agent is aligned with sidebar selection
game.set_ai_agent(selected_agent)
if game.size != grid_size_opt or game.generator_algo != selected_algo:
    st.session_state.game = NetwalkGame(size=grid_size_opt, generator_algo=selected_algo)
    st.session_state.game.set_ai_agent(selected_agent)
    if st.session_state.game_mode == GameMode.PARALLEL_RACE:
        st.session_state.ai_race_game = st.session_state.game.clone()
    st.rerun()

# ============================================================
# MAIN UI HEADER
# ============================================================
st.markdown('<div class="netwalk-title">🧩 NETWALK</div>', unsafe_allow_html=True)
st.markdown('<div class="netwalk-subtitle">Human vs Computer Network Puzzle • Spanning Trees, BFS Flow & Greedy Algorithms</div>', unsafe_allow_html=True)

# Tabs
tab_game, tab_history, tab_daa, tab_rules = st.tabs([
    "🎮 Interactive Game",
    "📜 DAA Move Log",
    "🔬 DAA Complexity & Analytics",
    "📖 Rules & Architecture"
])

# ============================================================
# TAB 1: INTERACTIVE GAME BOARD
# ============================================================
with tab_game:
    flow = compute_power_flow(game.graph)
    powered_pct = flow['completion_ratio'] * 100

    # Scoreboard Banner
    st.markdown(
        render_scoreboard(
            human_score=game.human_score,
            human_moves=game.human_moves,
            computer_score=game.computer_score,
            computer_moves=game.computer_moves,
            current_turn=game.turn,
            powered_pct=powered_pct,
            ai_agent_name=game.ai_agent.name
        ),
        unsafe_allow_html=True
    )

    # Winner Celebration Alert
    if game.is_game_over:
        if game.winner == "Human":
            st.balloons()
            st.success(f"🏆 **VICTORY! Human won the match!** All {game.size*game.size} network nodes energized! Final Score: {game.human_score} pts.")
        else:
            st.warning(f"🤖 **COMPUTER WON!** AI ({game.ai_agent.name}) energized the full network! Score: {game.computer_score} pts.")

    # --------------------------------------------------------
    # MODE 1: TURN-BASED MATCH & SOLO
    # --------------------------------------------------------
    if st.session_state.game_mode in [GameMode.TURN_BASED, GameMode.SOLO]:
        # Computer Move Automatic Trigger in Turn-Based Mode
        if st.session_state.game_mode == GameMode.TURN_BASED and game.turn == "Computer" and not game.is_game_over:
            with st.spinner("🤖 Computer AI is analyzing graph and calculating optimal move..."):
                time.sleep(0.4)
                decision = game.play_computer_turn()
                st.session_state.last_action_fx = "surge"
                st.rerun()

        # Render Interactive Grid
        st.write("Click any tile below to rotate it 90° clockwise:")
        tile_px = max(45, min(75, 450 // game.size))

        grid_container = st.container()
        with grid_container:
            for r in range(game.size):
                cols = st.columns(game.size)
                for c in range(game.size):
                    tile = game.graph.grid[r][c]
                    is_powered = flow['powered'][r][c]
                    hop_dist = flow['distances'][r][c]

                    with cols[c]:
                        # Tile SVG
                        svg_html = render_tile_svg(
                            r=r,
                            c=c,
                            connections=tile.connections,
                            is_power=tile.is_power,
                            is_powered=is_powered,
                            size_px=tile_px,
                            hop_distance=hop_dist,
                            show_hop=st.session_state.show_hops
                        )
                        st.markdown(svg_html, unsafe_allow_html=True)

                        # Rotate button
                        btn_label = "⚡ Core" if tile.is_power else "↻"
                        btn_disabled = tile.is_power or game.is_game_over or (st.session_state.game_mode == GameMode.TURN_BASED and game.turn != "Human")

                        if st.button(btn_label, key=f"btn_{r}_{c}", disabled=btn_disabled, use_container_width=True):
                            if st.session_state.game_mode == GameMode.TURN_BASED:
                                game.play_human_turn(r, c, clockwise=True)
                            else:
                                game.rotate_tile(r, c, clockwise=True)
                                game.human_moves += 1

                            st.session_state.last_action_fx = "click"
                            st.rerun()

    # --------------------------------------------------------
    # MODE 2: PARALLEL RACE
    # --------------------------------------------------------
    elif st.session_state.game_mode == GameMode.PARALLEL_RACE:
        st.info("🏁 **Parallel Race Mode**: Both players start from the identical puzzle scramble. Solve your network faster than the computer AI!")

        col_human, col_ai = st.columns(2)
        ai_game = st.session_state.ai_race_game
        if ai_game is None:
            st.session_state.ai_race_game = game.clone()
            ai_game = st.session_state.ai_race_game

        human_flow = compute_power_flow(game.graph)
        ai_flow = compute_power_flow(ai_game.graph)
        tile_px = max(40, min(65, 360 // game.size))

        # Human Board (Left)
        with col_human:
            st.markdown(f"### 👤 Human Player Board ({human_flow['completion_ratio']*100:.1f}%)")
            st.write(f"Moves: {game.human_moves} | Powered: {human_flow['powered_count']}/{game.size*game.size}")

            for r in range(game.size):
                cols = st.columns(game.size)
                for c in range(game.size):
                    tile = game.graph.grid[r][c]
                    is_pw = human_flow['powered'][r][c]
                    with cols[c]:
                        st.markdown(
                            render_tile_svg(r, c, tile.connections, tile.is_power, is_pw, size_px=tile_px),
                            unsafe_allow_html=True
                        )
                        if st.button("↻", key=f"race_h_{r}_{c}", disabled=tile.is_power or game.is_game_over, use_container_width=True):
                            game.rotate_tile(r, c, clockwise=True)
                            game.human_moves += 1
                            if compute_power_flow(game.graph)['is_solved']:
                                game.winner = "Human"
                                game.is_game_over = True
                            st.rerun()

        # AI Board (Right)
        with col_ai:
            st.markdown(f"### 🤖 Computer AI Board ({ai_flow['completion_ratio']*100:.1f}%)")
            st.write(f"Moves: {ai_game.computer_moves} | Powered: {ai_flow['powered_count']}/{ai_game.size*ai_game.size}")

            for r in range(ai_game.size):
                cols = st.columns(ai_game.size)
                for c in range(ai_game.size):
                    tile = ai_game.graph.grid[r][c]
                    is_pw = ai_flow['powered'][r][c]
                    with cols[c]:
                        st.markdown(
                            render_tile_svg(r, c, tile.connections, tile.is_power, is_pw, size_px=tile_px),
                            unsafe_allow_html=True
                        )
                        st.button("🤖", key=f"race_ai_{r}_{c}", disabled=True, use_container_width=True)

            c_step, c_auto = st.columns(2)
            with c_step:
                if st.button("▶️ Step Computer Turn", key="btn_step_ai", disabled=ai_flow['is_solved']):
                    ai_game.turn = "Computer"
                    ai_game.play_computer_turn()
                    st.rerun()
            with c_auto:
                if st.button("⚡ Run Computer to Win", key="btn_run_ai", disabled=ai_flow['is_solved']):
                    steps = 0
                    while not compute_power_flow(ai_game.graph)['is_solved'] and steps < 50:
                        ai_game.turn = "Computer"
                        ai_game.play_computer_turn()
                        steps += 1
                    st.rerun()

# ============================================================
# TAB 2: DAA MOVE LOG & REASONING
# ============================================================
with tab_history:
    st.markdown("### 📜 Turn History & Algorithmic Rationale")
    if not game.move_history:
        st.info("No moves played yet. Start by rotating a tile on the board!")
    else:
        for item in reversed(game.move_history[-15:]):
            icon = "👤" if item['player'] == "Human" else "🤖"
            with st.chat_message(item['player'], avatar=icon):
                st.markdown(f"**Move #{item['move_num']} by {item['player']}**: {item['details']}")
                st.caption(f"Network State: {item['total_powered']}/{game.size*game.size} energized (+{item['gain']} newly connected)")

# ============================================================
# TAB 3: DAA COMPLEXITY & ANALYTICS
# ============================================================
with tab_daa:
    render_daa_analytics_tab(game)

# ============================================================
# TAB 4: RULES & PROJECT ARCHITECTURE
# ============================================================
with tab_rules:
    st.markdown("""
    ### 🧩 Netwalk Puzzle Game – Algorithmic Overview
    
    #### 1. Graph Theoretical Foundation
    Netwalk is modeled as an undirected connected graph $G = (V, E)$:
    - **Vertices $V$**: Each tile in the $N \\times N$ grid is a vertex, giving $|V| = N^2$.
    - **Edges $E$**: Connections between adjacent tiles represent edges. An active edge exists between $(u, v)$ if and only if:
      $$d \\in u.\\text{connections} \\quad \\text{and} \\quad \\text{OPPOSITE}(d) \\in v.\\text{connections}$$
    - **Spanning Tree Invariant**: The solved state forms a spanning tree connecting all $|V|$ vertices with exactly $|E| = |V| - 1$ edges and $0$ cycles.
    
    #### 2. Core DAA Concepts Implemented
    1. **Randomized Depth-First Search (DFS)**: Recursive backtracker to generate a valid spanning tree with no cycles ($O(V+E)$).
    2. **Kruskal's Algorithm**: Greedy minimum spanning tree construction using Disjoint Set Union (DSU) with union-by-rank and path compression ($O(E \\log E)$).
    3. **Prim's Algorithm**: Priority Queue (Min-Heap) frontier expansion from the central power source ($O(E \\log V)$).
    4. **Breadth-First Search (BFS)**: Simulates the wavefront of electric current flowing outward from the source core ($O(V+E)$).
    5. **Greedy Degree Agent**: Local heuristic prioritizing vertices with higher degrees ($O(V \\log V)$).
    6. **Greedy BFS Lookahead Agent**: Evaluates 1-step lookahead across the state space to maximize instantaneous power gain ($O(V \\cdot (V+E))$).
    7. **Constraint Satisfaction (CSP) / Backtracking**: Pruning using grid invariants and boundary conditions.
    
    #### 3. Game Rules
    - The center tile contains the nuclear power generator ⚡ and cannot be rotated.
    - Click any other tile to rotate it 90° clockwise.
    - Power flows only when neighboring cable terminals match directions.
    - Win condition: Connect all $N^2$ tiles to the central power core.
    """)
