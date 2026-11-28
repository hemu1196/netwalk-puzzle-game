"""
Netwalk Graph & UI Constants
"""

# Direction Vectors in Grid (row_offset, col_offset)
DIRS = {
    'N': (-1, 0),
    'E': (0, 1),
    'S': (1, 0),
    'W': (0, -1)
}

# Opposite Direction Mapping (Undirected Edge consistency)
OPPOSITE = {
    'N': 'S',
    'E': 'W',
    'S': 'N',
    'W': 'E'
}

# Clockwise 90-degree Rotation
ROTATE_CW = {
    'N': 'E',
    'E': 'S',
    'S': 'W',
    'W': 'N'
}

# Counter-Clockwise 90-degree Rotation
ROTATE_CCW = {
    'N': 'W',
    'W': 'S',
    'S': 'E',
    'E': 'N'
}

# Unicode Box-Drawing Pipe Glyphs for Crisp Authentic Board Visuals
PIPE_GLYPHS = {
    frozenset(): '·',
    # Degree 1 (Terminals)
    frozenset({'N'}): '╹',
    frozenset({'E'}): '╺',
    frozenset({'S'}): '╻',
    frozenset({'W'}): '╸',
    # Degree 2 (Straight)
    frozenset({'N', 'S'}): '┃',
    frozenset({'E', 'W'}): '━',
    # Degree 2 (Corners)
    frozenset({'N', 'E'}): '┗',
    frozenset({'E', 'S'}): '┏',
    frozenset({'S', 'W'}): '┓',
    frozenset({'W', 'N'}): '┛',
    # Degree 3 (T-Junctions)
    frozenset({'N', 'E', 'S'}): '┣',
    frozenset({'E', 'S', 'W'}): '┳',
    frozenset({'S', 'W', 'N'}): '┫',
    frozenset({'W', 'N', 'E'}): '┻',
    # Degree 4 (Cross-Junction)
    frozenset({'N', 'E', 'S', 'W'}): '╋'
}


def get_pipe_glyph(connections: set, is_power: bool = False) -> str:
    """Returns the visual box-drawing glyph for a tile's connection set."""
    if is_power:
        return '⚡'
    return PIPE_GLYPHS.get(frozenset(connections), '·')

# Pipe classifications based on active connections
def classify_tile_shape(connections):
    """
    Returns (shape_name, base_rotation_deg)
    Shapes:
      - 'NONE': no connections
      - 'TERMINAL': 1 end (e.g. computer/terminal)
      - 'STRAIGHT': 2 opposite ends (e.g. NS, EW)
      - 'CORNER': 2 perpendicular ends (e.g. NE, ES, SW, WN)
      - 'TEE': 3 ends
      - 'CROSS': 4 ends
    """
    c = set(connections)
    k = len(c)
    if k == 0:
        return 'NONE', 0
    elif k == 1:
        # Points in direction of connection
        deg_map = {'N': 0, 'E': 90, 'S': 180, 'W': 270}
        d = next(iter(c))
        return 'TERMINAL', deg_map[d]
    elif k == 2:
        if c == {'N', 'S'}:
            return 'STRAIGHT', 0
        elif c == {'E', 'W'}:
            return 'STRAIGHT', 90
        elif c == {'N', 'E'}:
            return 'CORNER', 0
        elif c == {'E', 'S'}:
            return 'CORNER', 90
        elif c == {'S', 'W'}:
            return 'CORNER', 180
        elif c == {'W', 'N'}:
            return 'CORNER', 270
    elif k == 3:
        # Base TEE is N, E, S (facing East with spine N-S)
        # Missing W -> 0 deg, Missing N -> 90 deg, Missing E -> 180 deg, Missing S -> 270 deg
        if 'W' not in c:
            return 'TEE', 0    # NES
        elif 'N' not in c:
            return 'TEE', 90   # ESW
        elif 'E' not in c:
            return 'TEE', 180  # SWN
        elif 'S' not in c:
            return 'TEE', 270  # WNE
    elif k == 4:
        return 'CROSS', 0

    return 'CUSTOM', 0
