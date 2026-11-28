"""
Game Engine for Netwalk Puzzle Game.
Manages game rules, turns, scores, state transitions, and match modes:
1. Turn-Based Match (Human vs Computer on shared board)
2. Parallel Race (Human board vs Computer board)
3. Solo Practice & DAA Algorithmic Lab
"""

from enum import Enum
import random
import copy
from typing import Optional, List, Dict, Tuple
from .graph import NetGraph
from .generators import generate_spanning_tree, GenerationAlgorithm
from .algorithms import compute_power_flow, get_network_statistics
from .ai_agents import ComputerAgent, GreedyDegreeAgent, GreedyBFSReachAgent, BacktrackingOptimalAgent, MoveDecision


class GameMode(str, Enum):
    TURN_BASED = "Human vs Computer (Turn-Based Match)"
    PARALLEL_RACE = "Human vs Computer (Parallel Race)"
    SOLO = "Solo Puzzle & DAA Lab"


class GameDifficulty(str, Enum):
    NOVICE = "Novice (3 x 3)"
    STANDARD = "Standard (5 x 5)"
    EXPERT = "Expert (7 x 7)"
    MASTER = "Master (9 x 9)"


class NetwalkGame:
    """
    Main Game Controller for Netwalk.
    """
    def __init__(
        self,
        size: int = 5,
        generator_algo: GenerationAlgorithm = GenerationAlgorithm.DFS,
        difficulty: GameDifficulty = GameDifficulty.STANDARD
    ):
        self.size = size
        self.generator_algo = generator_algo
        self.difficulty = difficulty

        self.graph = NetGraph(size)
        self.solution_state: List[List[set]] = []

        # Scoring & Match stats
        self.human_moves = 0
        self.computer_moves = 0
        self.human_score = 0
        self.computer_score = 0
        self.turn = "Human"  # "Human" or "Computer"
        self.winner: Optional[str] = None
        self.is_game_over = False

        # Logs
        self.move_history: List[Dict] = []

        # AI Agent selection based on difficulty
        self.ai_agent = self._create_ai_agent(difficulty)

        # Initialize fresh puzzle
        self.reset_game()

    def _create_ai_agent(self, difficulty: GameDifficulty) -> ComputerAgent:
        if difficulty == GameDifficulty.NOVICE:
            return GreedyDegreeAgent()
        elif difficulty == GameDifficulty.STANDARD or difficulty == GameDifficulty.EXPERT:
            return GreedyBFSReachAgent()
        else:
            return BacktrackingOptimalAgent()

    def set_difficulty(self, difficulty: GameDifficulty):
        self.difficulty = difficulty
        self.ai_agent = self._create_ai_agent(difficulty)

    def set_ai_agent(self, agent: ComputerAgent):
        self.ai_agent = agent

    def reset_game(self):
        """Generates a new valid puzzle and scrambles it."""
        self.graph = NetGraph(self.size)
        generate_spanning_tree(self.graph, self.generator_algo)

        # Save solution state
        self.solution_state = [
            [copy.deepcopy(self.graph.grid[r][c].connections) for c in range(self.size)]
            for r in range(self.size)
        ]

        # Scramble
        self._scramble()

        # Reset counters
        self.human_moves = 0
        self.computer_moves = 0
        self.human_score = 0
        self.computer_score = 0
        self.turn = "Human"
        self.winner = None
        self.is_game_over = False
        self.move_history.clear()

    def _scramble(self):
        for r in range(self.size):
            for c in range(self.size):
                tile = self.graph.grid[r][c]
                if tile.is_power:
                    continue
                # 1 to 3 random clockwise rotations
                rotations = random.randint(1, 3)
                for _ in range(rotations):
                    tile.rotate_cw()

    def rotate_tile(self, r: int, c: int, clockwise: bool = True) -> Tuple[bool, int]:
        """
        Executes a rotation on tile (r, c).
        Returns: (success, score_delta)
        """
        if self.is_game_over:
            return False, 0

        tile = self.graph.get_tile(r, c)
        if not tile or tile.is_power:
            return False, 0

        prev_flow = compute_power_flow(self.graph)
        prev_powered = prev_flow['powered_count']

        if clockwise:
            tile.rotate_cw()
        else:
            tile.rotate_ccw()

        new_flow = compute_power_flow(self.graph)
        new_powered = new_flow['powered_count']

        gain = new_powered - prev_powered
        score_delta = max(0, gain * 100)

        return True, score_delta

    def play_human_turn(self, r: int, c: int, clockwise: bool = True) -> bool:
        """Processes human move in turn-based game."""
        if self.is_game_over or self.turn != "Human":
            return False

        success, score_delta = self.rotate_tile(r, c, clockwise)
        if not success:
            return False

        self.human_moves += 1
        self.human_score += score_delta

        flow = compute_power_flow(self.graph)
        self.move_history.append({
            "player": "Human",
            "move_num": self.human_moves,
            "tile": (r, c),
            "gain": score_delta // 100 if score_delta > 0 else 0,
            "total_powered": flow['powered_count'],
            "details": f"Human rotated tile ({r}, {c}) {'CW' if clockwise else 'CCW'} (+{score_delta} pts)"
        })

        if flow['is_solved']:
            self.winner = "Human"
            self.is_game_over = True
            self.human_score += 500  # Victory bonus
            return True

        self.turn = "Computer"
        return True

    def play_computer_turn(self) -> Optional[MoveDecision]:
        """Processes AI computer turn using configured DAA agent."""
        if self.is_game_over or self.turn != "Computer":
            return None

        decision = self.ai_agent.select_move(self.graph, self.solution_state)
        if not decision:
            # Fallback random candidate
            n = self.size
            for r in range(n):
                for c in range(n):
                    if not self.graph.grid[r][c].is_power and self.graph.grid[r][c].connections != self.solution_state[r][c]:
                        decision = MoveDecision(r, c, 1, "Fallback", "Unaligned tile fallback")
                        break
                if decision:
                    break

        if not decision:
            return None

        success, score_delta = self.rotate_tile(decision.r, decision.c, clockwise=True)
        self.computer_moves += 1
        self.computer_score += score_delta

        flow = compute_power_flow(self.graph)
        self.move_history.append({
            "player": "Computer",
            "move_num": self.computer_moves,
            "tile": (decision.r, decision.c),
            "gain": score_delta // 100 if score_delta > 0 else 0,
            "total_powered": flow['powered_count'],
            "details": f"AI [{decision.strategy}] rotated ({decision.r}, {decision.c}) - {decision.rationale}"
        })

        if flow['is_solved']:
            self.winner = "Computer"
            self.is_game_over = True
            self.computer_score += 500
            return decision

        self.turn = "Human"
        return decision

    def get_hint(self) -> Optional[Dict]:
        """Provides a DAA hint to the player indicating which tile to rotate."""
        if self.is_game_over:
            return None

        agent = BacktrackingOptimalAgent()
        move = agent.select_move(self.graph, self.solution_state)
        if move:
            return {
                "tile": (move.r, move.c),
                "reason": move.rationale,
                "strategy": agent.algorithm_name
            }
        return None

    def clone(self) -> 'NetwalkGame':
        new_game = NetwalkGame(self.size, self.generator_algo, self.difficulty)
        new_game.graph = self.graph.clone()
        new_game.solution_state = copy.deepcopy(self.solution_state)
        new_game.human_moves = self.human_moves
        new_game.computer_moves = self.computer_moves
        new_game.human_score = self.human_score
        new_game.computer_score = self.computer_score
        new_game.turn = self.turn
        new_game.winner = self.winner
        new_game.is_game_over = self.is_game_over
        return new_game
