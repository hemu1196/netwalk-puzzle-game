"""
SVG Pipe & Tile Rendering Engine and UI Styling for Streamlit.
Renders high-definition cyber/electric cables, power cores, and network terminals.
"""

from typing import Set, Optional
import html


def get_custom_css() -> str:
    """Returns custom responsive modern dark-mode CSS for Netwalk UI."""
    return """
    <style>
    /* Global App Background & Font */
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;800&family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    code, pre {
        font-family: 'JetBrains Mono', monospace !important;
    }
    
    /* Header Gradient & Animation */
    .netwalk-title {
        background: linear-gradient(135deg, #00f2fe 0%, #4facfe 50%, #9055ff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.8rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        margin-bottom: 0.2rem;
        text-shadow: 0 0 30px rgba(0, 242, 254, 0.3);
    }
    
    .netwalk-subtitle {
        color: #94a3b8;
        font-size: 1.05rem;
        font-weight: 500;
        margin-bottom: 1.5rem;
    }
    
    /* Scoreboard Card */
    .scoreboard-card {
        background: linear-gradient(145deg, rgba(15, 23, 42, 0.85), rgba(30, 41, 59, 0.6));
        border: 1px solid rgba(56, 189, 248, 0.2);
        border-radius: 16px;
        padding: 1.2rem;
        margin-bottom: 1.2rem;
        backdrop-filter: blur(12px);
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
    }
    
    /* Turn Indicator Badges */
    .turn-badge-human {
        background: linear-gradient(135deg, #059669 0%, #10b981 100%);
        color: white;
        padding: 0.35rem 0.85rem;
        border-radius: 20px;
        font-weight: 700;
        font-size: 0.9rem;
        display: inline-block;
        box-shadow: 0 0 15px rgba(16, 185, 129, 0.5);
    }
    
    .turn-badge-computer {
        background: linear-gradient(135deg, #d97706 0%, #f59e0b 100%);
        color: #0f172a;
        padding: 0.35rem 0.85rem;
        border-radius: 20px;
        font-weight: 700;
        font-size: 0.9rem;
        display: inline-block;
        box-shadow: 0 0 15px rgba(245, 158, 11, 0.5);
    }
    
    /* Tile Button styling */
    div[data-testid="column"] button {
        border-radius: 10px !important;
        padding: 4px 6px !important;
        font-weight: 600 !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        border: 1px solid #1e293b !important;
        background: #090d16 !important;
        color: #e2e8f0 !important;
    }
    
    div[data-testid="column"] button:hover {
        border-color: #38bdf8 !important;
        transform: translateY(-2px) scale(1.02);
        box-shadow: 0 4px 14px rgba(56, 189, 248, 0.25) !important;
    }
    
    /* Metric Cards */
    .metric-chip {
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 0.75rem;
        text-align: center;
    }
    .metric-chip-val {
        font-size: 1.5rem;
        font-weight: 800;
        color: #38bdf8;
    }
    .metric-chip-lbl {
        font-size: 0.75rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    </style>
    """


