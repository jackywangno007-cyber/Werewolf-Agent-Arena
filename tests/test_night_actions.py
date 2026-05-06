"""Tests for V0.2 night action resolution chain."""

import pytest
from werewolf_arena.game.engine import GameEngine
from werewolf_arena.game.roles import Role
from werewolf_arena.agents.rule_based_agent import RuleBasedAgent


def _create_engine(roles: dict[str, Role], seed=42) -> GameEngine:
    """Helper: create an engine with predetermined roles and rule-based agents."""
    engine = GameEngine(num_players=len(roles), seed=seed, max_rounds=10)
    engine.init_game()

    # Override roles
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
            witch_action_fn=agent.witch_action,
        )

    return engine


class TestWerewolfKill:
    """Tests for werewolf night kill."""

    def test_werewolf_can_kill(self):
        """Werewolf successfully kills a target."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine._resolve_werewolf_kill()
        assert engine.state.night_kill_target is not None
        assert engine.state.night_kill_target != "Player_1"

    def test_werewolf_cannot_kill_werewolf(self):
        """Werewolf cannot target another werewolf."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.WEREWOLF,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine._resolve_werewolf_kill()
        # kill target should not be a werewolf
        target = engine.state.night_kill_target
        if target:
            assert engine.state.players[target].role != Role.WEREWOLF


class TestWitchAction:
    """Tests for witch save and poison."""

    def test_witch_can_save(self):
        """Witch can use antidote to save the kill target."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.WITCH,
        })
        # Manually set kill target
        engine.state.night_kill_target = "Player_2"
        engine.state.players["Player_5"].has_antidote = True

        # Mock witch action to always save
        def mock_witch_save(obs):
            return {"save": True, "poison_target": None}
        engine._agent_witch_actions["Player_5"] = mock_witch_save

        engine._resolve_witch_action()

        assert engine.state.night_witch_save is True
        assert engine.state.night_protected_player == "Player_2"
        assert engine.state.players["Player_5"].has_antidote is False

    def test_witch_save_prevents_death(self):
        """Saved player should not die."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.WITCH,
        })
        engine.state.night_kill_target = "Player_2"
        engine.state.night_witch_save = True
        engine.state.night_protected_player = "Player_2"

        engine._resolve_night_deaths()
        assert "Player_2" not in engine.state.night_deaths
        assert engine.state.players["Player_2"].alive is True

    def test_witch_can_poison(self):
        """Witch can use poison to kill a player."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.WITCH,
        })
        engine.state.players["Player_5"].has_poison = True

        def mock_witch_poison(obs):
            return {"save": False, "poison_target": "Player_3"}
        engine._agent_witch_actions["Player_5"] = mock_witch_poison

        engine._resolve_witch_action()

        assert engine.state.night_witch_poison_target == "Player_3"
        assert engine.state.players["Player_5"].has_poison is False

    def test_witch_poison_kills(self):
        """Poisoned player should die."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.WITCH,
        })
        engine.state.night_witch_poison_target = "Player_3"

        engine._resolve_night_deaths()
        assert "Player_3" in engine.state.night_deaths
        assert engine.state.players["Player_3"].alive is False

    def test_antidote_cannot_be_reused(self):
        """Antidote can only be used once."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.WITCH,
        })
        engine.state.players["Player_5"].has_antidote = False

        def mock_witch_save(obs):
            return {"save": True, "poison_target": None}
        engine._agent_witch_actions["Player_5"] = mock_witch_save
        engine.state.night_kill_target = "Player_2"

        engine._resolve_witch_action()
        # Save should not happen because antidote was already used
        assert engine.state.night_witch_save is False


class TestSeerCheck:
    """Tests for seer night check."""

    def test_seer_check_evil(self):
        """Seer checking a werewolf gets 'evil' result."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        # Mock seer to check Player_1
        def mock_seer_check(obs, candidates):
            return "Player_1"
        engine._agent_night_actions["Player_2"] = mock_seer_check

        engine._resolve_seer_check()
        assert engine.state.players["Player_2"].seer_check_result == "evil"

    def test_seer_check_good(self):
        """Seer checking a villager gets 'good' result."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })

        def mock_seer_check(obs, candidates):
            return "Player_3"
        engine._agent_night_actions["Player_2"] = mock_seer_check

        engine._resolve_seer_check()
        assert engine.state.players["Player_2"].seer_check_result == "good"


class TestNightDeathResolution:
    """Tests for night death resolution."""

    def test_normal_kill_causes_death(self):
        """Normal werewolf kill results in death."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine.state.night_kill_target = "Player_2"

        engine._resolve_night_deaths()
        assert "Player_2" in engine.state.night_deaths
        assert engine.state.players["Player_2"].alive is False
        assert engine.state.players["Player_2"].death_reason == "werewolf_kill"

    def test_multiple_deaths(self):
        """Kill + poison results in multiple deaths."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine.state.night_kill_target = "Player_2"
        engine.state.night_witch_poison_target = "Player_3"

        engine._resolve_night_deaths()
        assert len(engine.state.night_deaths) == 2
        assert "Player_2" in engine.state.night_deaths
        assert "Player_3" in engine.state.night_deaths

    def test_no_death_message(self):
        """Peaceful night produces appropriate message."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.SEER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine._resolve_night_deaths()
        assert engine.state.death_announcement == ""
        assert len(engine.state.night_deaths) == 0
