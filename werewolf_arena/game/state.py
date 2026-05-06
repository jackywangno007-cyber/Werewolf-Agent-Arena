"""Game state and phase definitions."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from werewolf_arena.game.roles import Role


class Phase(str, Enum):
    """Game phase state machine."""

    INIT = "init"
    NIGHT = "night"
    NIGHT_WEREWOLF = "night_werewolf"
    NIGHT_WITCH = "night_witch"
    NIGHT_SEER = "night_seer"
    DAY_DISCUSSION = "day_discussion"
    VOTING = "voting"
    EXILE = "exile"
    HUNTER_REVENGE = "hunter_revenge"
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
    player_id: int = 0  # V0.2: numeric ID for ordering

    # Death tracking (V0.2)
    death_reason: str = ""  # "werewolf_kill" | "vote" | "witch_poison" | "hunter_shot"

    # Witch-specific (V0.2)
    has_antidote: bool = True
    has_poison: bool = True

    # Hunter-specific (V0.2)
    can_revenge: bool = True  # 是否可以开枪

    # Night action results (private to the agent)
    seer_check_result: Optional[str] = None  # e.g. "good" or "evil"

    # Voting records
    last_vote_target: Optional[str] = None
    last_vote_count: int = 0
    last_vote_reason: str = ""  # V0.2: voting reason

    # Speaking
    last_speech: str = ""

    def mark_dead(self, reason: str = "") -> None:
        """Mark this player as dead with an optional reason."""
        self.alive = False
        if reason:
            self.death_reason = reason

    def is_werewolf(self) -> bool:
        return self.role == Role.WEREWOLF

    def is_seer(self) -> bool:
        return self.role == Role.SEER

    def is_villager(self) -> bool:
        return self.role == Role.VILLAGER

    def is_witch(self) -> bool:
        return self.role == Role.WITCH

    def is_hunter(self) -> bool:
        return self.role == Role.HUNTER

    def is_good(self) -> bool:
        return self.role != Role.WEREWOLF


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
    night_witch_save: bool = False       # V0.2: 女巫是否使用了救药
    night_witch_poison_target: Optional[str] = None  # V0.2: 女巫毒杀目标
    night_protected_player: Optional[str] = None  # 被救的玩家（当晚不死）

    # Night death tracking (V0.2)
    night_deaths: list[str] = field(default_factory=list)  # 夜晚死亡的玩家

    # Day records
    death_announcement: str = ""
    speeches: list[tuple[str, str]] = field(
        default_factory=list)  # (name, speech)
    votes: dict[str, str] = field(default_factory=dict)  # voter -> target
    vote_reasons: dict[str, str] = field(
        default_factory=dict)  # V0.2: voter -> reason
    exiled_player: Optional[str] = None

    # Hunter revenge target (V0.2)
    hunter_revenge_target: Optional[str] = None

    # Result
    winner: Optional[str] = None  # "good" or "evil" or None
    win_reason: str = ""  # V0.2
    game_log: list[str] = field(default_factory=list)

    # Structured event log (V0.2)
    events: list[dict] = field(default_factory=list)

    def log(self, message: str) -> None:
        """Append a message to the game log."""
        self.game_log.append(message)

    def record_event(self, event_type: str, actor: str = "",
                     target: str = "", detail: dict | None = None) -> None:
        """Record a structured event (V0.2)."""
        self.events.append({
            "round": self.round_number,
            "phase": self.phase.value,
            "event_type": event_type,
            "actor": actor,
            "target": target,
            "detail": detail or {},
        })

    def alive_players(self) -> list[str]:
        """Return list of alive player names in player_order."""
        return [p for p in self.player_order if self.players[p].alive]

    def dead_players(self) -> list[str]:
        """Return list of dead player names in player_order."""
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
