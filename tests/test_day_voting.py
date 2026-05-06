"""Tests for V0.2 day discussion and voting flow."""

import pytest
from werewolf_arena.game.engine import GameEngine
from werewolf_arena.game.roles import Role
from werewolf_arena.agents.rule_based_agent import RuleBasedAgent


def _create_engine(roles: dict[str, Role], seed=42) -> GameEngine:
    """Helper: create engine with predetermined roles."""
    engine = GameEngine(num_players=len(roles), seed=seed, max_rounds=10)
    engine.init_game()
    for name, role in roles.items():
        engine.state.players[name].role = role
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


class TestDiscussion:
    """Tests for day discussion phase."""

    def test_only_alive_speak(self):
        """Only alive players produce speeches."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine.state.players["Player_2"].mark_dead()
        engine.resolve_discussion()

        speakers = [s[0] for s in engine.state.speeches]
        assert "Player_2" not in speakers
        assert "Player_1" in speakers

    def test_all_alive_speak(self):
        """All alive players get to speak."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine.resolve_discussion()
        assert len(engine.state.speeches) == 5


class TestVoting:
    """Tests for voting phase."""

    def test_only_alive_vote(self):
        """Dead players cannot vote."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine.state.players["Player_2"].mark_dead()
        engine.resolve_discussion()
        engine.resolve_voting()

        assert "Player_2" not in engine.state.votes
        assert "Player_1" in engine.state.votes

    def test_cannot_vote_dead_player(self):
        """Cannot vote for a dead player."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine.state.players["Player_5"].mark_dead()
        engine.resolve_discussion()
        engine.resolve_voting()

        for target in engine.state.votes.values():
            assert target != "Player_5"

    def test_vote_reasons_recorded(self):
        """V0.2: vote reasons are recorded."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine.resolve_discussion()
        engine.resolve_voting()

        assert len(engine.state.vote_reasons) == len(engine.state.votes)
        for voter in engine.state.votes:
            assert voter in engine.state.vote_reasons
            assert len(engine.state.vote_reasons[voter]) > 0


class TestExile:
    """Tests for exile resolution."""

    def test_majority_exiles(self):
        """Player with most votes gets exiled."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        # Manually set votes: 3 for Player_1, 1 for Player_2
        engine.state.votes = {
            "Player_2": "Player_1",
            "Player_3": "Player_1",
            "Player_4": "Player_1",
            "Player_5": "Player_2",
        }

        engine.resolve_exile()
        assert engine.state.exiled_player == "Player_1"
        assert engine.state.players["Player_1"].alive is False
        assert engine.state.players["Player_1"].death_reason == "vote"

    def test_tie_no_exile(self):
        """Tie votes result in no exile."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.VILLAGER,
        })
        engine.state.votes = {
            "Player_2": "Player_1",
            "Player_3": "Player_1",
            "Player_4": "Player_2",
            "Player_5": "Player_2",
        }

        engine.resolve_exile()
        assert engine.state.exiled_player is None
        assert engine.state.players["Player_1"].alive is True
        assert engine.state.players["Player_2"].alive is True

    def test_exile_then_win_check(self):
        """After exile, win condition is checked."""
        engine = _create_engine({
            "Player_1": Role.WEREWOLF,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
        })
        # Werewolf voted out
        engine.state.votes = {
            "Player_2": "Player_1",
            "Player_3": "Player_1",
        }

        engine.resolve_exile()
        assert engine.state.phase.value == "check_win"

    def test_hunter_revenge_on_exile(self):
        """Hunter exiled can shoot someone."""
        engine = _create_engine({
            "Player_1": Role.HUNTER,
            "Player_2": Role.VILLAGER,
            "Player_3": Role.VILLAGER,
            "Player_4": Role.VILLAGER,
            "Player_5": Role.WEREWOLF,
        })
        engine.state.votes = {
            "Player_2": "Player_1",
            "Player_3": "Player_1",
            "Player_4": "Player_1",
            "Player_5": "Player_1",
        }

        engine.resolve_exile()
        assert engine.state.players["Player_1"].alive is False
        # Hunter revenge should trigger
        assert engine.state.players["Player_1"].can_revenge is False
