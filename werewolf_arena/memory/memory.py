"""Simple agent memory for storing observations and history."""

from dataclasses import dataclass, field


@dataclass
class AgentMemory:
    """Stores an agent's history of observations and actions.

    V0.1 keeps a simple list of past observations and speeches.
    Future versions can implement more sophisticated memory structures.
    """

    observations: list[dict] = field(default_factory=list)
    speeches_heard: list[tuple[str, str]] = field(
        default_factory=list)  # (name, speech)
    vote_history: list[dict] = field(default_factory=list)
    night_action_history: list[dict] = field(default_factory=list)

    def record_observation(self, observation: dict) -> None:
        """Store an observation snapshot."""
        self.observations.append(observation)

    def record_speeches(self, speeches: list[tuple[str, str]]) -> None:
        """Record speeches heard during the day."""
        self.speeches_heard.extend(speeches)

    def record_votes(self, votes: dict[str, str]) -> None:
        """Record voting results."""
        self.vote_history.append(dict(votes))

    def record_night_action(self, action: dict) -> None:
        """Record a night action."""
        self.night_action_history.append(action)

    def last_observation(self) -> dict | None:
        """Return the most recent observation, if any."""
        return self.observations[-1] if self.observations else None

    def clear(self) -> None:
        """Clear all memory."""
        self.observations.clear()
        self.speeches_heard.clear()
        self.vote_history.clear()
        self.night_action_history.clear()
