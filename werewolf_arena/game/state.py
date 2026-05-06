"""Game state and phase definitions."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from werewolf_arena.game.roles import Role


class Phase(str, Enum):
    """Game phase state machine."""

    INIT = "init"
    NIGHT = "night"
    DAY_DISCUSSION = "day_discussion"
    VOTING = "voting"
    EXILE = "exile"
    CHECK_WIN = "check_win"
    GAME_OVER = "game_over"


@dataclass
class PlayerState:
    """Represents a player's public and private state.

    Public fields are visible to all players.
    Private fields should only be exposed via the observation mechanism.
    """

    name: str
    role: Role
    alive: bool = True

    # Night action results (private to the agent)
    seer_check_result: Optional[str] = None  # e.g. "good" or "evil"

    # Voting records
    last_vote_target: Optional[str] = None
    last_vote_count: int = 0

    # Speaking
    last_speech: str = ""

    def mark_dead(self) -> None:
        """Mark this player as dead."""
        self.alive = False

    def is_werewolf(self) -> bool:
        return self.role == Role.WEREWOLF

    def is_seer(self) -> bool:
        return self.role == Role.SEER

    def is_villager(self) -> bool:
        return self.role == Role.VILLAGER


@dataclass
class GameState:
    """Full game state — only accessible by the GameMaster/Engine.

    Agents must NOT receive this directly. Use build_observation() instead.
    """

    phase: Phase = Phase.INIT
    round_number: int = 0
    max_rounds: int = 10
    players: dict[str, PlayerState] = field(default_factory=dict)
    player_order: list[str] = field(default_factory=list)

    # Night action records
    night_kill_target: Optional[str] = None
    night_seer_target: Optional[str] = None

    # Day records
    death_announcement: str = ""
    speeches: list[tuple[str, str]] = field(
        default_factory=list)  # (name, speech)
    votes: dict[str, str] = field(default_factory=dict)  # voter -> target
    exiled_player: Optional[str] = None

    # Result
    winner: Optional[str] = None  # "good" or "evil" or None
    game_log: list[str] = field(default_factory=list)

    def log(self, message: str) -> None:
        """Append a message to the game log."""
        self.game_log.append(message)

    def alive_players(self) -> list[str]:
        """Return list of alive player names."""
        return [p for p in self.player_order if self.players[p].alive]

    def dead_players(self) -> list[str]:
        """Return list of dead player names."""
        return [p for p in self.player_order if not self.players[p].alive]

    def alive_werewolves(self) -> list[str]:
        """Return list of alive werewolf names."""
        return [
            p
            for p in self.alive_players()
            if self.players[p].is_werewolf()
        ]

    def alive_good_players(self) -> list[str]:
        """Return list of alive good-side player names."""
        return [
            p
            for p in self.alive_players()
            if not self.players[p].is_werewolf()
        ]

    def get_player(self, name: str) -> PlayerState:
        """Get a player by name."""
        return self.players[name]
