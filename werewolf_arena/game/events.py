"""Game event definitions for logging and agent observation."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class NightEvent:
    """Records what happened during a night phase."""

    round_number: int
    werewolf_kill_target: Optional[str] = None
    seer_check_target: Optional[str] = None


@dataclass
class DayEvent:
    """Records what happened during a day phase."""

    round_number: int
    death_name: Optional[str] = None  # Player who died last night
    speeches: list[tuple[str, str]] = field(default_factory=list)
    votes: dict[str, str] = field(default_factory=dict)
    exiled_player: Optional[str] = None


@dataclass
class RoundSummary:
    """Summary of a full round (night + day)."""

    round_number: int
    night: NightEvent
    day: DayEvent
