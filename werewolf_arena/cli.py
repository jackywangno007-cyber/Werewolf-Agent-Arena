"""CLI entry point for Werewolf Agent Arena V0.1.

Usage:
    python -m werewolf_arena.cli
    python -m werewolf_arena.cli --players 5 --seed 42 --max-rounds 5
"""

import argparse
import sys
from typing import Optional

from werewolf_arena.game.engine import GameEngine
from werewolf_arena.agents.rule_based_agent import RuleBasedAgent


def build_agents(
    player_names: list[str],
    seed: int | None = None,
) -> dict:
    """Create a RuleBasedAgent for each player.

    Returns a dict mapping player_name -> agent, plus a dict mapping
    player_name -> (night_fn, speak_fn, vote_fn) for engine registration.
    """
    agents = {}
    callbacks = {}

    for i, name in enumerate(player_names):
        agent_seed = (seed + i * 1000) if seed is not None else None
        agent = RuleBasedAgent(name=name, seed=agent_seed)
        agents[name] = agent
        callbacks[name] = {
            "night": agent.night_action,
            "speak": agent.speak,
            "vote": agent.vote,
        }

    return agents, callbacks


def run_game(
    num_players: int = 5,
    seed: int | None = None,
    max_rounds: int = 10,
) -> GameEngine:
    """Create and run a complete werewolf game.

    Args:
        num_players: Total number of players (5 for standard V0.1).
        seed: Random seed for reproducibility.
        max_rounds: Maximum number of rounds before forced stop.

    Returns:
        The GameEngine after the game finishes.
    """
    # Calculate role distribution
    num_werewolves = 1
    num_seers = 1
    num_villagers = num_players - num_werewolves - num_seers

    if num_villagers < 1:
        raise ValueError(
            f"Need at least 3 players. Got num_players={num_players}."
        )

    # Create engine
    engine = GameEngine(
        num_players=num_players,
        num_werewolves=num_werewolves,
        num_seers=num_seers,
        seed=seed,
        max_rounds=max_rounds,
    )

    # Initialize: create players and assign roles
    engine.init_game()
    player_names = list(engine.state.player_order)

    # Build rule-based agents
    agents, callbacks = build_agents(player_names, seed=seed)

    # Register agent callbacks with engine
    for name in player_names:
        cb = callbacks[name]
        engine.register_agent(
            name=name,
            night_action_fn=cb["night"],
            speak_fn=cb["speak"],
            vote_fn=cb["vote"],
        )

    # Run the game loop
    engine.run_game_loop()

    return engine


def main(argv: list[str] | None = None) -> int:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Werewolf Agent Arena V0.1 — Multi-Agent CLI Game",
    )
    parser.add_argument(
        "--players",
        type=int,
        default=5,
        help="Number of players (default: 5)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility",
    )
    parser.add_argument(
        "--max-rounds",
        type=int,
        default=10,
        help="Maximum rounds before forced stop (default: 10)",
    )
    args = parser.parse_args(argv)

    if args.players < 3:
        print("Error: Minimum 3 players required.", file=sys.stderr)
        return 1

    engine = run_game(
        num_players=args.players,
        seed=args.seed,
        max_rounds=args.max_rounds,
    )
    engine.print_log()
    return 0


if __name__ == "__main__":
    sys.exit(main())
