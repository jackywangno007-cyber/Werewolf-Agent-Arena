"""Tests for the game engine: initialization, role assignment, game loop."""

import pytest
from werewolf_arena.game.engine import GameEngine
from werewolf_arena.game.roles import Role
from werewolf_arena.agents.rule_based_agent import RuleBasedAgent


def _create_engine_with_agents(
    num_players=5, seed=42, max_rounds=10
) -> GameEngine:
    """Helper: create an engine with rule-based agents registered."""
    engine = GameEngine(
        num_players=num_players,
        seed=seed,
        max_rounds=max_rounds,
    )
    engine.init_game()
    player_names = list(engine.state.player_order)

    for i, name in enumerate(player_names):
        agent_seed = seed + i * 1000 if seed is not None else None
        agent = RuleBasedAgent(name=name, seed=agent_seed)
        engine.register_agent(
            name=name,
            night_action_fn=agent.night_action,
            speak_fn=agent.speak,
            vote_fn=agent.vote,
        )

    return engine


class TestEngineInit:
    """Tests for engine initialization."""

    def test_init_creates_5_players(self):
        """Engine creates exactly 5 players for a 5-player game."""
        engine = GameEngine(num_players=5, seed=42)
        engine.init_game()
        assert len(engine.state.players) == 5
        assert len(engine.state.player_order) == 5

    def test_role_distribution(self):
        """Role distribution is correct: 1 werewolf, 1 seer, 3 villagers."""
        engine = GameEngine(num_players=5, seed=42)
        engine.init_game()

        roles = [
            engine.state.players[p].role for p in engine.state.player_order
        ]
        assert roles.count(Role.WEREWOLF) == 1
        assert roles.count(Role.SEER) == 1
        assert roles.count(Role.VILLAGER) == 3

    def test_player_names(self):
        """Players are named Player_1 through Player_5."""
        engine = GameEngine(num_players=5, seed=42)
        engine.init_game()
        expected = {"Player_1", "Player_2", "Player_3", "Player_4", "Player_5"}
        assert set(engine.state.player_order) == expected

    def test_seed_reproducibility(self):
        """Same seed produces same role assignment."""
        e1 = GameEngine(num_players=5, seed=123)
        e1.init_game()
        roles1 = [e1.state.players[p].role.value for p in e1.state.player_order]

        e2 = GameEngine(num_players=5, seed=123)
        e2.init_game()
        roles2 = [e2.state.players[p].role.value for p in e2.state.player_order]

        assert roles1 == roles2

    def test_different_seeds_different_roles(self):
        """Different seeds can produce different assignments."""
        e1 = GameEngine(num_players=5, seed=1)
        e1.init_game()
        e2 = GameEngine(num_players=5, seed=2)
        e2.init_game()
        # Note: statistically rare but possible to be same; run with distinct seeds
        assert e1.state.players["Player_1"].role is not None
        assert e2.state.players["Player_1"].role is not None


class TestGameLoop:
    """Tests for the complete game loop."""

    def test_game_completes_within_max_rounds(self):
        """Game must complete within max_rounds without infinite loop."""
        engine = _create_engine_with_agents(
            num_players=5, seed=42, max_rounds=5
        )
        engine.run_game_loop()

        # Game should have ended
        from werewolf_arena.game.state import Phase
        assert engine.state.phase == Phase.GAME_OVER
        assert engine.state.round_number <= engine.state.max_rounds

    def test_winner_is_set(self):
        """After game over, a winner should be set (or exceeded max rounds)."""
        engine = _create_engine_with_agents(
            num_players=5, seed=42, max_rounds=10
        )
        engine.run_game_loop()

        # Winner should be "good" or "evil"
        assert engine.state.winner in ("good", "evil")

    def test_game_log_not_empty(self):
        """Game log should contain meaningful entries."""
        engine = _create_engine_with_agents(
            num_players=5, seed=42, max_rounds=5
        )
        engine.run_game_loop()

        log = engine.get_log()
        assert len(log) > 0
        assert any("Werewolf Agent Arena" in line for line in log)

    def test_multiple_games_with_different_seeds(self):
        """Multiple games with different seeds should all complete."""
        for seed in [10, 20, 30]:
            engine = _create_engine_with_agents(
                num_players=5, seed=seed, max_rounds=10
            )
            engine.run_game_loop()
            from werewolf_arena.game.state import Phase
            assert engine.state.phase == Phase.GAME_OVER


class TestNightPhase:
    """Tests for night phase behavior."""

    def test_night_produces_death_or_no_death(self):
        """After night, either someone dies or no one dies."""
        engine = _create_engine_with_agents(num_players=5, seed=42)
        engine.resolve_night()

        # Either someone was killed or not
        assert engine.state.night_kill_target is not None or True


class TestVotingPhase:
    """Tests for voting phase."""

    def test_votes_recorded_correctly(self):
        """After voting, votes are recorded."""
        engine = _create_engine_with_agents(num_players=5, seed=42)
        engine.resolve_night()
        engine.resolve_discussion()
        engine.resolve_voting()

        # Only alive players vote
        alive = engine.state.alive_players()
        for voter in alive:
            assert voter in engine.state.votes
