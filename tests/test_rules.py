"""Tests for game rules: win conditions, validation, initialization."""

import pytest
from werewolf_arena.game.roles import Role
from werewolf_arena.game.state import GameState, PlayerState
from werewolf_arena.game.rules import (
    check_win_condition,
    init_players,
    validate_night_target,
    validate_vote_target,
)


def make_state(roles: dict[str, Role]) -> GameState:
    """Helper: create a GameState with given player-role mapping."""
    state = GameState()
    state.player_order = list(roles.keys())
    for name, role in roles.items():
        state.players[name] = PlayerState(name=name, role=role, alive=True)
    return state


class TestWinConditions:
    """Tests for check_win_condition."""

    def test_good_wins_when_werewolf_dead(self):
        """Good side wins when all werewolves are dead."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.SEER,
            "P3": Role.VILLAGER,
        })
        state.players["P1"].alive = False  # Werewolf dead
        assert check_win_condition(state) == "good"

    def test_evil_wins_when_wolves_outnumber_good(self):
        """Evil wins when werewolves >= good players."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.WEREWOLF,
            "P3": Role.VILLAGER,
        })
        # 2 wolves >= 1 good
        assert check_win_condition(state) == "evil"

    def test_evil_wins_when_equal_numbers(self):
        """Evil wins when werewolf count equals good count."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.VILLAGER,
        })
        # 1 wolf == 1 good
        assert check_win_condition(state) == "evil"

    def test_game_continues(self):
        """Game continues when neither condition is met."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.VILLAGER,
            "P3": Role.VILLAGER,
        })
        # 1 wolf < 2 good
        assert check_win_condition(state) is None

    def test_good_wins_standard_5_player(self):
        """Standard 5-player setup: good wins after wolf is exiled."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.SEER,
            "P3": Role.VILLAGER,
            "P4": Role.VILLAGER,
            "P5": Role.VILLAGER,
        })
        state.players["P1"].alive = False
        assert check_win_condition(state) == "good"

    def test_evil_wins_after_kills(self):
        """After two nights of kills, werewolf can win."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.SEER,
            "P3": Role.VILLAGER,
            "P4": Role.VILLAGER,
            "P5": Role.VILLAGER,
        })
        # 1 wolf alive, 1 good alive
        state.players["P2"].alive = False
        state.players["P3"].alive = False
        state.players["P4"].alive = False
        # 1 wolf >= 1 good
        assert check_win_condition(state) == "evil"


class TestInitPlayers:
    """Tests for init_players."""

    def test_creates_correct_number(self):
        """init_players creates the right number of players."""
        players = init_players(num_werewolves=1, num_seers=1, num_villagers=3)
        assert len(players) == 5

    def test_player_names(self):
        """Player names follow Player_N pattern."""
        players = init_players(num_werewolves=1, num_seers=1, num_villagers=2)
        assert "Player_1" in players
        assert "Player_4" in players


class TestValidation:
    """Tests for night target and vote target validation."""

    def test_cannot_target_self_night(self):
        """Agent cannot target themselves at night."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.VILLAGER,
        })
        assert not validate_night_target(state, "P1", "P1")

    def test_cannot_target_dead_night(self):
        """Cannot target a dead player at night."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.VILLAGER,
        })
        state.players["P2"].alive = False
        assert not validate_night_target(state, "P1", "P2")

    def test_werewolf_cannot_target_werewolf(self):
        """Werewolf cannot kill another werewolf."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.WEREWOLF,
            "P3": Role.VILLAGER,
        })
        assert not validate_night_target(state, "P1", "P2")

    def test_valid_night_target(self):
        """Valid night target should pass."""
        state = make_state({
            "P1": Role.WEREWOLF,
            "P2": Role.VILLAGER,
        })
        assert validate_night_target(state, "P1", "P2")

    def test_cannot_vote_self(self):
        """Cannot vote for self."""
        state = make_state({
            "P1": Role.VILLAGER,
            "P2": Role.VILLAGER,
        })
        assert not validate_vote_target(state, "P1", "P1")

    def test_cannot_vote_dead(self):
        """Cannot vote for a dead player."""
        state = make_state({
            "P1": Role.VILLAGER,
            "P2": Role.VILLAGER,
        })
        state.players["P2"].alive = False
        assert not validate_vote_target(state, "P1", "P2")

    def test_valid_vote(self):
        """Valid vote should pass."""
        state = make_state({
            "P1": Role.VILLAGER,
            "P2": Role.VILLAGER,
        })
        assert validate_vote_target(state, "P1", "P2")
