"""
Visual Styling & Audio Engine for Netwalk Puzzle Game.
Ensures crisp, authentic board visuals across all grid sizes: 3x3, 5x5, 7x7, 11x11.
"""

import textwrap
from core.constants import get_pipe_glyph


def get_custom_css(grid_size: int = 5) -> str:
    """Returns dynamic responsive CSS customized for the chosen grid size."""
    # Scale tile sizes and typography based on N x N
    if grid_size <= 3:
        tile_size = "76px"
        tile_font = "34px"
    elif grid_size <= 5:
        tile_size = "62px"
        tile_font = "26px"
    elif grid_size <= 7:
        tile_size = "48px"
        tile_font = "20px"
    else:  # 11x11
        tile_size = "36px"
        tile_font = "15px"

    css = f"""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

html, body, [class*="css"] {{
    font-family: 'Plus Jakarta Sans', sans-serif;
}}

.netwalk-header-container {{
    text-align: center;
    margin-bottom: 1.2rem;
}}

.netwalk-title-main {{
    font-size: 2.4rem;
    font-weight: 800;
    background: linear-gradient(135deg, #00f2fe 0%, #4facfe 50%, #9055ff 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.02em;
    margin: 0;
}}

.netwalk-sub {{
    color: #94a3b8;
    font-size: 0.95rem;
    margin-top: 0.2rem;
}}

/* Streamlit Button Grid Overrides */
div[data-testid="column"] button {{
    width: 100% !important;
    aspect-ratio: 1 / 1 !important;
    min-height: {tile_size} !important;
    height: {tile_size} !important;
    font-size: {tile_font} !important;
    font-weight: 800 !important;
    font-family: 'JetBrains Mono', monospace !important;
    padding: 0 !important;
    margin: 1px 0 !important;
    border-radius: 8px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    transition: all 0.12s cubic-bezier(0.4, 0, 0.2, 1) !important;
}}

/* Unpowered Tiles (Secondary) */
div[data-testid="column"] button[kind="secondary"] {{
    background: #090e1a !important;
    border: 1.5px solid #1e293b !important;
    color: #475569 !important;
}}

div[data-testid="column"] button[kind="secondary"]:hover {{
    background: #131c31 !important;
    border-color: #38bdf8 !important;
    color: #cbd5e1 !important;
    transform: scale(1.05) !important;
    box-shadow: 0 4px 12px rgba(56, 189, 248, 0.2) !important;
}}

/* Energized Tiles (Primary) */
div[data-testid="column"] button[kind="primary"] {{
    background: linear-gradient(145deg, #04253a, #073552) !important;
    border: 1.5px solid #00f2fe !important;
    color: #00f2fe !important;
    box-shadow: 0 0 14px rgba(0, 242, 254, 0.45) !important;
    text-shadow: 0 0 10px rgba(0, 242, 254, 0.8) !important;
}}

div[data-testid="column"] button[kind="primary"]:hover {{
    background: #084368 !important;
    box-shadow: 0 0 20px rgba(0, 242, 254, 0.7) !important;
    transform: scale(1.06) !important;
}}

/* Power Core Pulsing Amber */
.core-pulse {{
    animation: corePulse 1.8s infinite alternate;
}}
@keyframes corePulse {{
    0% {{ box-shadow: 0 0 10px rgba(245, 158, 11, 0.4); }}
    100% {{ box-shadow: 0 0 24px rgba(245, 158, 11, 0.9); }}
}}

/* Scoreboard Card */
.hud-card {{
    background: linear-gradient(145deg, rgba(15, 23, 42, 0.95), rgba(30, 41, 59, 0.8));
    border: 1px solid rgba(56, 189, 248, 0.25);
    border-radius: 14px;
    padding: 1rem 1.2rem;
    margin-bottom: 1.2rem;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
}}

.hud-player-box {{
    background: rgba(15, 23, 42, 0.7);
    padding: 10px 14px;
    border-radius: 10px;
}}
</style>"""
    return css


def render_scoreboard_hud(
    human_score: int,
    human_moves: int,
    computer_score: int,
    computer_moves: int,
    current_turn: str,
    powered_pct: float,
    ai_agent_name: str,
    total_tiles: int,
    powered_tiles: int
) -> str:
    """Renders sleek unindented HTML scoreboard for Streamlit."""
    is_human = (current_turn == "Human")
    turn_badge = (
        '<span style="background: linear-gradient(135deg, #059669, #10b981); color: white; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 0.85rem; box-shadow: 0 0 12px rgba(16, 185, 129, 0.5);">👉 YOUR TURN (Human)</span>'
        if is_human
        else f'<span style="background: linear-gradient(135deg, #d97706, #f59e0b); color: #0f172a; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 0.85rem; box-shadow: 0 0 12px rgba(245, 158, 11, 0.5);">🤖 AI TURN ({ai_agent_name})</span>'
    )

    pct_color = "#00f2fe" if powered_pct > 50 else "#38bdf8"

    html = f"""<div class="hud-card">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
<div>
<div style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em; margin-bottom: 4px;">Match Status</div>
{turn_badge}
</div>
<div style="text-align: right;">
<div style="font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em; margin-bottom: 4px;">Grid Power Flow</div>
<span style="font-size: 1.25rem; font-weight: 800; color: {pct_color};">⚡ {powered_pct:.1f}% ({powered_tiles}/{total_tiles})</span>
</div>
</div>
<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">
<div class="hud-player-box" style="border-left: 4px solid #10b981;">
<div style="display: flex; justify-content: space-between; align-items: center;">
<span style="font-size: 0.85rem; color: #cbd5e1; font-weight: 700;">👤 Human</span>
<span style="font-size: 0.75rem; color: #94a3b8;">{human_moves} moves</span>
</div>
<div style="font-size: 1.6rem; font-weight: 800; color: #10b981; margin-top: 2px;">{human_score} <span style="font-size: 0.8rem; font-weight: 600; color: #94a3b8;">pts</span></div>
</div>
<div class="hud-player-box" style="border-left: 4px solid #f59e0b;">
<div style="display: flex; justify-content: space-between; align-items: center;">
<span style="font-size: 0.85rem; color: #cbd5e1; font-weight: 700;">🤖 Computer</span>
<span style="font-size: 0.75rem; color: #94a3b8;">{computer_moves} moves</span>
</div>
<div style="font-size: 1.6rem; font-weight: 800; color: #f59e0b; margin-top: 2px;">{computer_score} <span style="font-size: 0.8rem; font-weight: 600; color: #94a3b8;">pts</span></div>
</div>
</div>
</div>"""
    return html


def render_audio_fx(fx_type: str = "surge") -> str:
    """Lightweight zero-dependency Web Audio synthesizer."""
    if fx_type == "victory":
        return """<script>
(function() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const notes = [523.25, 659.25, 783.99, 1046.50];
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(freq, ctx.currentTime + idx * 0.12);
      gain.gain.setValueAtTime(0.2, ctx.currentTime + idx * 0.12);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.12 + 0.35);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + idx * 0.12);
      osc.stop(ctx.currentTime + idx * 0.12 + 0.4);
    });
  } catch(e) {}
})();
</script>"""
    elif fx_type == "surge":
        return """<script>
(function() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(320, ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(640, ctx.currentTime + 0.12);
    gain.gain.setValueAtTime(0.12, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.18);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(ctx.currentTime);
    osc.stop(ctx.currentTime + 0.18);
  } catch(e) {}
})();
</script>"""
    return ""