def render_tile_svg(
    r: int,
    c: int,
    connections: Set[str],
    is_power: bool,
    is_powered: bool,
    size_px: int = 70,
    hop_distance: int = -1,
    show_hop: bool = False
) -> str:
    """
    Renders an SVG string for a single Netwalk grid tile.
    Wire paths, junctions, power cores, and terminal icons are vector-rendered.
    """
    uid = f"tile_{r}_{c}"
    has_n = 'N' in connections
    has_e = 'E' in connections
    has_s = 'S' in connections
    has_w = 'W' in connections
    degree = len(connections)

    # Dynamic color scheme based on power status
    if is_power:
        wire_color = "#f59e0b"  # Power amber / orange
        glow_color = "rgba(245, 158, 11, 0.8)"
        bg_color = "#181308"
        border_color = "#b45309"
    elif is_powered:
        wire_color = "#00f2fe"  # Electric cyan
        glow_color = "rgba(0, 242, 254, 0.8)"
        bg_color = "#071724"
        border_color = "#0284c7"
    else:
        wire_color = "#475569"  # Slate inactive
        glow_color = "none"
        bg_color = "#0a0f1d"
        border_color = "#1e293b"

    stroke_width = 11 if is_powered or is_power else 9

    # Build SVG segments
    wire_lines = []
    glow_lines = []

    # Center is at (50, 50)
    if has_n:
        wire_lines.append('<line x1="50" y1="50" x2="50" y2="0"/>')
    if has_s:
        wire_lines.append('<line x1="50" y1="50" x2="50" y2="100"/>')
    if has_w:
        wire_lines.append('<line x1="50" y1="50" x2="0" y2="50"/>')
    if has_e:
        wire_lines.append('<line x1="50" y1="50" x2="100" y2="50"/>')

    wire_content = "\n".join(wire_lines)

    # Center decoration
    center_element = ""
    if is_power:
        # Nuclear / Generator Core
        center_element = f"""
        <circle cx="50" cy="50" r="18" fill="rgba(245, 158, 11, 0.2)" stroke="#f59e0b" stroke-width="2"/>
        <circle cx="50" cy="50" r="13" fill="#ef4444" filter="url(#glow_{uid})"/>
        <text x="50" y="55" font-size="14" text-anchor="middle" fill="#ffffff" font-weight="bold">⚡</text>
        """
    elif degree == 1:
        # Terminal Client (Computer Node)
        term_fill = "#38bdf8" if is_powered else "#334155"
        center_element = f"""
        <rect x="38" y="38" width="24" height="20" rx="3" fill="{term_fill}" stroke="{border_color}" stroke-width="2"/>
        <line x1="50" y1="58" x2="50" y2="64" stroke="{term_fill}" stroke-width="3"/>
        <line x1="43" y1="64" x2="57" y2="64" stroke="{term_fill}" stroke-width="3" stroke-linecap="round"/>
        <circle cx="50" cy="48" r="3" fill="#ffffff"/>
        """
    elif degree >= 2:
        # Junction Hub
        center_element = f"""
        <circle cx="50" cy="50" r="{stroke_width // 2 + 1}" fill="{wire_color}"/>
        """

    # Hop count badge if visualizer enabled
    hop_badge = ""
    if show_hop and hop_distance >= 0:
        hop_badge = f"""
        <rect x="4" y="4" width="22" height="16" rx="4" fill="rgba(15, 23, 42, 0.85)" stroke="#38bdf8" stroke-width="1"/>
        <text x="15" y="16" font-size="10" text-anchor="middle" fill="#38bdf8" font-weight="bold" font-family="monospace">{hop_distance}</text>
        """

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="{size_px}" height="{size_px}" style="display:block;margin:auto;">
      <defs>
        <filter id="glow_{uid}" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="blur"/>
          <feMerge>
            <feMergeNode in="blur"/>
            <feMergeNode in="SourceGraphic"/>
          </feMerge>
        </filter>
        <linearGradient id="cyanGrad_{uid}" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#00f2fe"/>
          <stop offset="100%" stop-color="#4facfe"/>
        </linearGradient>
      </defs>

      <!-- Tile Background -->
      <rect x="2" y="2" width="96" height="96" rx="14" fill="{bg_color}" stroke="{border_color}" stroke-width="2"/>

      <!-- Glowing Underlay for Active Wires -->
      {f'<g stroke="{wire_color}" stroke-width="{stroke_width + 6}" stroke-linecap="round" opacity="0.45" filter="url(#glow_{uid})">{wire_content}</g>' if (is_powered or is_power) else ''}

      <!-- Main Cables -->
      <g stroke="{wire_color}" stroke-width="{stroke_width}" stroke-linecap="round">
        {wire_content}
      </g>

      <!-- Center Feature -->
      {center_element}

      <!-- Hop Counter Badge (DAA BFS Visualizer) -->
      {hop_badge}
    </svg>
    """
    return svg


def render_scoreboard(
    human_score: int,
    human_moves: int,
    computer_score: int,
    computer_moves: int,
    current_turn: str,
    powered_pct: float,
    ai_agent_name: str
) -> str:
    """Renders sleek HTML match scoreboard and turn monitor."""
    is_human_turn = (current_turn == "Human")
    turn_html = (
        f'<span class="turn-badge-human">👉 YOUR TURN (Human)</span>'
        if is_human_turn
        else f'<span class="turn-badge-computer">🤖 {ai_agent_name.upper()} TURN</span>'
    )

    return f"""
    <div class="scoreboard-card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.8rem; flex-wrap: wrap; gap: 10px;">
        <div>
          <span style="font-size: 0.85rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">Current Status</span><br/>
          {turn_html}
        </div>
        <div style="text-align: right;">
          <span style="font-size: 0.85rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">Power Grid Status</span><br/>
          <span style="font-size: 1.25rem; font-weight: 800; color: #00f2fe;">⚡ {powered_pct:.1f}% Energized</span>
        </div>
      </div>

      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 10px;">
        <div style="background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 12px; border-left: 4px solid #10b981;">
          <div style="font-size: 0.85rem; color: #94a3b8; font-weight: 600;">👤 Human Player</div>
          <div style="display: flex; justify-content: space-between; align-items: baseline; margin-top: 4px;">
            <span style="font-size: 1.6rem; font-weight: 800; color: #10b981;">{human_score}</span>
            <span style="font-size: 0.85rem; color: #cbd5e1;">{human_moves} moves</span>
          </div>
        </div>

        <div style="background: rgba(15, 23, 42, 0.6); padding: 12px; border-radius: 12px; border-left: 4px solid #f59e0b;">
          <div style="font-size: 0.85rem; color: #94a3b8; font-weight: 600;">🤖 Computer AI ({ai_agent_name})</div>
          <div style="display: flex; justify-content: space-between; align-items: baseline; margin-top: 4px;">
            <span style="font-size: 1.6rem; font-weight: 800; color: #f59e0b;">{computer_score}</span>
            <span style="font-size: 0.85rem; color: #cbd5e1;">{computer_moves} moves</span>
          </div>
        </div>
      </div>
    </div>
    """


def render_audio_fx(fx_type: str = "click") -> str:
    """
    Injects zero-dependency Web Audio API sound synthesizers for cyber audio clicks.
    """
    if fx_type == "victory":
        return """
        <script>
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
        </script>
        """
    elif fx_type == "surge":
        return """
        <script>
        (function() {
          try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(320, ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(640, ctx.currentTime + 0.15);
            gain.gain.setValueAtTime(0.15, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.2);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start(ctx.currentTime);
            osc.stop(ctx.currentTime + 0.2);
          } catch(e) {}
        })();
        </script>
        """
    return ""
