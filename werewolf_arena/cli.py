"""CLI entry point for Werewolf Agent Arena V0.2.

Usage:
    python -m werewolf_arena.cli
    python -m werewolf_arena.cli --players 6 --seed 42 --max-rounds 10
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
    player_name -> (night_fn, speak_fn, vote_fn, witch_fn) for engine registration.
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
            "witch": agent.witch_action,
        }

    return agents, callbacks


def run_game(
    num_players: int = 5,
    seed: int | None = None,
    max_rounds: int = 10,
) -> GameEngine:
    """Create and run a complete werewolf game.

    Args:
        num_players: Total number of players (5 or 6 for V0.2).
        seed: Random seed for reproducibility.
        max_rounds: Maximum number of rounds before forced stop.

    Returns:
        The GameEngine after the game finishes.
    """
    if num_players < 3:
        raise ValueError(
            f"Need at least 3 players. Got num_players={num_players}."
        )

    # Create engine (role distribution handled internally via get_role_distribution)
    engine = GameEngine(
        num_players=num_players,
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
            witch_action_fn=cb["witch"],
        )

    # Run the game loop
    engine.run_game_loop()

    return engine


def main(argv: list[str] | None = None) -> int:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Werewolf Agent Arena V0.2 — Multi-Agent CLI Game",
    )
    parser.add_argument(
        "--players",
        type=int,
        default=5,
        help="Number of players (5 or 6, default: 5)",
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
    parser.add_argument(
        "--export-log",
        action="store_true",
        default=False,
        help="Export game log as JSONL and Markdown replay",
    )
    parser.add_argument(
        "--log-dir",
        type=str,
        default="runs",
        help="Directory for log output (default: runs)",
    )
    parser.add_argument(
        "--show-roles",
        action="store_true",
        default=False,
        help="Show all role assignments at game start",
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

    # Export log if requested
    if args.export_log:
        from werewolf_arena.logging.jsonl_logger import JSONLGameLogger
        from werewolf_arena.logging.replay_writer import ReplayWriter

        logger = JSONLGameLogger(log_dir=args.log_dir)
        game_id = logger.start_game()
        logger.write_events(engine.state.events)
        logger.close()

        writer = ReplayWriter(log_dir=args.log_dir)
        replay_path = writer.write_replay(
            game_id=game_id,
            player_order=engine.state.player_order,
            players=engine.state.players,
            events=engine.state.events,
            game_log=engine.state.game_log,
            winner=engine.state.winner,
            win_reason=engine.state.win_reason,
            round_number=engine.state.round_number,
        )

        print(f"\n📁 Log saved:")
        print(f"   JSONL: {logger.get_file_path()}")
        print(f"   Replay: {replay_path}")

    # Show roles if requested
    if args.show_roles:
        print(f"\n👥 Role Assignments:")
        for name in engine.state.player_order:
            player = engine.state.players[name]
            print(f"   {name}: {player.role.value}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
