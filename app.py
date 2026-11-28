"""
NETWALK – Human vs Computer Game Edition (DAA)
Dedicated Single Game Model:
- Supported Grid Sizes: 3x3, 5x5, 7x7, 11x11
- Crisp vector-styled Pipe Tile Board
- Real-time BFS Power Propagation
- Greedy BFS Lookahead & DAA AI Opponents
"""

import streamlit as st
import time

from core.constants import get_pipe_glyph
from core.generators import GenerationAlgorithm
from core.algorithms import compute_power_flow, get_network_statistics
from core.ai_agents import GreedyDegreeAgent, GreedyBFSReachAgent, BacktrackingOptimalAgent
from core.game_engine import NetwalkGame, GameDifficulty
from ui.components import get_custom_css, render_scoreboard_hud, render_audio_fx
from ui.daa_dashboard import render_complexity_table

# ============================================================
# PAGE CONFIGURATION (Centered Game Console Layout)
# ============================================================
st.set_page_config(
    page_title="NETWALK – Human vs Computer",
    page_icon="🧩",
    layout="centered",
    initial_sidebar_state="expanded"
)

# ============================================================
# STATE INITIALIZATION
# ============================================================
if "grid_size" not in st.session_state:
    st.session_state.grid_size = 5

if "generator_algo" not in st.session_state:
    st.session_state.generator_algo = GenerationAlgorithm.KRUSKAL

if "ai_strategy" not in st.session_state:
    st.session_state.ai_strategy = "Greedy BFS Lookahead (O(N⁴))"

if "game" not in st.session_state:
    st.session_state.game = NetwalkGame(
        size=st.session_state.grid_size,
        generator_algo=st.session_state.generator_algo
    )
    st.session_state.game.set_ai_agent(GreedyBFSReachAgent())

if "sound_fx" not in st.session_state:
    st.session_state.sound_fx = True

if "last_fx" not in st.session_state:
    st.session_state.last_fx = None

# Apply Responsive Board CSS for Current Grid Size
st.markdown(get_custom_css(st.session_state.grid_size), unsafe_allow_html=True)

# Audio feedback injection
if st.session_state.sound_fx and st.session_state.last_fx:
    st.markdown(render_audio_fx(st.session_state.last_fx), unsafe_allow_html=True)
    st.session_state.last_fx = None

game = st.session_state.game

# ============================================================
# SIDEBAR: GAME CONFIGURATION & DAA CONTROLS
# ============================================================
with st.sidebar:
    st.markdown("### ⚙️ Game Edition Settings")

    # Grid Size Selector (3x3, 5x5, 7x7, 11x11)
    grid_options = [3, 5, 7, 11]
    selected_size = st.select_slider(
        "📐 Grid Size (N × N)",
        options=grid_options,
        value=st.session_state.grid_size,
        format_func=lambda s: f"{s} × {s} ({'Novice' if s==3 else 'Standard' if s==5 else 'Expert' if s==7 else 'Master'})"
    )

    # Spanning Tree Generator (DAA)
    algo_names = [a.value for a in GenerationAlgorithm]
    selected_algo_val = st.selectbox(
        "🌳 Spanning Tree Generator",
        algo_names,
        index=algo_names.index(st.session_state.generator_algo.value)
    )
    selected_algo = next(a for a in GenerationAlgorithm if a.value == selected_algo_val)

    # Computer AI Opponent Strategy
    ai_agents_dict = {
        "Greedy BFS Lookahead (O(N⁴))": GreedyBFSReachAgent(),
        "Greedy Degree Heuristic (O(N² log N))": GreedyDegreeAgent(),
        "Backtracking / CSP Optimal Solver": BacktrackingOptimalAgent()
    }
    selected_ai_key = st.selectbox(
        "🤖 Computer AI Opponent",
        list(ai_agents_dict.keys()),
        index=0
    )
    selected_agent = ai_agents_dict[selected_ai_key]
    game.set_ai_agent(selected_agent)

    # Sound FX toggle
    st.session_state.sound_fx = st.checkbox("🔊 Sound Effects", value=st.session_state.sound_fx)

    # Detect Grid or Algo changes
    if selected_size != st.session_state.grid_size or selected_algo != st.session_state.generator_algo:
        st.session_state.grid_size = selected_size
        st.session_state.generator_algo = selected_algo
        st.session_state.game = NetwalkGame(size=selected_size, generator_algo=selected_algo)
        st.session_state.game.set_ai_agent(selected_agent)
        st.session_state.last_fx = "surge"
        st.rerun()

    st.markdown("---")
    # Action buttons
    if st.button("🔄 New Match / Scramble", use_container_width=True, type="primary"):
        st.session_state.game = NetwalkGame(size=selected_size, generator_algo=selected_algo)
        st.session_state.game.set_ai_agent(selected_agent)
        st.session_state.last_fx = "surge"
        st.rerun()

    if st.button("💡 DAA Hint (Constraint Search)", use_container_width=True):
        hint = game.get_hint()
        if hint:
            st.info(f"💡 **Hint**: Rotate tile at **Row {hint['tile'][0]+1}, Col {hint['tile'][1]+1}**\n\n_{hint['reason']}_")
        else:
            st.success("Network is already optimal!")

    st.markdown("---")
    with st.expander("📊 DAA Complexity Master Table"):
        render_complexity_table()

    st.caption("⚡ 23CSE211 - Design and Analysis of Algorithms | Netwalk Project")

