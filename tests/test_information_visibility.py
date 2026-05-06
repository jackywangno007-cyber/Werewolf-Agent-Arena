"""Tests for information visibility / observation mechanism.

Core principle: Agents must NOT receive full game state.
They only receive public state + their own private info.
"""

import pytest
from werewolf_arena.game.engine import GameEngine
from werewolf_arena.game.roles import Role
from werewolf_arena.agents.rule_based_agent import RuleBasedAgent


def _setup_engine_with_known_roles(
    roles: dict[str, Role], seed=42
) -> GameEngine:
    """Create an engine with predetermined role assignments."""
    engine = GameEngine(num_players=len(roles), seed=seed, max_rounds=10)
    engine.init_game()

    # Override roles to match our test setup
    for name, role in roles.items():
        engine.state.players[name].role = role

    # Register agents
    for i, name in enumerate(engine.state.player_order):
        agent_seed = seed + i * 1000
        agent = RuleBasedAgent(name=name, seed=agent_seed)
        engine.register_agent(
            name=name,
            night_action_fn=agent.night_action,
            speak_fn=agent.speak,
            vote_fn=agent.vote,
        )

    return engine


class TestPublicState:
    """Tests for public state visibility."""

    def test_public_state_has_no_role_info(self):
        """Public state must NOT expose any player's role."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        pub = engine.build_public_state()

        # Public state should not have "role" or "my_role"
        assert "role" not in pub
        assert "my_role" not in pub
        for key in pub:
            if isinstance(pub[key], dict):
                assert "role" not in pub[key]

    def test_public_state_shows_alive_and_dead(self):
        """Public state should list alive and dead players."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        pub = engine.build_public_state()
        assert "alive_players" in pub
        assert "dead_players" in pub
        assert len(pub["alive_players"]) == 5
        assert len(pub["dead_players"]) == 0


class TestPrivateInfo:
    """Tests for private information visibility."""

    def test_villager_cannot_see_other_roles(self):
        """Villager's private info does not reveal other players' roles."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        priv = engine.build_private_info("Player_3")  # Villager
        assert priv["my_role"] == "villager"
        # Villager should not see any other role information
        for key in priv:
            if "other" in key or "player" in key:
                assert "role" not in str(priv[key])

    def test_werewolf_cannot_see_seer_identity(self):
        """Werewolf's private info does not reveal who the seer is."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        priv = engine.build_private_info("Player_1")  # Werewolf
        assert priv["my_role"] == "werewolf"
        # Werewolf should not see seer's identity
        assert "seer" not in str(priv).lower().replace("werewolf", "")

    def test_seer_sees_check_result(self):
        """Seer's private info includes their check result after a night."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        # Simulate a seer check
        engine.state.night_seer_target = "Player_1"
        engine.state.players["Player_2"].seer_check_result = "evil"

        priv = engine.build_private_info("Player_2")  # Seer
        assert priv["my_role"] == "seer"
        assert "my_seer_check" in priv
        assert priv["my_seer_check"]["target"] == "Player_1"
        assert priv["my_seer_check"]["result"] == "evil"

    def test_seer_without_check_has_no_result(self):
        """Seer without a check has no check result in private info."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        priv = engine.build_private_info("Player_2")  # Seer
        assert "my_seer_check" not in priv


class TestObservation:
    """Tests for the full observation (public + private)."""

    def test_observation_combines_public_and_private(self):
        """Observation contains both public_state and private_info."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        obs = engine.build_observation("Player_3")
        assert "public_state" in obs
        assert "private_info" in obs
        assert obs["public_state"]["alive_players"] == list(
            engine.state.player_order
        )
        assert obs["private_info"]["my_role"] == "villager"

    def test_different_players_see_different_private_info(self):
        """Each player's observation has unique private info."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        obs1 = engine.build_observation("Player_1")
        obs2 = engine.build_observation("Player_3")

        # Same public state
        assert obs1["public_state"] == obs2["public_state"]

        # Different private info
        assert obs1["private_info"]["my_role"] != obs2["private_info"]["my_role"]

    def test_observation_never_leaks_full_state(self):
        """Observation must never contain the full PlayerState objects."""
        engine = _setup_engine_with_known_roles({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        for name in engine.state.player_order:
            obs = engine.build_observation(name)
            obs_str = str(obs)
            # No direct role references besides the agent's own
            pub = obs["public_state"]
            assert "PlayerState" not in obs_str
