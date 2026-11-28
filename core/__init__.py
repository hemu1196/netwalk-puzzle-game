"""
Netwalk Game Core Engine - Design and Analysis of Algorithms (DAA)
Package containing graph representations, spanning tree generators,
traversal/propagation algorithms, AI computer solvers, and game engine.
"""

from .constants import DIRS, OPPOSITE, ROTATE_CW, ROTATE_CCW, PIPE_GLYPHS, get_pipe_glyph
from .graph import Tile, NetGraph, DisjointSetUnion
from .generators import generate_spanning_tree, GenerationAlgorithm
from .algorithms import compute_power_flow, detect_cycles, get_network_statistics
from .ai_agents import ComputerAgent, GreedyDegreeAgent, GreedyBFSReachAgent, BacktrackingOptimalAgent
from .game_engine import NetwalkGame, GameMode, GameDifficulty