# ============================================================
# MAIN ARENA HEADER & SCOREBOARD
# ============================================================
st.markdown("""
<div class="netwalk-header-container">
  <h1 class="netwalk-title-main">🧩 NETWALK</h1>
  <div class="netwalk-sub">Human vs Computer Game Edition • Spanning Trees, BFS Flow & Greedy AI</div>
</div>
""", unsafe_allow_html=True)

# Compute current power flow
flow = compute_power_flow(game.graph)
total_tiles = game.size * game.size
powered_tiles = flow['powered_count']
powered_pct = flow['completion_ratio'] * 100

# Render Scoreboard HUD Banner
st.markdown(
    render_scoreboard_hud(
        human_score=game.human_score,
        human_moves=game.human_moves,
        computer_score=game.computer_score,
        computer_moves=game.computer_moves,
        current_turn=game.turn,
        powered_pct=powered_pct,
        ai_agent_name=game.ai_agent.name,
        total_tiles=total_tiles,
        powered_tiles=powered_tiles
    ),
    unsafe_allow_html=True
)

# Progress Bar
st.progress(flow['completion_ratio'], text=f"Network Energized: {powered_pct:.1f}%")

# Winner Celebration Alert
if game.is_game_over:
    if game.winner == "Human":
        st.balloons()
        st.success(f"🏆 **VICTORY! YOU WON!** All {total_tiles} network terminals are energized! Final Score: {game.human_score} pts.")
    else:
        st.warning(f"🤖 **COMPUTER WON!** AI ({game.ai_agent.name}) energized the complete network! Score: {game.computer_score} pts.")

# ============================================================
# COMPUTER TURN AUTOMATION
# ============================================================
if game.turn == "Computer" and not game.is_game_over:
    with st.spinner(f"🤖 Computer ({game.ai_agent.name}) is analyzing graph and selecting optimal rotation..."):
        time.sleep(0.4)
        decision = game.play_computer_turn()
        st.session_state.last_fx = "surge"
        st.rerun()

# ============================================================
# INTERACTIVE GAME BOARD (AUTHENTIC PIPE BUTTON GRID)
# ============================================================
st.markdown("<div style='text-align: center; color: #94a3b8; font-size: 0.85rem; margin-bottom: 8px;'>Click any tile to rotate it 90° clockwise:</div>", unsafe_allow_html=True)

for r in range(game.size):
    cols = st.columns(game.size, gap="small")
    for c in range(game.size):
        tile = game.graph.grid[r][c]
        is_pw = flow['powered'][r][c]

        # Pipe glyph
        glyph = get_pipe_glyph(tile.connections, is_power=tile.is_power)

        # Style: Primary = Energized (Cyan Glow), Secondary = Unpowered (Slate)
        btn_type = "primary" if (is_pw or tile.is_power) else "secondary"
        btn_disabled = tile.is_power or game.is_game_over or (game.turn != "Human")

        with cols[c]:
            if st.button(glyph, key=f"t_{r}_{c}", type=btn_type, disabled=btn_disabled, use_container_width=True):
                game.play_human_turn(r, c, clockwise=True)
                st.session_state.last_fx = "surge"
                st.rerun()

# ============================================================
# LIVE DAA DECISION LOG & MATCH DETAILS
# ============================================================
with st.expander("📜 Live DAA Match Feed & AI Rationale", expanded=(len(game.move_history) > 0)):
    if not game.move_history:
        st.info("Match started. Make your first move by rotating a tile on the board!")
    else:
        for item in reversed(game.move_history[-10:]):
            icon = "👤" if item['player'] == "Human" else "🤖"
            with st.chat_message(item['player'], avatar=icon):
                st.markdown(f"**Move #{item['move_num']} by {item['player']}**: {item['details']}")
                st.caption(f"Network Status: {item['total_powered']}/{total_tiles} tiles powered (+{item['gain']} newly energized)")

# Quick Legend at bottom
st.markdown("""
<div style="display: flex; justify-content: center; gap: 20px; font-size: 0.8rem; color: #94a3b8; margin-top: 15px; flex-wrap: wrap;">
  <span><strong style="color: #00f2fe;">■ Glowing Cyan</strong>: Energized</span>
  <span><strong style="color: #475569;">■ Slate</strong>: Unpowered</span>
  <span><strong style="color: #f59e0b;">⚡</strong>: Power Core</span>
  <span><strong style="color: #38bdf8;">╹ ╺ ╻ ╸</strong>: Terminal Clients</span>
  <span><strong style="color: #38bdf8;">┃ ━ ┗ ┏ ┓ ┛ ┣ ┳ ┫ ┻ ╋</strong>: Cable Junctions</span>
</div>
""", unsafe_allow_html=True)
